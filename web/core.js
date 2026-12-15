const sec={M1:60,M5:300,M15:900,H1:3600,H4:14400,D1:86400},symbols=['XAUUSD','EURUSD']
function need(ok,reason){if(!ok)throw Error(reason)}
const finite=Number.isFinite
function number(x){need(String(x).trim()!==''&&finite(+x),'Sayısal değer gerekli.');return +x}
function validRow(r){
  const [t,o,h,l,c]=r
  return Number.isSafeInteger(t)&&t>=0&&t<4102444800&&[o,h,l,c].every(finite)&&0<l&&l<=Math.min(o,c)&&Math.max(o,c)<=h&&r.slice(5).every(v=>v==null||finite(v)&&v>=0)
}
function readCSV(text){
  const lines=text.trim().replace(/^\uFEFF/,'').split(/\r?\n/)
  need(lines.shift()==='symbol,frame,t,o,h,l,c,ticks,real,spread','Lab mum CSV başlığı geçersiz. Örnek için Mumları indir seçeneğini kullan.')
  need(lines.length>0&&lines.length<=500000,'1–500.000 satır gerekli.')
  let sym,tf,rows=[],dup=0,reverse=0,last=-1,seen=new Map()
  for(let line of lines){
    let [s,f,...fields]=line.split(',')
    need(fields.length===8&&symbols.includes(s)&&Object.hasOwn(sec,f),'Sembol, zaman veya sütun sayısı hatalı.')
    if(!sym){sym=s;tf=f}
    need(sym===s&&tf===f,'Tek bir araç ve mum süresi kullan.')
    let row=fields.map((v,i)=>i>=5&&v===''?null:number(v))
    need(validRow(row)&&row[0]+sec[tf]<=Date.now()/1000,'Geçersiz ya da henüz kapanmamış mum • '+(rows.length+2)+'. satırı kontrol et.')
    const t=row[0]
    if(seen.has(t)){need(JSON.stringify(row)===JSON.stringify(seen.get(t)),'Aynı saatte çelişen mumlar var.');dup++;continue}
    if(t<last)reverse++
    seen.set(t,row);last=t;rows.push(row)
  }
  rows.sort((a,b)=>a[0]-b[0])
  return {sym,tf,rows,dup,reverse}
}
function candleCSV(sym,tf,rows){
  return ['symbol,frame,t,o,h,l,c,ticks,real,spread',...rows.map(r=>[sym,tf,...Array.from({length:8},(_,i)=>r[i]??'')].join(','))].join('\r\n')
}
function avg(a){return a.length?a.reduce((s,v)=>s+v,0)/a.length:null}
function gaps(a,period){
 let result=[]
 for(let i=1;i<a.length;i++){
  let delta=a[i][0]-a[i-1][0]
  if(delta!==period)result.push([a[i-1][0],a[i][0],delta])
 }
 return result
}
