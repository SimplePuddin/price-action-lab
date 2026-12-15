"""Rebuild the user's price core in a temporary directory, compare every candidate to JS."""
import sys,json,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]
# Optional independent check against the original user archive (unpacked separately).
base=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/'V8'
sys.path.insert(0,str(base/'Test'))
from tekrar import load,scan
sys.path.insert(0,str(root/'bridge'))
from strategy import scans
series=load('XAUUSD_UTC')
for shift in (0,2,3):
    shifted=[(t+shift*60,r) for t,r in series]
    _,signals,num=scan(shifted,shift,2026,2026)
    code=(root/'web/v8core.js').read_text(encoding='utf8')+"""
const a=JSON.parse(require('fs').readFileSync(0,'utf8'))
console.log(JSON.stringify(scan8(a,Number(process.argv[1]))))
"""
    expected=signals[1]
    out=subprocess.check_output(['node','-e',code,str(shift*3600)],input=json.dumps([[t*60,*r] for t,r in series]),text=True)
    actual=json.loads(out)
    cand=list(scans([[t*60,*r] for t,r in series],shift*3600))
    hits=[(t,h) for t,h in cand if h]
    if '--save' in sys.argv:
        target=root/'tests'/('v8_utc'+str(shift)+'.json')
        native=[dict(t=t*60,d=d,close=close,edge=arr[0],amp=arr[1],pivot=arr[2],k=arr[3]) for t,(d,close,arr) in sorted(expected.items())]
        target.write_text(json.dumps(dict(valid=num,hits=native),indent=2))
    assert num==len(cand) and len(hits)==len(actual['hits'])
    for (t,h),other in zip(hits,actual['hits']):
        assert t==other['t']
        for key in ('edge','amp','pivot','d','k'):
            assert abs(h[key]-other[key])<1e-9
    assert num==actual['valid']
    assert len(actual['hits'])==len(expected)>0
    for h in actual['hits']:
        d,close,(edge,amp,pivot,f,*rest)=expected[h['t']//60]
        assert h['d']==d and h['k']==f
        for k,v in [('edge',edge),('amp',amp),('pivot',pivot)]:assert abs(h[k]-v)<1e-9
    print('PASS • Python JS V8 • UTC offset',shift,'• M5',len(series),'• eligible',num,'• matched setups',len(expected))
