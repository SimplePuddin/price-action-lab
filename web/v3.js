const regions=[['Tokyo','Asia/Tokyo',540,930],['Londra','Europe/London',480,990],['New York','America/New_York',570,960]]
const clocks=regions.map(([_,zone])=>new Intl.DateTimeFormat('en-GB',{timeZone:zone,weekday:'short',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}))
function local(t,i){
 let v=clocks[i].format(t*1000),m=v.slice(-5).split(':')
 return [v.slice(0,3),60*Number(m[0])+Number(m[1])]
}
function session(t,i){
 let [day,m]=local(t,i)
 return day!=='Sat'&&day!=='Sun'&&m>=regions[i][2]&&m<regions[i][3]&&!(i===0&&m>=690&&m<750)
}
function band(a){
 const h=Math.max(...a.map(r=>r[2])),l=Math.min(...a.map(r=>r[3]))
 return [100*(a.at(-1)[4]/a[0][1]-1),100*(h-l)/a[0][1],a.every(r=>r[5]!=null)?a.reduce((s,r)=>s+r[5],0):null]
}
function windowAt(a,i,n,step){
 if(i<n||i+n>a.length)return null
 let rows=a.slice(i-n,i+n)
 if(rows.some((r,k)=>r[0]!==a[i][0]+(k-n)*step))return null
 return [...band(rows.slice(0,n)),...band(rows.slice(n))]
}
function sessions(a,step){
 let groups=new Map(),opens=[[],[],[]],n=3600/step
 const add=(name,row)=>{if(!groups.has(name))groups.set(name,[]);groups.get(name).push(row)}
 for(let [j,r] of a.entries()){
 const t=r[0],slots=regions.map((x,i)=>session(t,i))
 let row=band([r]);row.push(r[7]??null)
 slots.forEach((yes,i)=>{
 if(!yes)return
 add(regions[i][0],row)
 if(local(t,i)[1]===regions[i][2]&&Number.isInteger(n)){
 let w=windowAt(a,j,n,step);if(w)opens[i].push(w)
 }
 })
 if(slots[1]&&slots[2])add('Londra × New York',row)
 if(!slots.some(Boolean))add('Pencere dışı',row)
 let [day,m]=local(t,1)
 if(day==='Mon'&&m>=480&&m<600)add('Pazartesi • Londra 08–10',row)
 let [us,ny]=local(t,2)
 if(us==='Fri'&&ny>=900&&ny<960)add('Cuma • New York 15–16',row)
 let d=new Date(t*1000),end=new Date(Date.UTC(d.getUTCFullYear(),d.getUTCMonth()+1,0)).getUTCDate()
 if(d.getUTCDate()>end-3){
 add('Ay sonu • son 3 takvim günü',row)
 if(d.getUTCMonth()%3===2)add('Çeyrek sonu • son 3 gün',row)
 }
 }
 return {groups,opens}
}
const meanCol=(a,i)=>avg(a.map(row=>row[i]).filter(finite))
const pct=x=>finite(x)?fmt(x,3)+'%':'—'
const winRow=(name,rows)=>[name,rows.length,pct(meanCol(rows,0)),pct(meanCol(rows,3)),pct(meanCol(rows,1)),pct(meanCol(rows,4)),fmt(meanCol(rows,2)),fmt(meanCol(rows,5))]
const winHeads=['Pencere','Örnek','Önce Δ','Sonra Δ','Önce aralık','Sonra aralık','Önce tick','Sonra tick']
function readEvents(s){
 const lines=s.trim().split(/\r?\n/)
 need(lines.shift()==='utc,event'&&lines.length<=5000,'Başlık utc,event olmalı. En fazla 5.000 olay yükle.')
 return lines.map(line=>{
 const [d,name,...extra]=line.split(',')
 need(/^\d{4}-\d\d-\d\dT\d\d:\d\d:00Z$/.test(d)&&finite(Date.parse(d))&&name&&name.length<80&&!extra.length,'UTC zamanını ve olay adını kontrol et.')
 return [Date.parse(d)/1000,name]
 })
}
let events=[]
nav('Seanslar','YEREL SAATLER','Seans karşılaştırması','M12 3a9 9 0 1 0 .01 0M12 7v5l4 2',a=>{
 let step=sec[S.tf]
 if(step>3600)return put('<div class="notice">Seanslar için H1 veya daha kısa bir mum süresi seç. Açılış için M15 ya da M5 önerilir.</div>')
 const {groups,opens}=sessions(a,step)
 put(card('Açılıştan önce ve sonra','<p>Yerel açılışın iki yanındaki eksiksiz 60 dakikalar. Δ açılıştan kapanışa değişim, aralık en yüksek ile en düşük fiyat farkının ilk fiyata oranıdır.</p>'+
 table(winHeads,regions.map(([name],i)=>winRow(name,opens[i])))+'<p class="hint">Tokyo 09.00–11.30 ve 12.30–15.30 • Londra 08.00–16.30 • New York 09.30–16.00. Yaz saati yerel takvime göre değişir. Resmî tatiller ve erken kapanışlar ayıklanmaz. Açılışla aynı dakikada başlayan mum yoksa örnek sayılmaz.</p>'))
 put(card('Mum başına ortalamalar','<p>Seanslar mumun başlangıç anına göre gruplanır. Örtüşen grupların sayıları toplanmaz.</p>'+table(['Pencere','Mum','Değişim','Aralık','Tick hacmi','Makas'],[...groups].map(([name,rows])=>[name,fmt(rows.length),pct(meanCol(rows,0)),pct(meanCol(rows,1)),fmt(meanCol(rows,2)),price(meanCol(rows,3))]))))
 const index=new Map(a.map((r,i)=>[r[0],i]))
 const list=events.filter(([t])=>t<a.at(-1)[0]+step).map(([t,name])=>[stamp(t)+' · '+name,windowAt(a,index.get(t)??-1,3600/step,step)])
 put(card('Ekonomik olaylar','<p>UTC olay CSV’si yükle. Olay anı mum açılışıyla eşleşmiyorsa veya pencere eksikse sayı sıfır kalır. Örnek dosyadaki saatler kurgusaldır.</p><input type="file" id="news" accept=".csv" aria-label="Olay dosyası">'+(list.length?table(winHeads,list.map(([name,r])=>winRow(name,r?[r]:[]))):'<p>Görünür olay yok.</p>')))
 $('news').onchange=safe(async()=>{const f=$('news').files[0];if(!f)return;need(f.size<1000000,'Dosya çok büyük.');events=readEvents(await f.text());draw()})
 put('<div class="notice">Gruplar geçmiş birlikteliği gösterir. Neden veya işlem avantajı kanıtlamaz. Tick hacmi fiyat güncelleme sayısıdır.</div>')
})
