"""Independent local USD wallet. The only input boundary is normalized public price data."""
from contextlib import closing
import json
import math
import os
import time

from recorder import db, Fault, FRAMES
from strategy import evaluate_frames, scans, plan, window
import telemetry

DEFAULT=dict(initial=10000., fee=7., slip=.05)
TR_OFFSET_SECONDS = 3 * 3600
SESSION_END_TR_SECONDS = 21 * 3600
MAX_HOLD_MS = 2 * 3600 * 1000
GAP_WARN_MS = 15_000
GAP_HARD_MS = 60_000

def tr_day(ms):
    return (ms // 1000 + TR_OFFSET_SECONDS) // 86400

def session_deadline(ms):
    """UTC milliseconds. Keep the earlier of two hours and 21:00 TR."""
    # The calendar day is Turkish. Convert its 21:00 back to 18:00 UTC
    # exactly once. The broker's clock shift has already been removed.
    local_end = tr_day(ms) * 86400 + SESSION_END_TR_SECONDS
    utc_end_ms = (local_end - TR_OFFSET_SECONDS) * 1000
    return min(ms + MAX_HOLD_MS, utc_end_ms)

def gap_limits(environ):
    """Read once per wallet, outside the tick loop."""
    try:
        warn = int(environ.get('LAB_GAP_WARN_MS', GAP_WARN_MS))
        hard = int(environ.get('LAB_GAP_HARD_MS', GAP_HARD_MS))
    except (TypeError, ValueError):
        raise Fault('LAB_GAP_WARN_MS ve LAB_GAP_HARD_MS tam sayı olmalı.') from None
    if not 0 < warn <= hard:
        raise Fault('Milisaniye eşikleri 0 < LAB_GAP_WARN_MS <= LAB_GAP_HARD_MS olmalı.')
    return warn, hard

def load_closed_frames(connection, decision_t):
    """Only normalized XAUUSD candles closed by decision_t, oldest first."""
    def closed(frame, count):
        # Keep t bare so SQLite can use the (symbol,frame,t) primary key.
        return connection.execute(
            "SELECT t,o,h,l,c FROM bars WHERE symbol='XAUUSD' AND frame=? "
            "AND t<=? ORDER BY t DESC LIMIT ?",
            (frame, decision_t - FRAMES[frame], count)).fetchall()[::-1]

    m5 = connection.execute(
        "SELECT t,o,h,l,c FROM bars WHERE symbol='XAUUSD' AND frame='M5' AND t=?",
        (decision_t - FRAMES['M5'],)).fetchone()
    if m5 is None:
        return [], [], [], None
    return closed('H4', 6), closed('H1', 6), closed('M15', 10), m5

def decision_at(connection, t, offset):
    """Return (signal, pending message). A missing frame permits a retry."""
    h4, h1, m15, m5 = load_closed_frames(connection, t)
    if m5 is None:
        return None, 'Son M5 mumu bekleniyor'
    pending = 'Üst süreler için yeterli kapalı mum bekleniyor'
    if not (h4 or h1 or m15):
        # Legacy M5-only data. Future candles must not influence path choice.
        rows = connection.execute(
            "SELECT t,o,h,l,c FROM bars WHERE symbol='XAUUSD' AND frame='M5' "
            "AND t<=? ORDER BY t DESC LIMIT 1600", (t - 300,)).fetchall()[::-1]
        return next(((hit, '') for end, hit in scans(rows, offset) if end == t),
                    (None, pending))
    # Never substitute reconstructed data for a partial or stale native set.
    # Allow a missing H1/H4 interval at rollover. Earlier sessions may have gaps.
    for bars, frame in ((h4, 'H4'), (h1, 'H1')):
        size = FRAMES[frame]
        if len(bars) != 6 or t - (bars[-1][0] + size) >= 2 * size:
            return None, pending
        if any(b[0] - a[0] < size for a, b in zip(bars, bars[1:])):
            return None, pending
    if len(m15) != 10 or any(bar[0] != t - (10 - i) * 900 for i, bar in enumerate(m15)):
        return None, 'Ardışık 10 kapalı M15 mumu bekleniyor'
    return evaluate_frames(h4, h1, m15, m5), ''

def config(initial,fee,slip):
    try:
        values=[float(v) for v in (initial,fee,slip)]
    except (TypeError,ValueError):
        raise Fault('Cüzdan ayarlarını kontrol et.')
    for v,(low,high) in zip(values,[(100,10000000),(0,500),(0,5)]):
        if not low<=v<=high or round(v,2)!=v:
            raise Fault('Sanal bakiye 100–10.000.000, komisyon 0–500, kayma 0–5 olmalı. En çok iki ondalık basamak kullan.')
    return dict(zip(DEFAULT,values))

def initial(cfg):
    return dict(version=1,cfg=cfg,balance=cfg['initial'],peak=cfg['initial'],dd=0.,n=0,wins=0,
                gross_win=0.,gross_loss=0.,cost=0.,pos=None,run=False,started=0,
                flat=0,last=0,seen=0,day=None,day_base=cfg['initial'],cool=0,
                history={'1':[],'2':[],'3':[]},message='Sanal cüzdan hazır',excluded=0,
                days=0,last_day=None,checks=0,candidates=0,interruptions=0,
                gap_warnings=0,last_warning_gap_ms=0)

def model(s,k):
    hist=s['history'][str(k)]
    n=len(hist)
    avg=sum(hist)/n if n else None
    return dict(n=n,avg=avg,factor=.5 if n>=12 and avg<0 else 1.)

def enter(s,t,hit,ms,bid,ask):
    day=tr_day(ms)
    if day!=s['day']:
        s.update(day=day,day_base=s['balance'])
    if s['pos'] or not s['run'] or ms<s['started'] or ms<s['cool']:
        return 'Pozisyon veya kayıp sonrası bekleme'
    levels,why=plan(hit,bid,ask)
    if not levels:
        return why
    ref,stop,target=levels
    cfg=s['cfg']
    d=hit['d']
    entry=ref+d*cfg['slip']
    if min(entry,target)<=0 or (target-entry)*d<=0:
        return 'Kayma hedefi aşıyor'
    learn=model(s,hit['k'])
    room=s['balance']-.995*s['day_base']
    budget=min(.0025*s['balance']*learn['factor'],room)
    if budget<=0:
        return 'Günlük sanal zarar bütçesi doldu'
    unit=abs(entry-stop)+cfg['slip']+cfg['fee']/100
    oz=math.floor(min(budget/unit,10*s['balance']/entry)+1e-10)
    if oz<1:
        return 'Bütçe 0,01 lot için yetersiz'
    deadline=session_deadline(ms)
    s['pos']=dict(t=t,ms=ms,d=d,k=hit['k'],entry=entry,sl=stop,tp=target,oz=oz,
                  risk=oz*unit,spread=ask-bid,deadline=deadline,learn=learn['factor'],
                  samples=learn['n'],gap=False,edge=hit['edge'],amp=hit['amp'])
    return 'Sanal işlem açık'

def settle(p,cfg,bid,ask):
    price=(bid if p['d']==1 else ask)-p['d']*cfg['slip']
    gross=(price-p['entry'])*p['d']*p['oz']
    fee=cfg['fee']*p['oz']/100
    friction=(ask-bid+p['spread'])*p['oz']/2
    slip=2*cfg['slip']*p['oz']
    return dict(exit=price,gross=round(gross,6),commission=round(fee,6),slippage=round(slip,6),
                spread_cost=round(friction,6),net=round(gross-fee,6),r=round((gross-fee)/p['risk'],6))

def break_even_mark(p, cfg):
    # Entry already includes entry slippage. Exit bid/ask includes spread.
    # Recover the exit slippage and the round-trip commission exactly once.
    return p['entry'] + p['d'] * (cfg['slip'] + cfg['fee'] / 100)

def track_tick(p, cfg, path, ms, bid, ask):
    """Follow the independent net-R path, including the actual terminal tick."""
    mark = bid if p['d'] == 1 else ask
    net_r = p['d'] * (mark - break_even_mark(p, cfg)) * p['oz'] / p['risk']
    path['mfe_r'] = max(path['mfe_r'], net_r)
    path['mae_r'] = min(path['mae_r'], net_r)
    if path['be_1r'] == 'idle' and net_r >= 1.0 - 1e-10:
        path.update(hit_1r=True, be_1r='armed')
    elif path['be_1r'] == 'armed' and net_r <= 1e-10:
        # A gap through the cost-covered entry fills at the first observed quote.
        path.update(be_1r='virtual_closed', be_closed_ms=ms,
                    be_1r_r=settle(p, cfg, bid, ask)['r'] or 0.0)

def exit_tick(s,ms,bid,ask, *, path=None):
    p=s['pos']
    if not p or ms<=p['ms']:
        return
    if path is not None:
        track_tick(p, s['cfg'], path, ms, bid, ask)
    d=p['d']
    mark=bid if d==1 else ask
    if d*(mark-p['sl'])<=0:
        why='Stop'
    elif d*(mark-p['tp'])>=0:
        why='Hedef'
    elif ms>=p['deadline']:
        why='Süre sonu'
    elif s['flat'] and ms>=s['flat']:
        why='Elle kapatıldı'
    else:
        return
    result=settle(p,s['cfg'],bid,ask)
    if path is not None and path['be_1r'] != 'virtual_closed':
        path['be_1r_r'] = result['r']
    return book_close(s,ms,result,why)

def book_close(s,ms,result,why):
    p=s['pos']
    net=result['net']
    s['balance']=round(s['balance']+net,6)
    s['peak']=max(s['peak'],s['balance'])
    s['dd']=max(s['dd'],1-s['balance']/s['peak'])
    s['cost']+=sum(result[x] for x in ('commission','spread_cost','slippage'))
    s['gross_win']+=max(0,net)
    s['gross_loss']+=max(0,-net)
    s['wins']+=int(net>0)
    s['n']+=1
    day=tr_day(ms)
    if day!=s['last_day']:
        s['days']+=1
        s['last_day']=day
    if net<0:
        s['cool']=ms+1800000
    eligible=not p['gap'] and why!='Elle kapatıldı'
    if eligible:
        k=str(p['k'])
        s['history'][k]=(s['history'][k]+[result['r']])[-30:]
    else:
        s['excluded']+=1
    s.update(pos=None,flat=0,message='Kapanış • '+why)
    return dict(**p,**result,id=s['n'],end=ms,reason=why,eligible=eligible,balance=s['balance'])

def consider(s,t,hit,ms,bid,ask, *, rejected=False):
    s['seen']=t
    s['checked']=t
    s['checks']+=1
    if not hit:
        s['message']='H4, H1, M15 ve M5 koşulları birlikte oluşmadı'
        return
    s['candidates']+=1
    if rejected:
        s['message']='Aday etkin araştırma filtresinden geçmedi'
        return
    s['message']=enter(s,t,hit,ms,bid,ask)

def report(s,rows):
    return {k:v for k,v in s.items() if k!='history'} | dict(
        models=[model(s,i) for i in (1,2,3)],rows=rows,
        pf=s['gross_win']/s['gross_loss'] if s['gross_loss'] else None)

def encode(obj):
    return json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':'))

class Wallet:
    def __init__(self,path, *, policy=None,archive_only=False):
        self.path=path
        self.policy = telemetry.Policy.from_env(os.environ) if policy is None else policy
        self.gap_warn_ms, self.gap_hard_ms = gap_limits(os.environ)
        with closing(db(path)) as c,c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS wallet(id INTEGER PRIMARY KEY CHECK(id=1), data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS ledger(id INTEGER PRIMARY KEY, data TEXT NOT NULL);
            """ + telemetry.SCHEMA)
            c.execute('insert or ignore into wallet values(1,?)',(encode(initial(DEFAULT.copy())),))
            s=self.load(c)
            if s['n']!=c.execute('select count(*) from ledger').fetchone()[0]:
                raise Fault('Sanal cüzdan ve işlem sayısı uyuşmuyor.')
            if archive_only:return
            if s['pos']:
                self.interrupt(s)
                self.save(c,s)
            elif s['run']:
                s['started']=int(time.time()*1000)
                self.save(c,s)

    @staticmethod
    def load(c):
        s=json.loads(c.execute('select data from wallet where id=1').fetchone()[0])
        if s.get('version')!=1:
            raise Fault('Cüzdan sürümü uyumsuz.')
        # Existing version 1 rows and their exported columns stay untouched.
        s.setdefault('gap_warnings', 0)
        s.setdefault('last_warning_gap_ms', 0)
        return s

    @staticmethod
    def save(c,s):
        c.execute('update wallet set data=? where id=1',(encode(s),))

    @staticmethod
    def interrupt(s):
        if not s['pos']['gap']:
            s['interruptions']+=1
        s['pos']['gap']=True
        s.update(run=False,message='Fiyat kesildi. Açık işlemin çıkışı izleniyor, yeni girişler durdu.')

    def read(self,all_rows=False):
        with closing(db(self.path)) as c,c:
            c.execute('begin')
            s=self.load(c)
            rows=[json.loads(r[0]) for r in c.execute('select data from ledger order by id desc limit ?',(-1 if all_rows else 50,))]
            return report(s,rows)

    def active(self):
        with closing(db(self.path)) as c:
            s=self.load(c)
            return bool(s['run'] or s['pos'])

    def command(self,cmd,settings=None,now=None):
        now=int(time.time()*1000) if now is None else now
        with closing(db(self.path)) as c,c:
            c.execute('begin immediate')
            s=self.load(c)
            if cmd=='start':
                if s['run'] or s['pos']:
                    raise Fault('Önce mevcut çalışmayı kontrol et.')
                if not s['started']:
                    s=initial(config(**(settings or DEFAULT)))
                if s['balance']<=0:
                    raise Fault('Cüzdanda sanal bakiye kalmadı.')
                s.update(run=True,started=now,message='İlk yeni M15 kapanışı bekleniyor')
            elif cmd=='pause':
                s.update(run=False,message='Yeni girişler durdu')
            elif cmd=='flat' and s['pos']:
                s.update(run=False,flat=s['flat'] or now,message='Yeni fiyatla kapatılacak')
            else:
                raise Fault('Cüzdan komutu geçersiz veya açık işlem yok.')
            self.save(c,s)

    def step(self,q,now,offset):
        """Only called after a verified, normalized, demo-market poll. now in ms."""
        ms,bid,ask=q['ms'],q['bid'],q['ask']
        if not (0<=now-ms<=12000 and math.isfinite(ask) and 0<bid<=ask):
            return
        with closing(db(self.path)) as c,c:
            c.execute('begin immediate')
            s=self.load(c)
            if not (s['run'] or s['pos']) or ms<=s['last'] or ms<s['started']:
                return
            prev=s['last']
            s['last']=ms
            if s['pos']:
                trade_id = s['n'] + 1
                path = telemetry.load_path(c, trade_id)
                gap_ms = ms - prev
                if gap_ms > self.gap_hard_ms:
                    self.interrupt(s)
                elif gap_ms >= self.gap_warn_ms:
                    s['gap_warnings'] += 1
                    s['last_warning_gap_ms'] = gap_ms
                # Multiple updates in the same millisecond have no reliable subordering.
                order='bid asc' if s['pos']['d']>0 else 'ask desc'
                rows=c.execute("select ms,bid,ask from quotes where symbol='XAUUSD' and ms>? and ms<=? order by ms,"+order,(prev,ms))
                ticks=list(rows)
                ticks.append((ms,bid,ask))
                ticks.sort(key=lambda x:(x[0],x[1] if s['pos']['d']>0 else -x[2]))
                for tick in ticks:
                    closed=exit_tick(s,*tick,path=path)
                    if closed:
                        c.execute('insert into ledger values(?,?)',(closed['id'],encode(closed)))
                        break
                if path is not None:
                    telemetry.save_path(c, trade_id, path)
                self.save(c,s)
                if closed:return 'Sanal işlem kapandı • '+closed['reason']
                return
            t=ms//900000*900
            if t*1000>s['started'] and t>s['seen'] and window(t):
                if now-t*1000>45000:
                    s.update(seen=t,message='Karar süresi geçti. Yeni kapanış bekleniyor')
                else:
                    hit, pending = decision_at(c, t, offset)
                    if pending:
                        s['message'] = pending
                    elif hit:
                        frames = telemetry.load_frames(c, t, offset)
                        metrics = telemetry.observe(t, hit, frames, bid, ask)
                        consider(s, t, hit, ms, bid, ask, rejected=self.policy.reject(metrics))
                        if s['pos']:
                            path = telemetry.new_path()
                            track_tick(s['pos'], s['cfg'], path, ms, bid, ask)
                            telemetry.insert(c, s['n'] + 1, metrics, path)
                    else:
                        consider(s,t,hit,ms,bid,ask)
            elif not window(t):
                s['message']='Tarama saatleri dışında • hafta içi 10.00–19.00 TR'
            self.save(c,s)
            if s['pos']:return 'Sanal işlem açıldı • XAUUSD'
