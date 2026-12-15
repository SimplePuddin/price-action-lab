"""One causal research and paper contract. Core decision functions never import MT5."""
import csv, io, sys, collections, hashlib, json, math, random, statistics
from dataclasses import asdict,replace
from datetime import datetime,timezone
from market import ROOT, PLAN, archive, rawtime, digest
import paper, walkforward as wf, strategy, diagnostics as diag, regime, candidates as ca, overextension as oe, telemetry

V=(ROOT/'VERSION').read_text().strip()
REV=int(V.replace('.',''))
if REV>=32:import selector
if REV>=33:import memory
if REV>=34:import exits
if REV>=35:import context
if REV>=36:import learning
if REV>=37:import league
BASE='V8_TAM'; K12='V8_K12'; ELMA='ELMA_TREND'; LIM='LIMON_KIRILIM'; SEL='SECICI'; REJECT='KIRAZ_RANGE'
FAMILY=[BASE,K12,ELMA]
RULES={
 BASE:('Referans','K1 + K2 + K3','Sabit karşılaştırma',('archive','shadow')),
 K12:('Gölge aday','K1 + K2','K3 etkisini ayır',('archive','shadow','main')),
 ELMA:('Öncelikli aday','Trend yönünde K1 + K2','Yeni dönem bekleniyor',('archive','shadow','main')),
 SEL:('Birleşik aday','Rejim ve geçmiş eşleşme','Katkıyı ölç',('archive','shadow','main')),
 LIM:('Araştırma','Seans kırılımı','Yalnız çevrimdışı',('archive',)),
 REJECT:('Elendi','Yatay piyasa dönüşü','İki arşivde negatif. Eski raporlar korunur.',())}
if REV<32:del RULES[SEL]
def allowed(name,mode):
    return name in RULES and mode in RULES[name][3]
def fingerprint():
    files=sorted((ROOT/'bridge').glob('*.py'))
    return digest([PLAN,V,[(f.name,hashlib.sha256(f.read_bytes()).hexdigest()) for f in files if f.name!='dashboard.py']])
CODE=fingerprint()
def registry():
    return [dict(id=n,status=r[0],summary=r[1],reason=r[2],modes=r[3],version=V,code=CODE,
      history=['FAZ3 · keşif','3.1 · '+r[0]]) for n,r in RULES.items()]

def week(t):return (int(t)+259200)//604800
def blocks(rows,seed=42):
    if not rows:return None
    a,b=week(rows[0]['ms']/1000),week(rows[-1]['end']/1000)
    groups=[0.]*(b-a+1)
    for x in rows:groups[week(x['end']/1000)-a]+=x['r']
    if len(groups)<2:return None
    rng=random.Random(seed);n=len(groups)
    sims=sorted(sum(rng.choices(groups,k=n)) for _ in range(1000))
    return dict(weeks=n,lo=round(sims[24],3),median=round(sims[499],3),hi=round(sims[974],3))
def metrics(rows):
    s=wf.summarize(rows);chain=worst=0
    for x in rows:
        chain=chain+1 if x['net']<0 else 0;worst=max(chain,worst)
    return dict(s,cost=round(sum(r['commission']+r['slippage']+r['spread_cost'] for r in rows),2),
        worst=worst,overshoot=sum(x['r'] < -1.00001 for x in rows),day_breach=sum(bool(x.get('day_breach')) for x in rows))
def features(frames,hit,rg,t,bid,ask):
    h4,h1,m,b=frames
    o,h,l,c=m[-1][1:5];span=max(h-l,1e-8)
    atr=oe.atr14(m) or hit['amp']
    return dict(dir=hit['d'],kind=hit['k'],strength=rg.efficiency_h1,vol=rg.atr_ratio_m15,
        body=abs(c-o)/span,upper=(h-max(c,o))/span,lower=(min(c,o)-l)/span,
        distance=(c-hit['edge'])*hit['d']/atr,spread=(ask-bid)/atr,
        hour=(t%86400)/3600,session=diag.session_at(t),atr=atr,
        H4=strategy.structure(h4[-6:]),H1=strategy.structure(h1[-6:]),M15=1 if c>o else -1,
        M5=1 if b[4]>b[1] else -1)
def event(t,frames,hit,rg,bid,ask,i,news=False):
    obs=telemetry.observe(t,hit,frames,bid,ask) if hit['k']<4 else oe.measure(frames[2],frames[1],hit['d'],bid,ask)
    return dict(t=t,i=i,hit=hit,bid=bid,spread=ask-bid,rg=rg,news=news,obs=obs,
                f=features(frames,hit,rg,t,bid,ask))
def collect(d,tick,calendar=()):
    d.trace=[]
    bars=d.bars; stream=wf.FrameStream(d); data=[];counts=collections.Counter(); regimes=collections.Counter()
    for i in range(1,len(bars)+1):
        if i%5000==0:tick('Kapalı mum taraması',i)
        # Only complete intraday decision boundaries can use the strategy.
        z=stream.step(i,())
        if not z:continue
        counts['Tarama']+=1
        trace=[bars[i-1][0]+300,z.detected.regime or 'BELİRSİZ','Eksik üst mum']
        d.trace.append(trace)
        if not z.ready:counts['Eksik üst mum']+=1;continue
        if i==len(bars) or bars[i][0]!=bars[i-1][0]+300:counts['Açılış yok']+=1;trace[2]='Açılış yok';continue
        t,bid,*_=bars[i];ask=bid+bars[i][5];frames=z.frames
        rg=z.detected
        news=bool(calendar and context.near(t,calendar))
        if news:rg=replace(rg,regime='CHAOS',reasons=rg.reasons+('NEWS',))
        regimes[rg.regime or 'BELİRSİZ']+=1
        hit=strategy.evaluate_frames(*frames)
        trace[1:]=[rg.regime or 'BELİRSİZ','Yapı' if hit else 'Yapı yok']
        if hit:
            e=event(t,frames,hit,rg,bid,ask,i,news)
            if REV>=35:e['context']=context.snapshot(t,d,calendar)
            data.append(e);counts['Yapı']+=1
        else:counts['Yapı yok']+=1
        if diag.session_at(t) in ('NY_OPEN','LONDON_OPEN'):
            sig=ca.Candidate(LIM).evaluate(frames,rg,bid,ask,t)
            if sig:data.append(event(t,frames,sig.hit,rg,bid,ask,i,news))
    return data,dict(counts),dict(regimes)
def state(cost=1):
    s=paper.initial(dict(initial=float(PLAN['capital']),fee=PLAN['fee']*cost,slip=PLAN['slip']*cost))
    s.update(run=True,eqpeak=s['balance'],eqdd=0.,cost_mult=cost)
    return s
def mark(s,v):
    equity=s['balance']+v
    s['eqpeak']=max(s['eqpeak'],equity)
    s['eqdd']=max(s['eqdd'],1-equity/s['eqpeak'])
def permitted(n,e):
    h=e['hit'];r=e['rg']
    if n==LIM:return h['k']==5
    if h['k']>3:return False
    if n==BASE:return True
    if n==K12:return h['k']<3
    if n==ELMA:return h['k']<3 and r.regime==('TREND_UP' if h['d']>0 else 'TREND_DOWN')
    return False
def enter(s,n,e,mode='archive',factor=1,chosen=None,policy='BASELINE_2R',adapt=True,ms=None):
    if not allowed(n,mode) or (chosen is not None and (chosen not in FAMILY or not allowed(chosen,'shadow'))):
        return 'İzin yok'
    if not permitted(chosen or n,e):return 'Kural dışı'
    if e['rg'].regime=='CHAOS' and n!=BASE and n!=K12:return 'Şok filtresi'
    t=e['t'];bid=e['bid'];ask=bid+e['spread']*factor
    if not math.isfinite(ask) or not 0<bid<ask:return 'Geçersiz fiyat'
    if s['pos']:return 'Açık pozisyon'
    sig=ca.Signal(chosen or n,t,e['hit'])
    hist=s['history']
    if not adapt:s['history']={str(k):[] for k in range(1,6)}
    try:why=ca.open_position(s,sig,ms if ms is not None else t*1000,bid,ask)
    finally:s['history']=hist
    if s['pos'] and REV>=34:why=exits.adjust(s,e,policy) or why
    return '' if s['pos'] else why
def audit(e,n,run,why,chosen=None,mode='archive',source='UTC',model='kural',factor=1):
    t=e['t'];rg=e['rg']
    return dict(id=digest([run,n,t,e['hit']['k'],factor,mode])[:24],schema='LAB4/1',run=run,
       code=CODE,version=V,symbol='XAUUSD',t=t,utc=wf.iso(t),tr=wf.iso(t+10800)[:19]+'+03:00',
       cut=t,source=source,mode=mode,name=n,selected=chosen or n,model=model,
       action='BEKLE' if why else ('SANAL LONG' if e['hit']['d']==1 else 'SANAL SHORT'),reason=why or 'Kurallar ve risk uygun',
       regime=rg.regime or 'BELİRSİZ',regime_why=rg.reasons,features=e['f'],ctx=e.get('context'),bid=e['bid'],
       spread=e['spread']*factor,fee=PLAN['fee']*factor,slip=PLAN['slip']*factor,
       score=e['obs'].get('final_score'),risk=0)
def settled(s,r):
    mark(s,0);r['day_breach']=s['balance']<.995*s['day_base']-1e-6
    return r

def simulate(data,e,s,policy,factor=1,favorable=False):
    """Run exactly one position. No consumer receives the outcome until its close."""
    p=s['pos'];d=p['d'];previous=e['t'];both=False
    if REV>=34 and policy!='BASELINE_2R':
        return exits.follow(data,e,s,policy,factor,favorable,mark)
    for i in range(e['i'],len(data.bars)):
        t,o,h,l,c,sp=data.bars[i];sp*=factor
        if t-previous>300:p['gap']=True
        previous=t
        for ms,x,opening in diag.vertices((t,o,h,l,c,sp),d,favorable):
            if ms<=p['ms']:continue
            if not opening:
                if l+(sp if d<0 else 0)<=min(p['sl'],p['tp']) and h+(sp if d<0 else 0)>=max(p['sl'],p['tp']):both=True
                x=min(max(p['sl'],p['tp']),max(min(p['sl'],p['tp']),x))
            q=diag.quote(x,d,sp)
            val=paper.settle(p,s['cfg'],*q)['net']
            mark(s,val)
            r=paper.exit_tick(s,ms,*q)
            if r:
                r['ambiguous']=both
                return r
    return None
def run(data,events,name,rid,tick,*,factor=1,policy='BASELINE_2R',adapt=True,picks=None,favorable=False):
    if not allowed(name,'archive'):raise ValueError('Kapalı strateji')
    s=state(factor);trades=[];log=[];reject=collections.Counter();busy=-1
    for j,e in enumerate(events):
        if j%250==0:tick('Sanal hesaplar',len(data.bars))
        if (name==LIM)!=(e['hit']['k']==5):continue
        t=e['t'];pick=picks.get(t,{}) if picks is not None else {}
        chosen=pick.get('selected');why=pick.get('why','')
        if busy>=t*1000:why='Açık pozisyon'
        if not why:why=enter(s,name,e,factor=factor,chosen=chosen,policy=policy,adapt=adapt)
        a=audit(e,name,rid,why,chosen,source=data.source,factor=factor,model=pick.get('model','kural'))
        a.update(raw=rawtime(data,t),policy=policy,details=pick)
        log.append(a)
        if why:reject[why]+=1;continue
        p=s['pos'];a.update(risk=p['risk'],oz=p['oz'],stop=p['sl'],target=p['tp'])
        r=simulate(data,e,s,policy,factor,favorable)
        if not r:busy=10**16;continue
        busy=r['end'];settled(s,r)
        r.update(event=a['id'],regime=a['regime'],selected=chosen or name,idx=e['i'])
        b=(r['end']//1000)//300*300
        after=data.bars[e['i']+1:e['i']+1+diag.REVERSAL_BARS+max(0,(b-t)//300)]
        r['tags']=diag.classify_trade_errors(r,e['obs'],e['rg'],diag.NewsMatch(e['news']),diag.NewsMatch(),
            post_stop_bars=tuple(x for x in after if x[0]>b))
        trades.append(r)
    return dict(name=name,policy=policy,multiplier=factor,closed=trades,log=log,reject=dict(reject),open=s['pos'],
         summary=dict(metrics(trades),equity_dd=round(100*s['eqdd'],5),balance=s['balance']))
def periods(d,trades):
    windows=wf.split_windows(d)
    start=windows[0].end
    test=[r for r in trades if r['ms']>=start*1000]
    folds=[dict(start=wf.iso(w.start),end=wf.iso(w.end),**metrics([r for r in test if w.start*1000<=r['end']<w.end*1000])) for w in windows[1:]]
    return dict(folds=folds,positive=sum(g['net_usd']>0 for g in folds),sample=metrics(test),uncertainty=blocks(test))
def paired(data,base):
    groups=collections.defaultdict(list)
    for r in base['closed']:
        p=dict(r);p['gap']=False
        e=diag.Entry(r['id'],r['idx'],p,state()['cfg'])
        for policy in diag.POLICIES:
            for order in diag.ORDERS:
                x=diag.simulate_exit(e,data,policy,order,'whole' if policy.startswith('PARTIAL') else 'full')
                groups[policy,order].append(x)
    common=set.intersection(*[{x.trade_id for x in g if x.r is not None} for g in groups.values()]) if groups else set()
    return [dict(policy=p,order=o,n=len(common),excluded=len(g)-len(common),net=round(sum(x.net_usd for x in g if x.trade_id in common),3),
          total_r=round(sum(x.r for x in g if x.trade_id in common),4)) for (p,o),g in groups.items()]
def research(options,tick=lambda *x:None):
    key=options.get('source','train')
    d=archive(key,options.get('raw'),options.get('start',''),options.get('end',''),tick)
    calendar=context.calendar(options.get('calendar','')) if REV>=35 else []
    rid=digest([PLAN,CODE,V,d.info,calendar])[:24]
    events,counts,regimes=collect(d,tick,calendar)
    books={n:run(d,events,n,rid,tick) for n in [*FAMILY,LIM]}
    base=books[BASE]
    report=dict(schema='LAB4/1',run=rid,version=V,code=CODE,source=d.info,plan=PLAN,registry=registry(),
        counts=counts,regimes=regimes,paired=paired(d,base),books=books,
        fixed=run(d,events,BASE,rid+'F',tick,adapt=False)['summary'],kind='Keşif · ana cüzdana aktarılmaz')
    if REV>=32:selector.extend(report,events,d,tick,sys.modules[__name__])
    if REV>=33:memory.extend(report,events,d,tick,sys.modules[__name__])
    if REV>=34:exits.extend(report,events,d,tick,sys.modules[__name__])
    if REV>=35:report['context']=context.study(d,calendar)
    if REV>=36:learning.extend(report,events,d,tick,sys.modules[__name__])
    if REV>=37:report['race']=league.compare(books)
    for name,b in books.items():
        b.update(periods(d,b['closed']))
        if REV>=35 and calendar:
            for x in b['closed']:
                if x['reason']=='Stop' and context.near(x['end']//1000,calendar):
                    x['tags']=tuple(k for k in x['tags'] if k!='NORMAL_EDGE_VARIANCE')+('NEWS_SHOCK',)
        b['stress']=[b['summary']]
        b.pop('picks',None)
    for f in PLAN['costs'][1:]:
        cost_events=[]
        for e in events:
            rg=e['rg']
            if e['f']['spread']*f>=.12 and rg.regime!='CHAOS':
                rg=replace(rg,regime='CHAOS',reasons=rg.reasons+('SPREAD_SHOCK',))
            cost_events.append(dict(e,rg=rg,f=dict(e['f'],spread=e['f']['spread']*f)))
        alt={n:run(d,cost_events,n,rid,tick,factor=f) for n in [*FAMILY,LIM]}
        if REV>=32:
            picks=selector.decisions(cost_events,alt,sys.modules[__name__])
            if REV>=33:picks,_=memory.decisions(cost_events,alt[BASE],picks)
            alt[SEL]=run(d,cost_events,SEL,rid,tick,factor=f,picks=picks)
        for n,b in alt.items():books[n]['stress'].append(b['summary'])
    # Compact timeline. Offset + source hash + cut uniquely identify each closed observation.
    if REV>=40:report['timeline']=dict(key=rid+' / XAUUSD / UTC',columns=['cut','regime','reason'],rows=d.trace)
    report['audit']=json.loads((ROOT/'saat.json').read_text('utf8'))
    return report
if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser();cli.add_argument('--source',choices=['train','utc','csv'],default='train')
    cli.add_argument('--file');cli.add_argument('--events');cli.add_argument('--start',default='');cli.add_argument('--end',default='')
    a=cli.parse_args()
    if a.file:a.raw=open(a.file,encoding='utf-8-sig').read()
    if a.events:a.calendar=open(a.events,encoding='utf-8-sig').read()
    print(paper.encode(research(vars(a))))

