import memory
f=next(e['f'] for e in ev if e['f']['strength'] and e['f']['vol'])
pool=[dict(t=i,end=(i+1)*1000,f=f,r=1.) for i in range(10)]
m1=memory.recall(f,9,pool+pool)
check(m1['n']==8 and m1['mean']==1 and max(z['end'] for z in m1['nearest'])<9000,'memory excludes duplicates and unavailable labels')
check(memory.recall(f,9,pool[:3])['n']==0,'thin memory abstains')
