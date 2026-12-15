"""Independent transactional shadow accounts. Only the recorder supplies observations."""
import collections,copy,json,math,sqlite3,threading,time,uuid
from contextlib import closing
import laboratory as l,league,selector,memory,telemetry,paper,strategy,regime,recorder,guardian
from market import digest,PLAN
if l.REV>=40:import gate
NAMES=league.NAMES
def slot(name,m):
    return dict(name=name,m=m,w=l.state(m),log=[],closed=[],since=0,paused=False,cycle=0)
def key(n,m):return n+'@'+str(m)
def fresh():
    b={key(n,m):slot(n,m) for n in NAMES for m in PLAN['costs']}
    if l.REV>=40:b['MAIN']=slot('MAIN',1)
    return dict(freeze=l.CODE,b=b,started=0,enabled=False,last=0,seen=0,checks=0,hits=0,
        issue='',why='Gölge taraması başlatılmadı',action='BEKLE',note='',paused_at=0,
        quiet=[22,8],alerts=[],decision=None,approval=None,retired=[],blocks=0)
def valid_symbol(x):
    return bool(x and getattr(x,'trade_contract_size',None)==100 and getattr(x,'volume_step',None)==.01
                and getattr(x,'volume_min',None)==.01 and getattr(x,'trade_tick_size',None)==.01
                and getattr(x,'currency_profit',None)=='USD')
def silent(t,quiet):
    a,b=quiet;h=(int(t)//3600+3)%24
    return a<=h<b if a<b else (h>=a or h<b) if a>b else False
def next_time(t):
    n=int(t)//900*900+900
    while not strategy.window(n):n+=900
    return n
def advance(box,ms,bid,ask,gap):
    s=box['w'];p=s['pos']
    if not p or ms<=p['ms']:return
    ask=bid+(ask-bid)*box['m']
    if gap:p['gap']=True
    l.mark(s,paper.settle(p,s['cfg'],bid,ask)['net'])
    row=paper.exit_tick(s,ms,bid,ask)
    if row:
        l.settled(s,row)
        box['closed'].append(row)
def decide(name,e,boxes,m):
    if name!=l.SEL:return {}
    source={n:boxes[key(n,m)] for n in l.FAMILY}
    pick=selector.choose(e,source,l)
    recall=memory.recall(e['f'],e['t'],memory.database(source[l.BASE]))
    if 'selected' in pick and recall.get('mean',0)<0:pick['why']='Benzer geçmiş negatif'
    return dict(pick,recall=recall)
def consider(box,name,e,ms,pick,run,role='shadow'):
    s=box['w'];m=box['m'];n=pick.get('selected')
    why=pick.get('why') or l.enter(s,name,e,mode=role,chosen=n,factor=m,ms=ms)
    a=l.audit(e,name,run,why,n,role,'MT5 · doğal H4',factor=m)
    a.update(details=pick,fill_ms=ms,stream='XAUUSD')
    if not why:
        p=s['pos'];p.update(regime=a['regime'],event=a['id'],selected=n or name)
        a.update(oz=p['oz'],risk=p['risk'],stop=p['sl'],target=p['tp'])
    box['log'].append(a)
    return a
class Scanner:
    def __init__(self,folder):
        self.file=folder/'forward.sqlite3';self.lock=threading.RLock()
        self.dirty=True;self.disconnected=True
        with closing(sqlite3.connect(self.file)) as c,c:
            c.executescript('CREATE TABLE IF NOT EXISTS snapshots(id TEXT PRIMARY KEY,body TEXT NOT NULL); CREATE TABLE IF NOT EXISTS archives(id TEXT PRIMARY KEY,body TEXT NOT NULL);')
            record=c.execute('SELECT body FROM snapshots WHERE id=?',(l.CODE,)).fetchone()
        self.s=json.loads(record[0]) if record else fresh()
        if self.s['freeze']!=l.CODE:raise ValueError('Kural kimliği değişti')
        for b in self.s['b'].values():
            if b['w']['pos']:b['w']['pos']['gap']=True
        self.s['action']='BEKLE';self.s['issue']='Yeni bağlantı bekleniyor'
        self.save()
    def save(self,old=None):
        with closing(sqlite3.connect(self.file)) as c,c:
            if old:c.execute('insert into archives values(?,?)',(uuid.uuid4().hex,paper.encode(old)))
            c.execute('insert or replace into snapshots values(?,?)',(l.CODE,paper.encode(self.s)))
    def close(self):
        with self.lock:self.save()
    def command(self,q):
        with self.lock:
            s=self.s;op=q.get('op');now=int(time.time()*1000);old=None
            if op=='quiet':
                a,b=int(q['start']),int(q['end'])
                if not (0<=a<=23 and 0<=b<=23):raise ValueError
                s['quiet']=[a,b]
            elif op in ['start','pause']:
                s['enabled']=op=='start';s['action']='BEKLE';s['why']='Yeni kapanış bekleniyor' if s['enabled'] else 'Duraklatıldı. Açık çıkışlar izleniyor.'
                s['seen']=max(s['seen'],now//900000*900)
                if not s['started']:
                    s['started']=now
                    for b in s['b'].values():b['since']=now
                s['paused_at']=now if not s['enabled'] else 0
            elif op=='epoch' and l.REV>=40 and s.get('decision') and not s.get('approval'):
                gate.revoke(s,'Yeni gözlem dönemi',reset=True)
                s['cut']=max(s['cut'],now)
            elif op in ('reset','hold','resume') and q.get('name') in NAMES:
                n=q['name'];rows=[s['b'][key(n,m)] for m in PLAN['costs']]
                if op=='reset':
                    if any(b['w']['pos'] for b in rows):raise recorder.Fault('Önce açık pozisyonların kapanmasını bekle.')
                    old=rows
                    for b in rows:
                        s['b'][key(n,b['m'])]=dict(slot(n,b['m']),since=now,cycle=b['cycle']+1)
                else:
                    for b in rows:
                        b['paused']=op=='hold';b['resume_after']=now
                if l.REV>=40:
                    gate.revoke(s,'Gölge düzeni değişti',reset=True)
                    s['cut']=max(s['cut'],now)
            else:raise recorder.Fault('Geçersiz tarama komutu')
            self.save(old)
    def fault(self,msg):
        with self.lock:
            s=self.s;self.disconnected=True
            if s['issue']==msg:return
            s.update(issue=msg,action='BEKLE',why='Veri denetimi bekleniyor')
            for box in s['b'].values():
                p=box['w']['pos']
                if p:p['gap']=True
            self.save()
    def view(self):
        with self.lock:
            s=self.s;rows=[]
            for k in [key(n,1) for n in NAMES]+(['MAIN'] if l.REV>=40 else []):
                b=s['b'][k];w=b['w'];p=w['pos']
                rows.append(dict(name=b['name'],n=w['n'],balance=w['balance'],dd=round(100*w['eqdd'],2),
                    paused=b['paused'],cycle=b['cycle'],gap=bool(p and p['gap']),pos=None if not p else
                    dict(entry=p['entry'],stop=p['sl'],target=p['tp'],d=p['d'],oz=p['oz']),
                    last=b['log'][-1]['reason'] if b['log'] else 'Henüz yapı yok'))
            status={k:v for k,v in s.items() if k not in ('b','alerts','retired')}
            if status['action']!='BEKLE' and int(time.time()*1000)>s.get('valid_until',0):
                status.update(action='BEKLE',why='Bildirim süresi geçti. Açık işlemler ayrı izleniyor.')
            reasons=collections.Counter(x['reason'] for b in s['b'].values() if b['m']==1 for x in b['log'] if x['action']=='BEKLE')
            status.update(rejections=dict(reasons.most_common(3)),rejected=sum(reasons.values()))
            if l.REV>=40:
                # Compare eligible, observed trades only after the latest account reset.
                status['comparison']=league.compare({n:dict(closed=gate.closed(s,n)) for n in NAMES})
                status['last_price']=s.get('price')
            return dict(status,rows=rows,alerts=s['alerts'][-3:],next=next_time(time.time()),
                proof=gate.progress(s) if l.REV>=40 else None)
    def step(self,reader,q,path):
        reader.check()
        if not reader.clock.report.get('active'):return self.fault('Saat doğrulanmadı')
        x=reader.api.symbol_info(reader.symbols['XAUUSD'])
        if not valid_symbol(x):return self.fault('XAUUSD sözleşmesi 100 ons, adım 0,01 lot ve fiyat adımı 0,01 USD olmalı.')
        reader.check()
        self.update(q,int(time.time()*1000),path,reader.clock.shift)
    def update(self,q,now,path=None,offset=0,injected=None):
        with self.lock:
            ms,bid,ask=q['ms'],q['bid'],q['ask'];s=self.s
            if not(0<=now-ms<=12000 and 0<bid<ask and math.isfinite(ask)):return self.fault('Fiyat eski, ileri saatli veya geçersiz')
            if ms<=s['last']:return
            gap=self.disconnected or bool(s['last'] and ms-s['last']>60000)
            t=ms//900000*900
            was_open={k for k,b in s['b'].items() if b['w']['pos']}
            ticks=[]
            if was_open and path and not gap:
                with closing(recorder.db(path)) as c:
                    ticks=c.execute("select ms,bid,ask from quotes where symbol='XAUUSD' and ms>? and ms<=? order by ms",(s['last'],ms)).fetchall()
            ticks.append((ms,bid,ask))
            for k in was_open:
                box=s['b'][k]
                for tick in sorted(ticks,key=lambda a:(a[0],a[1] if box['w']['pos']['d']>0 else -a[2])):
                    advance(box,*tick,gap)
                    if not box['w']['pos']:break
            self.disconnected=False;s.update(last=ms,issue='',price=[bid,ask])
            if gap:
                s.update(seen=max(t,s['seen']),action='BEKLE',why='Akış yenilendi. Sonraki kapanış bekleniyor.')
                if l.REV>=40 and s['approval']:s['gate_note']='Kesinti. Yeni ve eksiksiz kapanışta onay yeniden denetlenir.'
            if l.REV>=40:
                old=s['approval']
                gate.watch(s,ms)
                if old!=s['approval']:self.save()
            if not s['enabled'] or t<=s['seen'] or not strategy.window(t) or t*1000<=s['started']:
                if not strategy.window(t) and s['enabled']:s.update(why='Giriş saatleri dışında. Fiyat izleniyor.',action='BEKLE')
                if was_open or gap:self.save()
                return
            if now>t*1000+45000:
                s.update(seen=t,why='Kapanış gecikti. Geriye dönük giriş yok.',action='BEKLE');self.save();return
            if injected is not None:e=injected
            else:
                with closing(recorder.db(path)) as c:
                    c.execute('BEGIN')
                    hit,pending=paper.decision_at(c,t,offset)
                    if pending:s.update(why=pending,action='BEKLE');self.save();return
                    frames=telemetry.load_frames(c,t,offset) if hit else None
                e=l.event(t,frames,hit,regime.classify_regime(frames,bid,ask,t),bid,ask,0) if hit else None
            s.update(seen=t,checks=s['checks']+1,action='BEKLE',why='Yapı oluşmadı. Bir sonraki kapanış beklenecek.')
            if l.REV>=40 and s['approval']:s['gate_note']='İleri doğrulandı · yalnız sanal · '+s['approval']['name']
            if not e:self.save();return
            s['hits']+=1
            for m in PLAN['costs']:
                candidate=e
                if m>1:
                    from dataclasses import replace
                    rg=e['rg']
                    if e['f']['spread']*m>=.12:rg=replace(rg,regime='CHAOS',reasons=rg.reasons+('SPREAD_SHOCK',))
                    candidate=dict(e,rg=rg,f=dict(e['f'],spread=e['f']['spread']*m))
                pick=decide(l.SEL,candidate,s['b'],m)
                for n in NAMES:
                    b=s['b'][key(n,m)]
                    if b['paused'] or b['since']>=t*1000 or b.get('resume_after',0)>=t*1000 or key(n,m) in was_open:continue
                    consider(b,n,candidate,ms,pick if n==l.SEL else {},l.CODE+'-'+str(b['cycle']))
            s['why']='Yapı gölge hesaplarda değerlendirildi. Sonuçlar ayrı kaydediliyor.'
            alert=None
            if l.REV>=40:
                gate.evaluate(s,ms)
                if s['approval'] and 'MAIN' not in was_open:
                    name=s['approval']['name'];b=s['b']['MAIN']
                    a=consider(b,name,e,ms,decide(name,e,s['b'],1),l.CODE+'-main','main')
                    s.update(action=a['action'],why=a['reason'],valid_until=t*1000+45000)
                    if a['action']!='BEKLE':
                        s['why']=name+' · '+strategy.KIND_LABELS[e['hit']['k']]+'. Risk kontrolü geçti. Stop '+str(a['stop'])+' USD.'
                    if not a['reason']=='Kurallar ve risk uygun':s['blocks']+=1
                    elif (a['score'] or 0)>=80 and not silent(t,s['quiet']):
                        alert=f"XAUUSD {a['action']} · {name} · {a['regime']} · {a['score']:.0f} puan · Makas {a['spread']:.2f} + kayma/komisyon 0,17 USD/ons · Stop {a['stop']:.2f} · {a['tr'][11:16]}:45 TR son"
                        s['alerts'].append(alert)
                elif not s['approval']:s['why']='Doğrulama bekliyor. Gölge hesaplar sonuç topluyor.'
            self.save()
            if alert:guardian.notice(alert)

