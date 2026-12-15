function ledger(text){
 const lines=text.trim().split(/\r?\n/)
 need(lines.shift()==='open_utc,exit_utc,score,gross_r,cost_r'&&lines.length>0&&lines.length<=100000,'Başlık veya işlem sayısı geçersiz. Örnek CSV’ye bak.')
 return lines.map(l=>{
 const f=l.split(',').map(number)
 need(f.length===5,'Beş sütun gerekli.')
 const [open,end,score,gross,cost]=f
 need([open,end].every(Number.isSafeInteger)&&open>=0&&end<=4102444800&&open<end&&score>=0&&score<=100&&cost>=0&&cost<100000&&Math.abs(gross)<100000,'Zaman, puan veya maliyet geçersiz.')
 return {open,end,score,gross,cost}
 }).sort((x,y)=>x.open-y.open)
}
function validateLedger(rows){
 need(rows.length>0,'Tamamlanmış işlem yok.')
 let prev=-1
 for(let r of rows){need(r.open>=prev,'Çakışan işlem var. Tek pozisyonlu bir seri yükle.');prev=r.end}
 return rows
}
function summarize(rows){
 let total=0,peak=0,dd=0,wins=0,error=0,w=0,b=0
 for(const {score,gross,cost} of rows){
 let net=gross-cost,won=net>0
 wins+=Number(won);error+=(score/100-Number(won))**2
 total+=net;peak=Math.max(peak,total);dd=Math.max(dd,peak-total)
 w+=Math.max(0,net);b+=Math.max(0,-net)
 }
 const n=rows.length,p=wins/n,z=1.959963984540054,d=1+z*z/n,m=(p+z*z/(2*n))/d,h=z*Math.sqrt((p*(1-p)+z*z/(4*n))/n)/d
 return {n,wins,total,dd,p,avg:total/n,confidence:avg(rows.map(r=>r.score)),brier:error/n,low:Math.max(0,m-h),high:Math.min(1,m+h),pf:b?w/b:null}
}
function bench(a,step,hold,sl,tp,fee){
 let out=[]
 for(let i=14;i+hold<a.length;i++){
 if(!contiguous(a,i-14,i,step))continue
 const d=Math.sign(a[i][4]-a[i-4][4])
 if(!d)continue
 let agree=0
 for(let k=i-7;k<=i;k++)if(Math.sign(a[k][4]-a[k-1][4])===d)agree++
 const score=50+agree*6
 const u=simulate(a,i,step,d,hold,sl,tp,fee)
 if(!finite(u.r))continue
 out.push({open:u.open,end:u.end,score,gross:u.r+u.feeR,cost:u.feeR})
 i+=hold-1
 }
 return out
}
const onePct=x=>fmt(x*100,1)+'%'
function scoreReport(rows,label,prob){
 validateLedger(rows)
 const metrics=summarize(rows),groups=[]
 for(const [l,h] of [[0,50],[50,60],[60,70],[70,80],[80,90],[90,101]]){
 const list=rows.filter(r=>r.score>=l&&r.score<h)
 if(!list.length)continue
 const m=summarize(list)
 groups.push([h>100?'90–100':l+' – <'+h,fmt(m.n),fmt(m.confidence,1),onePct(m.p),onePct(m.low)+' – '+onePct(m.high),fmt(m.avg,3),m.n<30?'Az örnek':'—'])
 }
 html('scores',`<div class="stack"><div class="cards">${box('KAPANAN',fmt(rows.length),label)}${box('POZİTİF NET',onePct(metrics.p),metrics.wins+' kârlı')}${box('TOPLAM NET',fmt(metrics.total,2)+' R','Maliyet sonrası',metrics.total>=0?'up':'down')}${box('EN BÜYÜK DÜŞÜŞ',fmt(metrics.dd,2)+' R','Kapanışlar arası')}</div>
 ${card('Puan dilimleri',table(['Puan','Örnek','Ort. puan','Pozitif net','%95 Wilson','Ort. net R','Not'],groups)+
 pair('İşlem başına net',fmt(metrics.avg,3)+' R')+pair('Kâr faktörü',fmt(metrics.pf,2))+(prob?pair('Brier skoru',fmt(metrics.brier,4)):'')+
 '<p>Net sıfır kazanç sayılmaz. Wilson aralığı bağımsız gözlem varsayar. Piyasa serisindeki bağımlılık nedeniyle iyimser kalabilir. Puanın kendisi başarı olasılığı değildir.</p>'+btn('ledgerOut','Kapanan işlemleri indir'))}</div>`)
 click('ledgerOut',()=>download('sonuclar.csv',['open_utc,exit_utc,score,gross_r,cost_r',...rows.map(d=>[d.open,d.end,d.score,d.gross,d.cost].join(','))].join('\n')))
}
nav('Güven analizi','MALİYET VE PERFORMANS','Güven denetimi','M3 3v18h18M7 17v-5m5 5V6m5 11v-8',a=>{
 const step=sec[S.tf],n=Math.max(1,Math.round(14400/step))
 put(card('Bir sonuç kümesi seç',`<p>Örnek kural son dört mumun net yönünü izler. Son sekiz değişimden uyumlu her biri 50 taban puana 6 ekler. Bu yalnızca hesaplama örneğidir. V8 günlükleri için Altın PA V8 sekmesini kullan.</p>
 <div class="line form">${paramUI(n)}${btn('runBench','Örneği hesapla','cta')}</div>${paramHelp()}
 <details><summary>Kendi kapanmış işlemlerimi yükle</summary><p>Bağımsız CSV, üstteki sembol ve filtrelerden ayrı değerlendirilir. UTC saniyesi ile tek pozisyonlu işlemler gerekir. Oynatma sırasında harici sonuçlar kapalıdır.</p>
 <code>open_utc,exit_utc,score,gross_r,cost_r</code>
 <div class="line space"><input type="file" id="ledger" aria-label="İşlem CSV" accept=".csv"><label style="display:block"><input type="checkbox" id="prob"> Puan, önceden belirlenmiş kazanma olasılığıdır.</label>${btn('check','Dosyayı denetle')}</div><p>Brier, yalnız olasılık işaretlendiğinde gösterilir. Daha küçük hata daha iyidir.</p></details>`))
 put('<div id="scores"></div>')
 let checkID=0
 const clear=()=>{checkID++;html('scores','')}
 $('page').querySelectorAll('input').forEach(el=>el.oninput=clear)
 function run(){clear();scoreReport(bench(a,step,...parameters()),'Örnek kural • '+S.sym,false)}
 click('runBench',run)
 click('check',async()=>{
 clear();need(S.cut==null,'Önce tam veriye dön.')
 const f=$('ledger').files[0]
 need(f&&f.size<12000000,'12 MB altında bir CSV seç.')
 const cid=checkID,owner=$('scores');let rows=ledger(await f.text());if(checkID!==cid||owner!==$('scores'))return;need(rows.every(r=>r.end<=Date.now()/1000),'Gelecekteki kapanış kabul edilmez.')
 if($('scores')&&S.cut==null)scoreReport(rows,'Harici işlem CSV',$('prob').checked)
 })
 if(a.length>n+14)safe(run)()
 else html('scores','<p>Bu ufuk için en az '+(n+15)+' kesintisiz mum gerekli. Ufku azaltabilir veya geçmiş veri açabilirsin.</p>')
})
