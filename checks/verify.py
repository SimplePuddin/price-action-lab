"""Clean portable directory integration checks."""
import sys, json, ast, tempfile, subprocess, os
from pathlib import Path
root=Path.cwd()
sys.path.insert(0,str(root/'bridge'))
import laboratory as l, market as m, candidates, paper, strategy, walkforward as wf
def check(x,label):
    assert x,label
    print('PASS',label,flush=True)
def rejects(f):
    try:f()
    except (ValueError,KeyError):return True
    return False
check(all(not l.allowed(n,x) for n in (l.REJECT,'missing') for x in ('shadow','main','archive')) and rejects(lambda:candidates.Candidate(l.REJECT)),'Kiraz cannot be selected')
check(l.allowed(l.LIM,'archive') and not l.allowed(l.LIM,'shadow'),'Limon archive only')
check(all(not isinstance(n,ast.Attribute) or n.attr not in ('order_send','order_check','positions_get','orders_get') for f in (root/'bridge').glob('*.py') for n in ast.walk(ast.parse(f.read_text('utf8')))),'no order API')
check(m.offset(m.stamp('2025-03-28T17:00'))==7200 and m.offset(m.stamp('2025-03-31T17:00'))==10800 and m.offset(m.stamp('2025-10-27'))==7200,'EU winter/summer boundaries')
check(rejects(lambda:m.offset(m.stamp('2025-03-30T03:15'))),'ambiguous gap rejected')
csv='clock,open,high,low,close,spread\n2025-09-30T10:05Z,10,11,9,10,.37\n'
d=m.archive('csv',csv+'2025-09-30T10:15Z,10,12,8,11,.55')
check(d.bars[0][0]==m.stamp('2025-09-30T10:05') and d.bars[1][-1]==.2 and d.info['missing']==1,'UTC not shifted, no spread leak after gap')
check(rejects(lambda:m.archive('csv',csv+csv.splitlines()[1])),'duplicate blocked')
check(m.digest(l.PLAN)==m.digest(json.loads((root/'PLAN.json').read_text())),'frozen plan available')
d=m.archive('utc')
check(len(d.bars)==35269,'UTC archive fingerprint')
s=l.state(); w=l.state()
s['balance']-=25
check(s is not w and w['balance']==10000,'wallet isolation')
p=dict(entry=100.25,spread=.2,d=1,oz=2,risk=5)
a=paper.settle(p,w['cfg'],101,101.2)
check(a['net']==1.26 and a['commission']==.14 and a['slippage']==.2,'hand calculation with costs')
r=l.research({'source':'utc'})
check(r==l.research({'source':'utc'}),'complete deterministic replay')
check(r['books'][l.BASE]['summary']['net_usd']==-46.06 and r['books'][l.BASE]['summary']['n']==23,'FAZ3 full ledger')
ev,_,_=l.collect(d,lambda *args:None)
cut=ev[len(ev)//2]['i']
d.bars[cut:]=[(x[0],100,101,99,100,.8) for x in d.bars[cut:]]
ev2,_,_=l.collect(d,lambda *args:None)
check([x for x in ev if x['i']<cut]==[x for x in ev2 if x['i']<cut],'no changed prefix when future is replaced')
check(not any(n in r['books'] for n in (l.REJECT,'missing')),'registry check at runtime')
# Javascript is the separate old clock profile, compare the common UTC overlap.
js="""const fs=require("fs"),C=new Function(["v8core","chrono"].map(s=>fs.readFileSync("web/"+s+".js","utf8")).join("\\n")+"\\nreturn Chrono")()
const a=JSON.parse(fs.readFileSync(0,'utf8'))
const b=C.drive(a,300,{...C.defaults,adapt:true},false)
console.log(JSON.stringify([b.rows,b.trail]))"""
rows,trail=json.loads(subprocess.check_output(['node','-e',js],input=json.dumps([x[:5] for x in m.archive('utc').bars]).encode()))
py=r['books'][l.BASE]
assert len(rows)==len(py['closed'])
for a,b in zip(rows,py['closed']):
    for f in ('t','k','d','entry','exit','net','balance','sl','tp','oz'):
        assert abs(a[f]-b[f])<1e-5,(f,a[f],b[f])
check(True,'JS Python same UTC decisions, entry, exit, balance to 1e-5')
by={x['t']:x['reason'] for x in py['log']}
pairs=[(x['t'],x['reason'],by.get(x['t'])) for x in trail]
print('JS vs Python decision reasons',pairs)
assert all((u=='Giriş')==(v=='Kurallar ve risk uygun') for _,u,v in pairs)
for rev in (32,33,34,35,36,37,40):
    if rev<=l.REV:
        fn=Path(__file__).parent/('verify'+str(rev)+'.py')
        exec(compile(fn.read_text('utf8'),str(fn),'exec'))

