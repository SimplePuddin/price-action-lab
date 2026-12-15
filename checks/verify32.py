import selector
from dataclasses import replace
e=next(z for z in ev if z['hit']['k']<4)
e=dict(e,rg=replace(e['rg'],regime='TREND_UP'))
books={key:{'closed':[dict(eligible=True,end=e['t']*1000+1,r=10,regime='TREND_UP')]*100} for key in l.FAMILY}
check('selected' not in selector.choose(e,books,l),'future closures ignored')
for z in books.values():z['closed']=[dict(eligible=True,end=e['t']*1000-1,r=1,regime='TREND_UP')]*6
check(selector.choose(e,books,l)['selected'] in l.FAMILY,'earlier regime selection')
check('selected' not in selector.choose(dict(e,rg=replace(e['rg'],regime='CHAOS')),books,l),'chaos abstention')

