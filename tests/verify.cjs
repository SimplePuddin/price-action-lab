// Requires Node.js 20+. Exact chronologies, independent calculations and future corruption tests.
'use strict'
const fs=require('node:fs'),assert=require('node:assert/strict'),hash=require('node:crypto')
const C=new Function(['v8core','chrono'].map(k=>fs.readFileSync('web/'+k+'.js','utf8')).join('\n')+'\nreturn Chrono')()
const cfg={...C.defaults,adapt:true}
const round=x=>Math.round(x*1e6)/1e6
let n=0
function pass(name){console.log('PASS',++n,name)}
function snap(x){return JSON.stringify(x)}
function parse(file){
const raw=fs.readFileSync('V8/Veri/XAUUSD_'+file+'.csv.gz')
const index=JSON.parse(fs.readFileSync('V8/Veri/kaynaklar.json'))
assert.equal(hash.createHash('sha256').update(raw).digest('hex'),index['XAUUSD_'+file].file_sha256)
const rows=require('zlib').gunzipSync(raw).toString().trim().split('\n').slice(1).map(x=>{let [t,...r]=x.split(',');return [Date.parse(t+'Z')/1000,...r.map(Number)]})
C.validate(rows,300)
return rows
}
function stat(b){return {...C.summary(b.rows),candidates:b.trail.length,cuts:b.rows.filter(x=>x.learn<1).length,open:!!b.pos}}
function cutoff(a,ix,train){
 const protectedData=new Proxy(a,{get(t,k){if(typeof k==='string'&&/^\d+$/.test(k)&&+k>=ix)throw Error('Future read');return t[k]}})
 const left=C.drive(protectedData,300,cfg,train,0,ix)
 const bad=a.slice()
 for(let j=ix;j<a.length;j+=11)bad[j]=[a[j][0],400,700,330,555]
 assert.deepEqual(C.drive(bad,300,cfg,train,0,ix),left)
 assert.deepEqual(C.drive(a.slice(0,ix),300,cfg,train),left)
}
const records={}
for(const name of ['UTC','TRAIN']){
 const train=name==='TRAIN',a=parse(name)
 pass(name+' provenance and valid candles')
 const b=C.drive(a,300,cfg,train),fixed=C.drive(a,300,C.defaults,train)
 assert.equal(b.rows.length,train?224:23)
 assert.equal(b.cash,train?10074.57:9953.94)
 assert.equal(b.trail.length,train?311:30)
 pass(name+' signal and net balance regression')
 for(const p of b.rows){
 assert.equal(round((p.exit-p.entry)*p.d*p.oz-p.commission),p.net)
 assert.ok(p.end>p.ms&&p.ms===p.t*1000)
 assert.equal(p.slippage,round(.1*p.oz))
 assert.equal(p.spread_cost,round(.2*p.oz))
 }
 assert.equal(round(cfg.cash+b.rows.reduce((s,x)=>s+x.net,0)),b.cash)
 pass(name+' price, cash, slippage, spread and commission reconciliation')
 const index=a.findIndex(x=>x[0]===b.rows[0].t)
 for(const i of [index,index+1,Math.floor(a.length*.67)])cutoff(a,i,train)
 pass(name+' blocked future access, suffix mutation, prefix identity at 3 cuts')
 const before=C.drive(a,300,cfg,train,0,index)
 assert.ok(before.pending&&!before.pos&&!before.rows.length)
 const row=a[index].slice()
 const first=JSON.parse(snap(before.pending))
 before.opening(row[0],row[1])
 assert.equal(before.pos.t,first.t)
 assert.equal(before.rows.length,0)
 pass(name+' decision, next-open fill and settlement separated')
 const mem={}
 for(const x of b.rows){
 const m=C.learn(mem,x)
 assert.equal(x.learn,m.factor)
 assert.equal(x.samples,m.n)
 if(x.eligible){
 const k=x.k+'|'+x.regime;mem[k]=[...(mem[k]||[]),x.r].slice(-30)
 }
 }
 assert.deepEqual(mem,b.memory)
 pass(name+' memory uses prior eligible closes only')
 const test=C.race(a,300,cfg,train,true)
 const guarded=new Proxy(a,{get(t,k){if(typeof k==='string'&&/^\d+$/.test(k)&&+k>=test.until)throw Error('Test accessed before freeze');return t[k]}})
 assert.deepEqual(C.race(guarded,300,cfg,train,true),test)
 const locked=snap(test),exam=C.exam(a,300,cfg,train,test)
 assert.equal(snap(test),locked)
 assert.equal(test.pick,train?2:0)
 assert.equal(exam[0].net,train?7.23:-35.74)
 assert.ok(exam.every(z=>z.rows.every(x=>x.t>=a[test.until][0])))
 pass(name+' withheld block unread until freeze, locked decision unchanged')
 const shocks=C.drive(a,300,{...cfg,fee:14,slip:.1,spread:.4},train)
 records[name]={count:a.length,adaptive:stat(b),baseline:stat(fixed),stress:stat(shocks),rule:C.names[test.pick],low:test.low,validFrom:a[test.mid][0],examFrom:a[test.until][0],rank:test.ranked.map(({memory,...x})=>x),exam:exam.map(({rows,...x})=>x)}
 if(!train){
 const orig=JSON.parse(fs.readFileSync('tests/v8_utc0.json')).hits
 assert.deepEqual(b.trail.map(h=>[h.t,h.d,h.k]),orig.map(h=>[h.t,h.d,h.k]))
 pass('V8 native signal fixture')
 const minutes=a.slice(0,3500).flatMap(([t,o,h,l,c])=>[0,1,2,3,4].map(i=>[t+60*i,o,h,l,c]))
 const m=C.drive(minutes,60,cfg)
 assert.deepEqual(m.trail.map(h=>h.t),b.trail.filter(h=>h.t<=minutes.at(-1)[0]+60).map(h=>h.t))
 pass('synthetic M1 grouping equals M5 decisions')
 const y=b.rows[0],limit=a.findIndex(r=>r[0]===y.t)+1
 assert.deepEqual(C.scenarios(a.slice(0,limit),300,y,cfg).slice(2),[null,null,null])
 pass('unobservable alternative exits stay missing')
 }
}
const p={d:1,oz:1,t:0,risk:2,unit:2,entry:100,sl:98,tp:104,until:7200,mfe:0,mae:0}
assert.equal(C.monitor(p,[300,100,108,95,100],cfg,300).reason,'Stop')
assert.equal(C.monitor(p,[300,95,108,95,100],cfg,300).net,-5.12)
pass('ambiguous stop first and gap-through loss')
assert.throws(()=>C.validate([[1,2,3,1,2]],300))
assert.throws(()=>C.config({cash:NaN}))
assert.throws(()=>C.config({fee:-1}))
pass('invalid inputs blocked')
assert.equal(n,19)
console.log('ENGINE_PASS',n)
console.log(JSON.stringify(records,null,2))

