"""As-of nearest neighbors. Standardization fitted only on completed training rows."""
from statistics import fmean,pstdev
import math
from market import PLAN
COLUMNS=('strength','vol','body','upper','lower','distance','spread','hour')
P=PLAN['selection']
def database(b):
    features={a['id']:a['features'] for a in b['log']}
    return [dict(t=r['t'],end=r['end'],r=r['r'],f=features[r['event']]) for r in b['closed'] if r['eligible']]
def recall(f,t,stored):
    seen=set();pool=[]
    def complete(a):return all(a.get(k) is not None for k in COLUMNS)
    if not complete(f):return dict(n=0,why='Eksik özellik')
    for x in stored:
        if x['end']>=t*1000 or x['t']>=t or x['t'] in seen:continue
        a=x['f']
        if a['dir']!=f['dir'] or not complete(a):continue
        seen.add(x['t']);pool.append(x)
    if len(pool)<P['memory_min']:return dict(n=0,why='Yeterli örnek yok')
    scales=[max(0.01,pstdev(x['f'][k] for x in pool)) for k in COLUMNS]
    pairs=[]
    for x in pool:
        a=x['f'];same=a['session']==f['session']
        dist=math.sqrt(sum(((a[k]-f[k])/z)**2 for k,z in zip(COLUMNS,scales))+(not same)+(a['kind']!=f['kind']))
        if dist<=P['radius']:
            pairs.append(dict(t=x['t'],end=x['end'],distance=round(dist,4),r=x['r'],
                reason='Yön aynı'+(' · aynı seans' if same else '')+(' · aynı yapı' if a['kind']==f['kind'] else '')))
    best=sorted(pairs,key=lambda x:(x['distance'],-x['t']))[:P['k']]
    if len(best)<P['memory_min']:return dict(n=len(best),why='Yeterli örnek yok')
    rs=[x['r'] for x in best]
    return dict(n=len(best),mean=round(fmean(rs),5),positive=sum(z>0 for z in rs),
        low=min(rs),high=max(rs),nearest=best)
def decisions(events,base,picks):
    db=database(base);found={};out={}
    for e in events:
        if e['hit']['k']>=4:continue
        t=e['t'];p=dict(picks[t]);m=recall(e['f'],t,db)
        if 'selected' in p and m.get('mean',0)<0:p['why']='Benzer geçmiş negatif'
        out[t]=p;found[t]=m
    return out,found
def extend(r,events,d,tick,core):
    base=r['books'][core.BASE];s=r['books'][core.SEL]
    picks,found=decisions(events,base,s['picks'])
    b=core.run(d,events,core.SEL,r['run']+'-M',tick,picks=picks)
    b['picks']=picks;r['books'][core.SEL]=b
    r['memory']=dict(examples=[dict(t=t,**v) for t,v in found.items()],without=s['summary'],with_memory=b['summary'],
        excluded=b['reject'].get('Benzer geçmiş negatif',0))

