import exits
check(len(r['policies']['choices'])==8 and len(r['paired'])==16,'exit matrix 8 x 2 and full stress')
check(r['policies']['choices'][0]['cost'][0]==r['books'][l.BASE]['summary'],'independent reference accounting')
def synthetic(oz,high,low,next_open=100,delta=300):
 s=l.state();s['pos']=dict(entry=100.25,d=1,oz=oz,sl=99,tp=103,deadline=99999999,risk=oz*1.37,ms=300000,k=1,spread=.2,gap=False)
 return wf.MarketData([(300,100,high,low,100,.2),(300+delta,next_open,high,low,100,.2)]),{'t':300,'i':0,'f':{'atr':1}},s
check(l.simulate(*synthetic(1,104,98),'BASELINE_2R')['net']<0 and l.simulate(*synthetic(1,104,98),'BASELINE_2R',favorable=True)['net']>0,'intrabar orders differ')
check(l.simulate(*synthetic(1,101,99.5,97,600),'BASELINE_2R')['net']==-3.37,'gap first available quote')
check(l.simulate(*synthetic(1,104,99.5),'PARTIAL_1R_50_BE')['cut']==0 and l.simulate(*synthetic(3,104,99.5),'PARTIAL_1R_50_BE')['cut']==1,'whole unit partial exit')
