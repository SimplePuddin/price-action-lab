import gate,copy,time
from unittest.mock import patch
def fake_series(endms=None):
    s=forward.fresh();start=(endms-210*gate.DAY) if endms else m.stamp('2023-01-02')*1000
    s.update(started=start,last=start+210*gate.DAY,issue='')
    for b in s['b'].values():
        if b['name']=='MAIN':continue
        for i in range(200):
            ms=start+(i+1)*gate.DAY
            b['log'].append(dict(id='synthetic-'+str(i),features=dict(dir=1,strength=None),action='SANAL LONG'))
            b['closed'].append(dict(ms=ms,end=ms+900000,t=ms//1000,r=1 if b['name']!=l.BASE else .1,
                net=10 if b['name']!=l.BASE else 1,event='synthetic-'+str(i),regime='TREND_UP',eligible=True,
                gap=False,balance=10000,spread_cost=.2,commission=.07,slippage=.1))
    return s
s=forward.fresh();gate.evaluate(s,1000)
check(s['approval'] is None and s['b']['MAIN']['w']['n']==0,'no historical promotion')
s=fake_series()
for b in s['b'].values():
 if b['m']==2:
    for x in b['closed']:x['r']=-1
gate.evaluate(s,s['last'])
check(s['approval']==None and s['decision'] is not None,'negative stress fails even if other results positive')
s=fake_series()
gate.evaluate(s,s['last'])
check(s['approval']['name'] in gate.CHALLENGERS,'synthetic gate supported candidate')
a=s['approval']['name']
gate.rollback(s,s['last'],'test')
check(s['approval'] and s['approval']['name']!=a,'rollback only to another confirmed candidate')
s['b']['MAIN']['w']['eqdd']=.07;gate.watch(s,s['last'])
check(not s['approval'],'drawdown locks main without erasing its loss')
check(forward.silent(20*3600,[22,8]) and not forward.silent(10*3600,[22,8]),'TR quiet hours midnight')
with tempfile.TemporaryDirectory() as tmp:
    g=forward.Scanner(Path(tmp))
    e=next(a for a in ev if a['t']==r['books'][l.BASE]['closed'][0]['t'] and a['hit']['k']<3)
    t=e['t'];ms=t*1000; e=copy.deepcopy(e);e['obs']['final_score']=91
    g.s=fake_series(ms);g.s.update(last=ms-2000,enabled=True,seen=t-900,quiet=[0,0]);g.disconnected=False
    def send():g.update(dict(ms=ms+200,bid=e['bid'],ask=e['bid']+.2),ms+200,injected=e)
    with patch.object(forward.guardian,'notice') as notify:
        send();send()
        check(len(g.s['alerts'])==1 and notify.call_count==1 and g.s['b']['MAIN']['w']['pos'] is not None,'synthetic opportunity emitted once')
        g=forward.Scanner(Path(tmp));send()
        check(g.s['b']['MAIN']['w']['pos']['gap'] and notify.call_count==1,'restart cannot replay signal')
        g.update(dict(ms=ms+70000,bid=e['bid'],ask=e['bid']+.2),ms+70000,injected=e)
        check(g.s['seen']==t,'sleep recovery no new trade')
        g.update(dict(ms=ms+71000,bid=e['bid'],ask=e['bid']+.2),ms+70000,injected=e)
        check(g.s['issue'] and g.s['action']=='BEKLE','clock skew blocks entries')
        g.close()
check(len(r['timeline']['rows'])==r['counts']['Tarama'],'complete decision schedule')
