"""Read-only demo adapter. Times are Unix UTC; prices use instrument units."""
import collections
import datetime as dt
import math
import os
import sqlite3
import time
from contextlib import closing

SYMBOLS = ('XAUUSD','EURUSD')
FRAMES = dict(M1=60,M5=300,M15=900,H1=3600,H4=14400,D1=86400)
BAR = 'symbol,frame,t,o,h,l,c,ticks,real,spread'
TICK = 'symbol,ms,bid,ask,last,vol,flags,ordinal'
SCHEMA = '''
CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS bars(
 symbol TEXT,frame TEXT,t INTEGER,o REAL,h REAL,l REAL,c REAL,ticks INTEGER,real REAL,spread REAL,
 PRIMARY KEY(symbol,frame,t)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS quotes(
 symbol TEXT,ms INTEGER,bid REAL,ask REAL,last REAL,vol REAL,flags INTEGER,ordinal INTEGER,
 PRIMARY KEY(symbol,ms,bid,ask,last,vol,flags,ordinal)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS clock_log(week INTEGER PRIMARY KEY,shift INTEGER,observed INTEGER);
CREATE TABLE IF NOT EXISTS held_bars AS SELECT * FROM bars WHERE 0;
CREATE UNIQUE INDEX IF NOT EXISTS held_b ON held_bars(symbol,frame,t);
CREATE TABLE IF NOT EXISTS held_quotes AS SELECT * FROM quotes WHERE 0;
CREATE UNIQUE INDEX IF NOT EXISTS held_q ON held_quotes(symbol,ms,bid,ask,last,vol,flags,ordinal);
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,t INTEGER,kind TEXT,msg TEXT);
CREATE TABLE IF NOT EXISTS checks(id INTEGER PRIMARY KEY,t INTEGER,symbol TEXT,frame TEXT,
 start INTEGER,end INTEGER,received INTEGER,written INTEGER,rejected INTEGER,first INTEGER,last INTEGER);
'''
class Fault(Exception):
    pass

def resolve_symbols(environ=None):
    """Map canonical keys to two distinct, explicit broker names."""
    env = os.environ if environ is None else environ
    names = {}
    for symbol in SYMBOLS:
        key = 'LAB_SYMBOL_' + symbol
        value = env.get(key, symbol)
        if not isinstance(value, str) or not value.strip() or not value.isprintable():
            raise Fault(key + ' için geçerli bir sembol adı gerekli.')
        name = value.strip()
        if any(name.casefold() == other.casefold() for other in SYMBOLS if other != symbol):
            raise Fault(key + ' diğer kanonik sembole atanamaz.')
        names[symbol] = name
    if len({name.casefold() for name in names.values()}) != len(SYMBOLS):
        raise Fault('Saat doğrulaması için iki farklı broker sembolü gerekli.')
    return names

class _ClockFeed:
    """Translate just the two read calls made by Clock. Report keys stay canonical."""
    def __init__(self, api, names):
        self.api = api
        self.names = names
        self.TIMEFRAME_M1 = api.TIMEFRAME_M1
        self.COPY_TICKS_ALL = api.COPY_TICKS_ALL

    def copy_rates_from_pos(self, symbol, *args):
        return self.api.copy_rates_from_pos(self.names[symbol], *args)

    def copy_ticks_range(self, symbol, *args):
        return self.api.copy_ticks_range(self.names[symbol], *args)

def db(path):
    c=sqlite3.connect(path,timeout=8)
    c.execute('PRAGMA busy_timeout=8000')
    return c

def create(path):
    with closing(db(path)) as c:
        c.execute('pragma journal_mode=wal')
        c.executescript(SCHEMA)

def event(path,kind,msg):
    with closing(db(path)) as c,c:
        c.execute('insert into events(t,kind,msg) values(?,?,?)',(int(time.time()),kind,msg))

def utc(s):
    return dt.datetime.fromtimestamp(s,dt.timezone.utc)

def finite(*values):
    return all(math.isfinite(v) for v in values)

def parse_rows(rows,sym,frame,start,end,cut,point):
    """Pass only complete, validated bars, keeping tick multiplicity inside the same ms."""
    good=[]; bad=0; seen=collections.Counter()
    for r in rows:
        try:
            if frame=='tick':
                t=int(r['time_msc'])
                if not start*1000<=t<end*1000 or t>=cut*1000:
                    continue
                bid,ask,last,vol=(float(r[k]) for k in ('bid','ask','last','volume_real'))
                if not finite(bid,ask,last,vol) or not 0<bid<=ask or min(last,vol)<0:
                    raise ValueError
                key=(sym,t,bid,ask,last,vol,int(r['flags']))
                seen[key]+=1
                good.append(key+(seen[key],))
            else:
                t=int(r['time'])
                if not start<=t<end or t+FRAMES[frame]>cut:
                    continue
                o,h,l,c=(float(r[k]) for k in ('open','high','low','close'))
                tv,vol,spread=int(r['tick_volume']),float(r['real_volume']),float(r['spread'])*point
                if not finite(o,h,l,c,tv,vol,spread) or min(tv,vol,spread)<0 or not 0<l<=min(o,c)<=max(o,c)<=h:
                    raise ValueError
                good.append((sym,frame,t,o,h,l,c,tv,vol,spread))
        except (KeyError,ValueError,OverflowError,TypeError):
            bad+=1
    return good,bad

def commit(path,server,records,history=False,basis=None):
    with closing(db(path)) as c,c:
        c.execute('begin immediate')
        c.execute("insert or ignore into settings values('demo_server',?)",(server,))
        if c.execute("select v from settings where k='demo_server'").fetchone()[0]!=server:
            raise Fault('Demo sunucusu farklı. Yeni sunucu için boş bir veri klasörü kullan.')
        if basis is not None:
            week,shift,observed=basis
            prior=c.execute('select shift from clock_log where week=?',(week,)).fetchone()
            if prior and prior[0]!=shift:
                raise Fault('Aynı haftada saat farkı değişti. Kayıt durdu. Sistem saatini ve saat raporunu incele.')
            c.execute('insert or ignore into clock_log values(?,?,?)',basis)
        added=bad_total=0
        for sym,frame,start,end,data,bad in records:
            tick=frame=='tick'; i=1 if tick else 2
            if basis and shift:
                # Older raw times are not evidence for the current week's offset.
                factor=1000 if tick else 1
                hold=[x[:i]+(x[i]+shift*factor,)+x[i+1:] for x in data if x[i]<week*factor]
                data=[x for x in data if x[i]>=week*factor]
                if hold:
                    c.executemany('INSERT OR IGNORE INTO '+('held_quotes VALUES (?,?,?,?,?,?,?,?)' if tick else 'held_bars VALUES (?,?,?,?,?,?,?,?,?,?)'),hold)
            before=c.total_changes
            c.executemany('INSERT OR IGNORE INTO '+('quotes VALUES (?,?,?,?,?,?,?,?)' if tick else 'bars VALUES (?,?,?,?,?,?,?,?,?,?)'),data)
            n=c.total_changes-before
            added+=n;bad_total+=bad
            if history or bad:
                times=[x[i]//(1000 if tick else 1) for x in data]
                c.execute('insert into checks(t,symbol,frame,start,end,received,written,rejected,first,last) values(?,?,?,?,?,?,?,?,?,?)',
                         (int(time.time()),sym,frame,start,end,len(data),n,bad,min(times,default=None),max(times,default=None)))
        return added,bad_total

class Sampling(Fault):
    """No writes until both clocks can be compared."""

def week_start(t):
    # Sunday 20 UTC. Keep earlier, unobserved trading weeks outside normalized tables.
    zero=3*86400+20*3600
    return zero+((int(t)-zero)//604800)*604800

class Clock:
    def __init__(self):
        self.shift=None
        self.last=None
        self.count=0
        self.candidate=None
        self.week=None
        self.report={}
        self.probed_at=None

    def pending(self,message,reset=True):
        if reset:
            self.count=0
            self.last=None
            self.candidate=None
        self.report.update(active=False,message=message,samples=self.count)
        raise Sampling(message)

    def observe(self,raw,now,api):
        offsets={s:round((ms/1000-now)/3600)*3600 for s,ms in raw.items()}
        changes={s:round(ms/1000-now,3) for s,ms in raw.items()}
        self.report=dict(active=False,host=now,raw_ms=dict(raw),delta_s=changes,
                         samples=0,offset_s=self.shift)
        fresh=all(-12<=changes[s]-offsets[s]<=3 for s in raw)
        match=len(set(offsets.values()))==1
        shift=next(iter(offsets.values()))
        ready=self.shift is not None and self.week==week_start(now)
        if ready and all(-120<=x-self.shift<=3 for x in changes.values()):
            shift=self.shift
        elif not fresh or not match or not -43200<=shift<=50400:
            self.pending('İki sembolde güncel ve tutarlı fiyat saati bekleniyor. Piyasa kapalı olabilir.')
        # UTC needs no adjustment. A changed basis always needs fresh, advancing pairs.
        changed=not ready or self.shift!=shift
        if changed and (shift or self.shift is not None):
            if self.candidate!=shift or self.last is None or now-self.last[0]>30 or now<self.last[0]:
                self.candidate=shift
                self.last=(now,raw.copy())
                self.count=1
            elif now-self.last[0]>=1 and all(raw[s]>self.last[1][s] for s in raw):
                self.count+=1
                self.last=(now,raw.copy())
            self.report.update(candidate_s=shift,samples=self.count)
            if self.count<3:
                self.pending('Saat ölçülüyor. İki sembolde de yeni fiyat bekleniyor.',False)
        if shift and (changed or self.probed_at is None or now-self.probed_at>60):
            for sym,ms in raw.items():
                if not -12<=changes[sym]-shift<=3:
                    self.pending('Saat denetimi için yeni fiyat bekleniyor.')
                m1=api.copy_rates_from_pos(sym,api.TIMEFRAME_M1,0,1)
                if m1 is None or not len(m1) or not -60<int(m1[-1]['time'])-ms/1000<=5:
                    self.pending(sym+' M1 ile son fiyatın saati uyuşmuyor. Kayıt bekliyor.')
                probe=ms//1000
                ticks=api.copy_ticks_range(sym,utc(probe-2),utc(probe+1),api.COPY_TICKS_ALL)
                if ticks is None or not any(int(x['time_msc'])==ms for x in ticks):
                    self.pending(sym+' için fiyat geçmişi saati doğrulanamadı. Tekrar denenecek.')
            self.probed_at=now
        self.shift=shift
        self.week=week_start(now)
        self.count=0;self.last=None;self.candidate=None
        self.report.update(active=True,message='Saat uyumlu',offset_s=shift,
                           utc_ms={s:ms-shift*1000 for s,ms in raw.items()},
                           observed_from=self.week if shift else None)
        return shift


class Reader:
    def __init__(self,api,path):
        self.api=api; self.path=path; self.clock=Clock()
        self.symbols=None
        self.identity=None
        self.points={}; self.since={}; self.last_bars=0
        self.connected=False
    def check(self):
        a=self.api.account_info()
        if a is None:
            raise Fault('MT5 hesabı bulunamadı. Demo hesabını aç.')
        if int(a.trade_mode)!=getattr(self.api,'ACCOUNT_TRADE_MODE_DEMO',0):
            raise Fault('Demo hesap gerekli. Kayıt engellendi.')
        if not a.server or not a.login:
            raise Fault('Hesap kimliği doğrulanamadı.')
        identity=(a.server,a.login)
        if self.identity is not None and self.identity!=identity:
            raise Fault('MT5 hesabı değişti. Kaydı durdurup demo hesapla tekrar aç.')
        term=self.api.terminal_info()
        if term is None or not term.connected:
            raise Fault('MT5 sunucuya bağlı değil.')
        self.identity=identity
    def connect(self):
        # Validate inside the worker's handled connection step. Reconnects
        # must use the same pair for both the sampler and history requests.
        if self.symbols is None:
            self.symbols=resolve_symbols()
        if not self.connected:
            if not self.api.initialize(timeout=12000):
                raise Fault('MT5 bulunamadı. Masaüstü terminalini ve demo hesabını aç.')
            self.connected=True
        self.check()
        self.clock_feed=_ClockFeed(self.api,self.symbols)
        for s in SYMBOLS:
            name=self.symbols[s]
            info=self.api.symbol_info(name)
            if info is None or not self.api.symbol_select(name,True):
                raise Fault(s+' bu sunucuda bulunamadı. LAB_SYMBOL_'+s+' değerini kontrol et.')
            if not finite(info.point) or info.point<=0:
                raise Fault(s+' fiyat adımı geçersiz.')
            self.points[s]=float(info.point)
    def fetch(self,s,f,start,end,cut,live=False):
        api=self.api
        shift=self.clock.shift
        if shift is None:raise Sampling('Fiyat saati ölçülüyor.')
        start+=shift;end+=shift;cut+=shift
        name=self.symbols[s]
        if f=='tick':
            rows=api.copy_ticks_range(name,utc(start),utc(end),api.COPY_TICKS_ALL)
        elif live:
            rows=api.copy_rates_from_pos(name,getattr(api,'TIMEFRAME_'+f),1,320)
        else:
            rows=api.copy_rates_range(name,getattr(api,'TIMEFRAME_'+f),utc(start),utc(end))
        if rows is None:
            raise Fault(s+' '+f+' verisi alınamadı. MT5 geçmişini ve bağlantıyı kontrol et.')
        good,bad=parse_rows(rows,s,f,start,end,cut,self.points[s])
        if shift:
            i=1 if f=='tick' else 2
            delta=shift*(1000 if f=='tick' else 1)
            good=[x[:i]+(x[i]-delta,)+x[i+1:] for x in good]
        return s,f,start-shift,end-shift,good,bad
    def poll(self,now,include_current=False):
        self.check()
        rows=[]; stats={}; raw={}
        for s in SYMBOLS:
            q=self.api.symbol_info_tick(self.symbols[s])
            if q is None or not finite(q.bid,q.ask) or not 0<q.bid<=q.ask or q.time_msc<=0:
                raise Fault(s+' güncel kotasyon alınamadı.')
            raw[s]=int(q.time_msc)
            stats[s]=dict(bid=float(q.bid),ask=float(q.ask),ms=raw[s])
        self.check()
        old=self.clock.shift
        shift=self.clock.observe(raw,now,self.clock_feed)
        if old!=shift:self.since={};self.last_bars=0
        bars_due=now-self.last_bars>=20 or now<self.last_bars
        for s in SYMBOLS:
            stats[s]['ms']-=shift*1000
            start=max(now-300,min(now-2,self.since.get(s,now-60)-2))
            end=now+int(include_current and s=='XAUUSD')
            bundle=self.fetch(s,'tick',start,end,end)
            if end>now:
                bundle[4][:]=[r for r in bundle[4] if r[1]<=stats[s]['ms']]
            rows.append(bundle)
            if bars_due:
                for f in FRAMES:
                    rows.append(self.fetch(s,f,0,now,now,True))
        self.check()
        added,bad=commit(self.path,self.identity[0],rows,basis=(self.clock.week,shift,now))
        self.since={s:now for s in SYMBOLS}
        if bars_due:self.last_bars=now
        return stats,added,bad
    def backfill(self,job):
        self.check()
        s,f,start,end=job
        now=int(time.time())
        if self.clock.shift is None or self.clock.week!=week_start(now):
            raise Sampling('Güncel saat denetimi bekleniyor.')
        data=self.fetch(s,f,start,end,now)
        self.check()
        n,bad=commit(self.path,self.identity[0],[data],True,(self.clock.week,self.clock.shift,now))
        return len(data[4]),n,bad
    def close(self):
        if self.connected:self.api.shutdown()
        self.connected=False
        self.clock=Clock()

def jobs(now,days,ticks=False):
    if days not in (1,7,30,90,365):
        raise ValueError('Süre geçersiz')
    for s in SYMBOLS:
        for f in (['tick'] if ticks else FRAMES):
            span=900 if ticks else max(7*86400,FRAMES[f]*5000)
            start=now-days*86400
            while start<now:
                end=min(now,start+span)
                yield s,f,start,end
                start=end

