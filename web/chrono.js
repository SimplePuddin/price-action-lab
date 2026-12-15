// Chronological research engine. No MT5, account or network dependency.
// Signal generation consumes one COMPLETED bar at a time. Entries only at subsequent opens.
const Chrono=(()=>{
const sum=a=>a.reduce((x,y)=>x+y,0),mean=a=>a.length?sum(a)/a.length:null
const round=x=>Math.round(x*1e6)/1e6
const names=['V8 temel','Trend yönü','Sakin piyasa','Yalnız dönüş','Günlük uyum','Hedef 1,5R','Hedef 2,5R','M1 teyidi']
const defaults={cash:10000,spread:.2,slip:.05,fee:7,adapt:false,id:0}
function config(input){
 let c={...defaults,...input}
 for(const [k,lo,hi] of [['cash',100,1e7],['spread',.01,5],['slip',0,5],['fee',0,500],['id',0,7]])
 if(!Number.isFinite(c[k])||c[k]<lo||c[k]>hi)throw Error('Geçersiz maliyet, bakiye veya kural.')
 if(!Number.isInteger(c.id))throw Error('Geçersiz kural.')
 return c
}
function validate(rows,step){
 if(![60,300].includes(step)||!rows.length)throw Error('XAUUSD M1 veya M5 verisi gerekli.')
 let prev=-1
 for(const r of rows){
 if(!Number.isSafeInteger(r[0])||r[0]%step||r[0]<=prev||!(r[3]>0&&r[3]<=Math.min(r[1],r[4])&&Math.max(r[1],r[4])<=r[2]&&Number.isFinite(r[2])))throw Error('Sırasız, eksik veya bozuk mum verisi.')
 prev=r[0]
 }
}
function summary(rows,cash=10000){
 let bal=cash,peak=cash,drop=0,w=0,l=0,cost=0,wins=0,bad=0
 for(const x of rows){
 bal+=x.net;peak=Math.max(peak,bal);drop=Math.max(drop,(peak-bal)/peak)
 cost+=x.commission+x.slippage+x.spread_cost
 if(x.net>0){wins++;w+=x.net}else l-=x.net
 if(!x.eligible)bad++
 }
 return {n:rows.length,net:round(bal-cash),pf:l?w/l:null,drop,cost:round(cost),wins,bad,r:mean(rows.map(x=>x.r))}
}
function diagnosis(x){
 if(x.gap)return 'Veri kesintisi'
 if(!x.eligible)return 'Elle kapanış'
 if(x.net<=0&&x.net+x.commission+x.slippage+x.spread_cost>0)return 'Maliyetle eksiye döndü'
 if(x.net>=0)return 'Zarar yok'
 if(x.r< -1.001)return 'Planlanan kayıp aşıldı'
 if(x.reason==='Süre sonu')return 'Süre dolduğunda ekside'
 if(x.mfe!=null&&x.mfe>=1)return 'Önce +1R görüldü'
 return 'Stop ile zarar'
}
function group(rows,key){
 const map=new Map()
 for(const x of rows){let k=key(x);if(!map.has(k))map.set(k,[]);map.get(k).push(x)}
 return [...map].map(([label,x])=>({label,...summary(x)}))
}
// Completed intraday frames, previous observed calendar day and optional real M1.
class Frames{
 constructor(step){
 this.step=step;this.last=-1;this.day=null;this.daily=[];this.minute=null
 this.frames=[300,900,3600,14400].map((size,i)=>({size,buf:[],bars:[],limit:[1,48,6,6][i]}))
 }
 push(r){
 const t=r[0],end=t+this.step,day=Math.floor(t/86400)
 if(this.step===60)this.minute=r
 if(!this.day||this.day[0]!==day){
 if(this.day&&this.day[3]>=720)this.daily=[this.day]
 else this.daily=[]
 this.day=[day,r[1],r[4],0]
 }
 this.day[2]=r[4];this.day[3]+=this.step/60
 for(const f of this.frames){
 const {size,buf,bars}=f
 if(t%size===0||this.last!==t)buf.length=0
 buf.push(r)
 if(end%size===0&&buf.length===size/this.step){
 if(size===900&&bars.length&&bars.at(-1)[0]+size!==buf[0][0])bars.length=0
 let h=-Infinity,l=Infinity
 for(const b of buf){h=Math.max(h,b[2]);l=Math.min(l,b[3])}
 bars.push([buf[0][0],buf[0][1],h,l,r[4]])
 if(bars.length>f.limit)bars.shift()
 }
 }
 this.last=end
 }
 observe(sourceClock=false){
 const t=this.last,tr=t+(sourceClock?0:10800),day=(Math.floor(tr/86400)+4)%7,hr=tr%86400
 if(t%900||day===0||day===6||hr<36000||hr>=68400)return
 if(this.frames.some(f=>f.bars.length<Math.min(10,f.limit)||t-f.bars.at(-1)[0]>=2*f.size))return
 const [m5,m15,h1,h4]=this.frames.map(f=>f.bars)
 const hit=setup8(h4,h1,m15.slice(-10),m5[0])
 if(!hit)return null
 const vol=m15.map(b=>b[2]-b[3]),recent=mean(vol.slice(-4)),normal=mean(vol.slice(0,-4))
 const a=m15.slice(-10),eff=Math.abs(a.at(-1)[4]-a[0][1])/Math.max(.00001,sum(vol.slice(-10)))
 const regime=recent>1.5*normal?'Yüksek oynaklık':eff>=.32?'Trend':'Yatay'
 const d1=this.daily[0]
 return {...hit,t,ref:m5[0][4],regime,eff,ratio:normal?recent/normal:null,
 daily:d1?Math.sign(d1[2]-d1[1]):null,minute:this.minute?Math.sign(this.minute[4]-this.minute[1]):null}
 }
}
function allows(id,h){
 return id===1?h.k!==3:id===2?h.regime!=='Yüksek oynaklık':id===3?h.k===3:id===4?h.daily===h.d:id===7?h.minute===h.d:true
}
function learn(memory,h){
 let a=memory[h.k+'|'+h.regime]||[],n=a.length
 return {n,avg:mean(a),factor:n>=12&&mean(a)<0?.5:1}
}
function plan(h,bid,c){
 let {amp,d,edge,pivot,ref}=h,sp=c.spread
 if(sp>Math.min(.50,.1*amp)+1e-9||Math.abs(bid-ref)>.15*amp||(bid-edge)*d<=0)return null
 const at=bid+(d>0?sp:0),s=pivot-d*.1*amp+(d<0?sp:0)
 const sl=(d>0?Math.floor(s/.01):Math.ceil(s/.01))/100,dist=(at-sl)*d
 if(sl<=0||dist<.5*amp||dist>2.5*amp||dist<5*sp)return null
 const aim=(at+d*(c.id===5?1.5:c.id===6?2.5:2)*dist)/.01
 const tp=(d>0?Math.ceil(aim):Math.floor(aim))/100,entry=at+d*c.slip
 if(tp<=0||entry<=0||(tp-entry)*d<=0)return null
 return {entry,sl,tp,unit:dist+2*c.slip+c.fee/100}
}
function settle(p,t,mark,reason,c){
 let exit=mark-p.d*c.slip
 const gross=(exit-p.entry)*p.d*p.oz,commission=p.oz*c.fee/100,net=round(gross-commission)
 return {...p,exit:round(exit),end:t*1000,reason,eligible:!p.gap,commission:round(commission),slippage:round(2*c.slip*p.oz),
 spread_cost:round(c.spread*p.oz),net,r:round(net/p.risk)}
}
// A bar straddling both thresholds is resolved against the position.
function monitor(p,r,c,step){
 const [t,o,h,l]=r,d=p.d,add=d<0?c.spread:0,open=o+add
 if((open-p.sl)*d<=0)return settle(p,t,open,'Stop',c)
 if((open-p.tp)*d>=0)return settle(p,t,p.tp,'Hedef',c)
 if(t>=p.until)return settle(p,t,open,'Süre sonu',c)
 const worst=(d>0?l:h)+add,best=(d>0?h:l)+add
 if((worst-p.sl)*d<=0)return settle(p,t+step,p.sl,'Stop',c)
 if((best-p.tp)*d>=0)return settle(p,t+step,p.tp,'Hedef',c)
 p.mfe=Math.max(p.mfe,(best-p.entry)*d/p.unit)
 p.mae=Math.max(p.mae,(p.entry-worst)*d/p.unit)
}
class Book{
 constructor(c,sourceClock=false,memory={},freeze=false){
 this.c=config(c);this.sourceClock=sourceClock;this.memory=JSON.parse(JSON.stringify(memory));this.freeze=freeze
 this.cash=this.c.cash;this.rows=[];this.trail=[];this.pos=null;this.pending=null;this.cool=0;this.last=0;this.checks=0
 }
 // Called with timestamp and OPEN only. No high, low, close or future row is passed.
 opening(t,o){
 let h=this.pending;this.pending=null
 if(!h)return
 const note=h.note
 if(t!==h.t){note.reason='Boşluk';return}
 if(this.pos||t<this.cool){note.reason=this.pos?'Açık işlem':'Kayıp molası';return}
 let day=Math.floor((t+(this.sourceClock?0:10800))/86400)
 if(day!==this.day){this.day=day;this.base=this.cash}
 const {c}=this
 if(!allows(c.id,h)){note.reason='Filtre';return}
 let q=plan(h,o,c)
 if(!q){note.reason='Makas, fiyat veya stop';return}
 const m=learn(this.memory,h),factor=c.adapt?m.factor:1
 const budget=Math.min(this.cash*.0025*factor,this.cash-this.base*.995)
 const oz=Math.floor(Math.min(budget/q.unit,10*this.cash/q.entry)+1e-10)
 if(oz<1){note.reason='Risk bütçesi';return}
 note.reason='Giriş';note.oz=oz;note.factor=factor
 this.pos={...q,t,ms:t*1000,until:t+7200,d:h.d,k:h.k,regime:h.regime,daily:h.daily,minute:h.minute,edge:h.edge,amp:h.amp,
 oz,risk:q.unit*oz,learn:factor,samples:m.n,mfe:0,mae:0,gap:false,bid:o}
 }
 price(r,step){
 if(this.pos){
 if(this.last&&this.last!==r[0]&&this.pos.t<r[0])this.pos.gap=true
 const x=monitor(this.pos,r,this.c,step)
 if(x){
 this.cash=round(this.cash+x.net);x.balance=this.cash;x.id=this.rows.length+1
 if(x.net<0)this.cool=x.end/1000+1800
 this.rows.push(x);this.pos=null
 if(x.eligible&&!this.freeze){
 const key=x.k+'|'+x.regime
 this.memory[key]=[...(this.memory[key]||[]),x.r].slice(-30)
 }
 }
 }
 this.last=r[0]+step
 }
 signal(h){
 if(h===undefined)return
 this.checks++
 if(!h)return
 const note={t:h.t,d:h.d,k:h.k,regime:h.regime,reason:'Sonraki açılış bekleniyor'}
 this.trail.push(note);this.pending={...h,note}
 }
}
class Replay{
 constructor(step,c,sourceClock=false,start=0,memory={},freeze=false){
 this.step=step;this.frames=new Frames(step);this.book=new Book(c,sourceClock,memory,freeze);this.start=start;this.i=0
 }
 push(r){
 const b=this.book,f=this.frames
 if(r[0]<f.last)throw Error('Saat geriye gitti.')
 b.opening(r[0],r[1])
 b.price(r,this.step)
 f.push(r)
 if(f.last>=this.start)b.signal(f.observe(b.sourceClock))
 this.i++
 }
}
function drive(rows,step,c,sourceClock=false,from=0,to=rows.length,memory={},freeze=false){
 const sim=new Replay(step,c,sourceClock,rows[from][0],memory,freeze)
 for(let j=Math.max(0,from-7*86400/step);j<to;j++)sim.push(rows[j])
 return sim.book
}
function scenarios(a,step,x,c){
 // Only invoked on a closed decision and the already revealed prefix.
 const idx=a.findIndex(b=>b[0]===x.t)
 const run=(d,delay,wide)=>{
 const first=idx+delay/step
 if(idx<0||!a[first]||a[first][0]!==x.t+delay)return null
 const ref=a[first][1]+(d>0?c.spread:0),dist=(x.unit-2*c.slip-c.fee/100)*wide
 const p={entry:ref+d*c.slip,sl:ref-d*dist,tp:ref+d*dist*2,oz:x.oz,d,risk:x.risk,until:x.t+7200,unit:x.unit,mae:0,mfe:0}
 for(let i=first;i<a.length;i++){
 if(a[i][0]!==x.t+(i-idx)*step)return null
 const z=monitor(p,a[i],c,step)
 if(z)return z.net
 }
 return null
 }
 return [x.net,0,run(-x.d,0,1),run(x.d,900,1),run(x.d,0,1.5)]
}
// Compare mechanically generated hypotheses by re-running their own path.
function race(a,step,c,sourceClock,split=false){
 const n=a.length,mid=split?Math.floor(n*.60):n,until=split?Math.floor(n*.80):n
 const ids=step===60?[0,1,2,3,4,5,6,7]:[0,1,2,3,4,5,6]
 const ranked=ids.map(id=>{
 const cfg={...c,id},train=drive(a,step,cfg,sourceClock,0,mid)
 const fit=summary(train.rows,cfg.cash)
 const test=split?drive(a,step,cfg,sourceClock,mid,until,train.memory,true):train
 const check=summary(test.rows,cfg.cash)
 return {id,fit,check,memory:train.memory,open:[!!train.pos,!!test.pos],score:fit.n>=12&&check.n>=5?check.net:null}
 })
 ranked.sort((x,y)=>(y.score??-Infinity)-(x.score??-Infinity)||x.id-y.id)
 return {mid,until,ranked,pick:ranked.find(z=>z.score!==null)?.id??0,low:ranked.every(z=>z.score===null)}
}
function exam(a,step,c,sourceClock,design){
 const {pick,until,ranked}=design
 const memory=ranked.find(x=>x.id===pick).memory
 return [1,2].map(mult=>{
 const cfg={...c,id:pick,spread:c.spread*mult,fee:c.fee*mult,slip:c.slip*mult}
 const b=drive(a,step,cfg,sourceClock,until,a.length,memory,true)
 return {mult,...summary(b.rows,c.cash),rows:b.rows,open:!!b.pos}
 })
}
return {config,defaults,names,summary,group,diagnosis,validate,Frames,Book,Replay,drive,scenarios,race,exam,learn,monitor}
})()

