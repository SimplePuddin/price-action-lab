"""Point-in-time policy. It sees only eligible realized trades."""
from statistics import fmean
from market import PLAN
def choose(e,books,core):
    t=e['t'];r=e['rg'].regime;rank=[]
    if not r or r=='CHAOS':return dict(why='Şok filtresi' if r else 'Piyasa belirsiz')
    for n in core.FAMILY:
        if not core.permitted(n,e):continue
        rows=[a['r'] for a in books[n]['closed'] if a['eligible'] and a['end']<t*1000 and a['regime']==r][-30:]
        if len(rows)>=PLAN['selection']['min_history']:
            # shrink toward zero instead of favoring small samples
            rank.append((sum(rows)/(len(rows)+10),n,len(rows)))
    if not rank:return dict(why='Rejim geçmişi yetersiz')
    score,n,size=max(rank)
    if score<=0:return dict(why='Rejimde net beklenti pozitif değil',history=size)
    return dict(selected=n,history=size,estimate=round(score,5))
def decisions(events,books,core):
    return {e['t']:choose(e,books,core) for e in events if e['hit']['k']<4}
def extend(report,events,d,tick,core):
    books=report['books'];rid=report['run']
    picks=decisions(events,books,core)
    b=core.run(d,events,core.SEL,rid,tick,picks=picks); b['picks']=picks
    books[core.SEL]=b
    patches=[]
    for reg in sorted(report['regimes']):
        for n in core.FAMILY+[core.SEL]:
            rows=[x for x in books[n]['closed'] if x['regime']==reg]
            patches.append(dict(regime=reg,name=n,**core.metrics(rows)))
    report['selection']=patches

