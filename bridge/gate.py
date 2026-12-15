"""Forward qualification. Only genuine post-freeze ledger rows, never archive imports."""
import random,math,collections
from datetime import datetime,timezone
import laboratory as core
from market import PLAN,digest
P=PLAN['gate'];DAY=86400000
CHALLENGERS=(core.K12,core.ELMA,core.SEL)
def box(s,n,m=1):return s['b'][n+'@'+str(m)]
def since(s):
    return max(s['started'],s.get('cut',0),*(b['since'] for b in s['b'].values()))
def closed(s,n,m=1):
    cutoff=since(s)
    return [x for x in box(s,n,m)['closed'] if x['ms']>cutoff and x['eligible'] and x['event'] and not x['gap']]
def evidence(s,n):
    a=closed(s,n)
    weeks=len({core.week(r['end']//1000) for r in a})
    days=(a[-1]['end']-a[0]['ms'])//DAY if a else 0
    return dict(n=len(a),weeks=weeks,days=days,
                ready=len(a)>=P['min_trades'] and days>=P['min_days'] and weeks>=P['min_weeks'])
def progress(s):
    return dict(required=[P['min_trades'],P['min_weeks'],P['min_days']],lanes={n:evidence(s,n) for n in CHALLENGERS},
       message=s.get('gate_note','Doğrulama bekliyor. Yalnız kural dondurulduktan sonra gelen uygun kapanışlar sayılır.'),
       frozen=s['freeze'][:12],count=len(s.get('retired',[])))
def bounds(a,ref):
    first=min(core.week(x['ms']/1000) for x in a+ref)
    last=max(core.week(x['end']/1000) for x in a+ref)
    r=[0.]*(last-first+1);excess=[0.]*len(r)
    for side,book in [(1,a),(-1,ref)]:
        for x in book:
            i=core.week(x['end']/1000)-first
            if side>0:r[i]+=x['r']
            excess[i]+=side*x['net']
    rng=random.Random(P['seed']);R=[];usd=[]
    for _ in range(P['resamples']):
        idx=rng.choices(range(len(r)),k=len(r))
        R.append(sum(r[i] for i in idx));usd.append(sum(excess[i] for i in idx))
    j=max(0,int(P['alpha']*len(R)/(P['candidates']*2))-1)
    return round(sorted(R)[j],5),round(sorted(usd)[j],5)
def judge(s,n,ms):
    r=closed(s,n);ref=closed(s,core.BASE)
    if not ref or not evidence(s,n)['ready']:return dict(name=n,passed=False,reason='Yetersiz kayıt')
    # Use the complete common observation interval, including months without trades.
    month=lambda v:datetime.fromtimestamp(v/1000,timezone.utc)
    idx=lambda v:month(v).year*12+month(v).month
    groups=collections.Counter()
    for x in r:groups[idx(x['end'])]+=x['net']
    rate=sum(v>0 for v in groups.values())/max(1,idx(ms)-idx(since(s))+1)
    lo,edge=bounds(r,ref)
    stress=[sum(x['r'] for x in closed(s,n,f)) for f in PLAN['costs']]
    books=[box(s,n,f) for f in PLAN['costs']]
    dd=max(b['w']['eqdd'] for b in books)
    losses=core.metrics(r)['worst']
    ok=(lo>0 and edge>0 and min(stress)>P['stress_min_r'] and rate>=P['win_months']
        and dd<=P['max_equity_dd'] and losses<P['max_loss_chain'] and not any(b['paused'] for b in books))
    return dict(name=n,passed=ok,lo=lo,edge=edge,positive=rate,dd=dd,stress=stress,losses=losses)
def revoke(s,reason,reset=False):
    if s.get('approval'):s['retired'].append(dict(approval=s['approval'],why=reason,ts=s['last']))
    s.update(approval=None,gate_note=reason+' · Doğrulama bekliyor',action='BEKLE')
    if reset:
        if s.get('decision'):s.setdefault('epochs',[]).append(s['decision'])
        s.update(decision=None,cut=max(s.get('cut',0),s['last']))
def evaluate(s,ms):
    if s['freeze']!=core.CODE or s['decision'] or not s['started'] or s['issue']:return
    if not all(evidence(s,n)['ready'] for n in CHALLENGERS):return
    if any(b['paused'] for b in s['b'].values()):return
    results=[judge(s,n,ms) for n in CHALLENGERS]
    s['decision']=dict(results=results,time=ms,plan=digest(PLAN),code=core.CODE)
    passing=sorted([x for x in results if x['passed']],key=lambda x:-x['edge'])
    if passing:
        selected=passing[0]['name']
        s['approval']=dict(name=selected,at=ms,code=core.CODE,plan=digest(PLAN),review=ms)
        s['gate_note']='İleri doğrulandı · yalnız sanal · '+selected
    else:s['gate_note']='Adaylar kanıt eşiğini geçemedi. Yeni bağımsız gözlem dönemi gerekli.'
def watch(s,ms):
    a=s.get('approval')
    if not a:return
    n=a.get('name')
    if (not core.allowed(n,'main') or a.get('code')!=core.CODE or a.get('plan')!=digest(PLAN) or
        not s.get('decision') or not any(x['passed'] and x['name']==n for x in s['decision']['results'])):
        return revoke(s,'Onay kimliği uyuşmuyor')
    main=s['b']['MAIN'];recent=[x for x in main['closed'] if x['ms']>=a['at']]
    if (main['w']['eqdd']>P['max_equity_dd'] or core.metrics(recent)['worst']>=P['max_loss_chain'] or
        ms-a['at']>DAY*P['expiry_days']):
        return rollback(s,ms,'Düşüş, kayıp serisi veya süre eşiği')
    if ms-a['review']>=P['recheck_days']*DAY:
        f=[x for x in recent if x['ms']>=a['review']]
        if not f or sum(x['net'] for x in f)<=0:return rollback(s,ms,'Dönem denetimi başarısız')
        a['review']=ms
def rollback(s,ms,why):
    revoke(s,why)
    # A failed portfolio risk check is global. Never wipe loss history on fallback.
    if s['b']['MAIN']['w']['eqdd']>P['max_equity_dd']:return
    excluded={a['approval']['name'] for a in s['retired']}
    if ms-s['decision']['time']>DAY*P['expiry_days']:return
    for x in sorted(s['decision']['results'],key=lambda x:-x.get('edge',0)):
        if x['passed'] and x['name'] not in excluded and judge(s,x['name'],ms)['passed']:
            s['approval']=dict(name=x['name'],at=ms,code=core.CODE,plan=digest(PLAN),review=ms)
            s['gate_note']='Geri dönüş · son doğrulanmış aday '+x['name'];break

