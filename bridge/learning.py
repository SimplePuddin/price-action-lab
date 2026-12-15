"""Local, deterministic, binary logistic regression. No fit or normalization on test rows."""
from statistics import fmean,pstdev
from math import exp
from market import PLAN,digest
from memory import COLUMNS
from collections import Counter
FIELDS=COLUMNS+('dir','kind','H1','H4','M5')
def vector(f):return [f[k] for k in FIELDS]+[float(f['session']==s) for s in ('LONDON_OPEN','NY_OPEN')]
def sigmoid(a):return 1/(1+exp(max(-35,min(35,-a))))
def fit(rows,penalty):
    x=[z['v'] for z in rows]
    mu=list(map(fmean,zip(*x)));sig=[max(pstdev(a),.001) for a in zip(*x)]
    design=[[1.]+[(v-u)/w for v,u,w in zip(r,mu,sig)] for r in x]
    beta=[0.]*len(design[0])
    for i in range(240):
        grad=[0.]+[penalty*b for b in beta[1:]]
        for z,v in zip(rows,design):
            err=(sigmoid(sum(a*b for a,b in zip(v,beta)))-z['y'])/len(x)
            for j,xj in enumerate(v):grad[j]+=err*xj
        beta=[b-.14*g for b,g in zip(beta,grad)]
    return dict(mu=mu,sig=sig,beta=beta,penalty=penalty)
def predict(z,model):
    return sigmoid(model['beta'][0]+sum((v-u)/w*b for v,u,w,b in zip(z['v'],model['mu'],model['sig'],model['beta'][1:])))
def scores(rows,probs):
    bins=[];error=0
    for k in range(5):
        subset=[(z['y'],p) for z,p in zip(rows,probs) if min(4,int(p*5))==k]
        if subset:
            obs,pred=map(fmean,zip(*subset))
            bins.append(dict(n=len(subset),observed=round(obs,4),prediction=round(pred,4)))
            error+=abs(pred-obs)*len(subset)
    return dict(brier=round(fmean((z['y']-p)**2 for z,p in zip(rows,probs)),6),ece=round(error/len(rows),6),bins=bins)
def split(rows,a,b):
    return [[x for x in rows if x['t']>=l and x['end']<h*1000] for l,h in ((0,a),(a,b),(b,4102444800))]
def extend(r,events,d,tick,core):
    P=PLAN['selection'];base=r['books'][core.BASE]
    by={x['event']:x for x in base['closed'] if x['eligible']}
    samples=[]
    for x in base['log']:
        if x['id'] not in by:continue
        v=vector(x['features'])
        if None in v:continue
        row=by[x['id']]
        samples.append(dict(v=v,y=int(row['net']>0),r=row['r'],t=x['t'],end=row['end'],
                            rule=bool(x['features']['kind']!=3 and x['regime'].startswith('TREND'))))
    a,b=[d.bars[int(len(d.bars)*f)][0] for f in PLAN['split']]
    train,val,test=split(samples,a,b)
    z=r['model']=dict(counts=list(map(len,(train,val,test))),bounds=[a,b],excluded=len(base['closed'])-sum(map(len,(train,val,test))),
                    status='Yeterli örnek yok',use='Kurallar',confidence=None,fields=FIELDS+('London','NewYork'))
    if any(u<v for u,v in zip(z['counts'],P['model_min'])) or len(set(x['y'] for x in train))<2:return
    tick('Yerel model sınavı',len(d.bars))
    # Fixed hyperparameter grid, selected on validation only.
    models=[fit(train,h) for h in (.03,.3)]
    model=min(models,key=lambda m:scores(val,[predict(x,m) for x in val])['brier'])
    prob=fmean(x['y'] for x in train)
    rates={flag:(sum(x['y'] for x in train if x['rule']==flag)+2*prob)/(sum(x['rule']==flag for x in train)+2) for flag in (True,False)}
    win=fmean(x['r'] for x in train if x['y']);loss=fmean(x['r'] for x in train if not x['y'])
    pp=[predict(x,model) for x in test]
    vs=scores(val,[predict(x,model) for x in val])
    baseline=scores(test,[prob]*len(test));rule=scores(test,[rates[x['rule']] for x in test]);trial=scores(test,pp)
    validate=vs['ece']<=P['max_ece'] and vs['brier']+P['brier_gain']<scores(val,[prob]*len(val))['brier']
    calibrated=validate and trial['ece']<=P['max_ece'] and trial['brier']+P['brier_gain']<min(rule['brier'],baseline['brier'])
    z.update(model=model,version=digest(model)[:16],metrics=dict(validation=vs,base=baseline,rule=rule,model=trial))
    picks={};pred=[]
    for e in events:
        if e['hit']['k']>3:continue
        t=e['t'];why='Sınav dışında'
        if t>=b:
            v=vector(e['f']);why='Özellik eksik'
            if None not in v:
                p=predict({'v':v},model);er=p*win+(1-p)*loss
                pred.append(dict(t=t,confidence=round(p,4) if calibrated else None,expected_r=round(er,4)))
                why='' if er>0 else 'Tahmini net R pozitif değil'
        picks[t]=dict(selected=core.BASE,why=why,model=z['version'])
    # Independent counterfactual books, both start flat at the same boundary.
    test_events=[e for e in events if e['t']>=b]
    plain=core.run(d,test_events,core.BASE,r['run']+'-test',tick)
    filtered=core.run(d,test_events,core.BASE,r['run']+'-ml',tick,picks=picks)
    decisions={x['t'] for x in filtered['log'] if x['reason']=='Tahmini net R pozitif değil'}
    skipped=[x for x in plain['closed'] if x['t'] in decisions]
    useful=calibrated and filtered['summary']['total_r']>plain['summary']['total_r'] and filtered['summary']['net_usd']>plain['summary']['net_usd']
    z.update(status='Yeni veride sınanabilir' if useful else 'Ek katkı veya kalibrasyon yetersiz',
             points=pred,base=plain['summary'],filtered=filtered['summary'],missed=core.metrics(skipped),counterfactual=skipped,
             calibrated=calibrated,abstentions=len(decisions),weights=dict(zip(z['fields'],model['beta'][1:])))

