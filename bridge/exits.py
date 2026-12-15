"""Counterfactual exits and independent full paths. Only trained on the design section."""
import math
import diagnostics as diag, paper
from market import PLAN
def adjust(s,e,policy,locked=False):
    if policy not in PLAN['policies']:raise ValueError('Bilinmeyen çıkış')
    p=s['pos'];d=p['d'];c=s['cfg'];ref=p['entry']-d*c['slip']
    if policy=='EXTENDED_TIME_4H':p['deadline']=diag.deadline(p['ms'],4)
    if policy=='TARGET_15':p['tp']=round(ref+1.5*(ref-p['sl']),2)
    if policy=='ATR_15':
        distance=1.5*e['f']['atr']
        stop=round(ref-d*distance,2)
        unit=abs(p['entry']-stop)+c['slip']+c['fee']/100
        budget=min(.0025*s['balance']*p['learn'],s['balance']-.995*s['day_base'])
        oz=p['oz'] if locked else math.floor(min(budget/unit,s['balance']*10/p['entry'])+1e-10)
        if oz<1 or stop<=0 or distance<5*p['spread']:
            s['pos']=None
            return 'ATR bütçesi veya mesafesi yetersiz'
        p.update(sl=stop,tp=round(ref+2*(ref-stop),2),oz=oz)
        if not locked:p['risk']=unit*oz
    if p['tp']<=0 or (p['tp']-p['entry'])*d<=0:
        s['pos']=None;return 'Hedef fiyat hatası'
def follow(data,e,s,policy,factor,favorable,mark):
    p=s['pos'];d=p['d'];unit=p['risk']/p['oz'];prev=e['t'];stop=p['sl'];be=paper.break_even_mark(p,s['cfg'])
    cut=0;level=0.;partial_sp=0.;armed=False;both=False
    trigger={'BE_1R':1,'PARTIAL_1R_50_BE':1,'BE_1_5R':1.5}.get(policy)
    for i in range(e['i'],len(data.bars)):
        t,o,h,l,c,sp=data.bars[i];sp*=factor
        if t-prev>300:p['gap']=True
        prev=t
        for ms,x,opening in diag.vertices((t,o,h,l,c,sp),d,favorable):
            if ms<=p['ms']:continue
            if not opening:
                add=sp if d<0 else 0
                both|=l+add<=min(stop,p['tp']) and h+add>=max(stop,p['tp'])
            reason=''
            if d*(x-stop)<=0:
                reason='Stop' if stop==p['sl'] else 'Takip' if policy=='TRAIL' else 'Başa baş'
                if not opening:x=stop
            elif d*(x-p['tp'])>=0:
                reason='Hedef'
                if not opening:x=p['tp']
            if not reason and ms>=p['deadline']:reason='Süre sonu'
            if trigger and not armed and d*(x-be)>=trigger*unit-1e-10:
                armed=True
                if policy=='PARTIAL_1R_50_BE':
                    cut=p['oz']//2
                    level=x if opening else be+d*trigger*unit
                    partial_sp=sp
                if policy!='PARTIAL_1R_50_BE' or cut>0:stop=be
            if policy=='TRAIL' and d*(x-be)>unit:
                trial=round(x-d*e['f']['atr'],2)
                if d*(trial-stop)>0:stop=trial
            blend=(cut*level+(p['oz']-cut)*x)/p['oz']
            fee_sp=(cut*partial_sp+(p['oz']-cut)*sp)/p['oz']
            result=paper.settle(p,s['cfg'],*diag.quote(blend,d,fee_sp))
            mark(s,result['net'])
            if reason:
                row=paper.book_close(s,ms,result,reason)
                row.update(ambiguous=both,cut=cut,partial_exit=level if cut else None,final_stop=stop)
                return row
    return None
def extend(report,events,data,tick,core):
    base=report['books'][core.BASE];rid=report['run'];choices=[];paired={}
    by={e['t']:e for e in events if e['hit']['k']<4}
    split=data.bars[int(len(data.bars)*.6)][0]*1000
    for pol in PLAN['policies']:
        for fav in (False,True):
            key=pol,diag.ORDERS[int(fav)]
            paired[key]={}
            for a in base['closed']:
                e=by[a['t']];s=core.state()
                s['pos']={k:a[k] for k in ('t','ms','d','k','entry','sl','tp','oz','risk','spread','deadline','learn','amp')}
                s['pos']['gap']=False;s['day_base']=s['balance']
                if adjust(s,e,pol,True):continue
                x=core.simulate(data,e,s,pol,1,fav)
                if x:paired[key][a['t']]=x
        trips=[]
        for m in PLAN['costs']:
            b=core.run(data,events,core.BASE,rid+'-'+pol,tick,policy=pol,factor=m)
            trips.append(b['summary'])
            if m==1:
                train=core.metrics([r for r in b['closed'] if r['end']<split])
                test=core.metrics([r for r in b['closed'] if r['ms']>=split])
                ambiguous=sum(r['ambiguous'] for r in b['closed'])
                closed=b['closed']
        better=core.run(data,events,core.BASE,rid+'-lehte-'+pol,tick,policy=pol,favorable=True)['summary']
        choices.append(dict(policy=pol,cost=trips,train=train,test=test,ambiguous=ambiguous,favorable=better,closed=closed))
    ids=set.intersection(*(set(z) for z in paired.values()))
    report['paired']=[dict(policy=p,order=o,n=len(ids),excluded=len(base['closed'])-len(ids),
        net=round(sum(z[i]['net'] for i in ids),3),total_r=round(sum(z[i]['r'] for i in ids),4)) for (p,o),z in paired.items()]
    eligible=[v for v in choices if v['train']['n']>=30 and v['train']['total_r']>0]
    pick=max(eligible,key=lambda v:v['train']['total_r'],default=None)
    report['policies']=dict(split=split,choices=choices,selected=pick['policy'] if pick else 'Seçim yok')

