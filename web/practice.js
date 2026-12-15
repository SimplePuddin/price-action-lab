// An in-memory session. Decisions see only the closed prefix. Reference entire journal only for overlap checks.
let journal=[]
onChange.push(()=>{journal=[]})
const replayTab=tabs[4],baseReplay=replayTab.draw
replayTab.draw=a=>{
 baseReplay(a)
 put(card('Sonucu görmeden karar ver',`<p>Başa dön veya geçmiş bir saat seç. Oynatmayı duraklat. Yönü ve teknik puanını kaydet, ardından sonuca ilerle. Zamanı geri alsan da aynı aralıkta ikinci kayıt açılmaz.</p>
 <div class="line form"><label>Kararım<select id="side"><option>LONG</option><option>SHORT</option><option>BEKLE</option></select></label>${numeric('score','Puan • 0–100',70,0,1)}${paramUI(Math.max(1,Math.round(14400/sec[S.tf])))}${btn('decide','Kararımı kaydet','cta')}${btn('ahead','Sonuca ilerle')}</div>
 ${paramHelp()}
 <p class="hint">Bu oturumdaki kararlar bellekte kalır. Veriyi yenileyince, sembolü değiştirince veya sayfayı kapatınca silinir. Önceden indirdiğin dosyalar korunur.</p><div id="journal"></div>`))
 click('decide',()=>{
 pauseReplay()
 const i=S.cut-1,step=sec[S.tf],params=parameters(),score=number($('score').value)
 need(S.cut!=null&&S.cut<S.rows.length,'Önce geçmişte bir zaman seç.')
 need(score>=0&&score<=100&&Number.isInteger(score),'Puan 0–100 arasında tam sayı olmalı.')
 need(atr(activeRows(),i,step),'Kesintisiz 15 mum gerekli. İlerleyip tekrar dene.')
 need(!journal.some(x=>i<x.i+x.params[0]&&i+params[0]>x.i),'Bu aralık için bir karar zaten kayıtlı.')
 journal.push({i,params,score,side:$('side').value})
 paintJournal();toast('Kararın kaydedildi. Sonuca ilerleyebilirsin.')
 })
 click('ahead',()=>{
 const next=journal.map(x=>x.i+1+x.params[0]).filter(j=>j>activeRows().length).sort((x,y)=>x-y)[0]
 need(next,'Bekleyen karar yok.')
 need(next<=S.rows.length,'Arşiv bu sonuca kadar uzanmıyor.')
 goCut(next)
 })
 paintJournal()
}
function paintJournal(){
 if(!$('journal'))return
 const a=activeRows(),step=sec[S.tf],closed=[]
 const show=journal.filter(x=>x.i<a.length).sort((x,y)=>x.i-y.i)
 if(!show.length){txt('journal','Görünür karar yok.');return}
 const rows=show.map(({i,params,score,side})=>{
 const common=[stamp(a[i][0]+step),side,score]
 if(i+params[0]>=a.length)return [...common,'Bekliyor','—','—','—']
 const list=choices(a,i,step,...params),pick=list.find(([k])=>k===side)[1]
 if(finite(pick.r)&&side!=='BEKLE')closed.push([pick.open,pick.end,score,pick.r+pick.feeR,pick.feeR])
 return [...common,pick.why,fmt(pick.r,2),fmt(list[0][1].r,2),fmt(list[1][1].r,2)]
 })
 html('journal',table(['Karar UTC','Yön','Puan','Durum','Net R','LONG R','SHORT R'],rows)+(closed.length?btn('decisions','Kapanan LONG / SHORT kayıtlarını indir'):''))
 if(closed.length)click('decisions',()=>download(S.sym+'_alistirma.csv',['open_utc,exit_utc,score,gross_r,cost_r',...closed.map(x=>x.join(','))].join('\n')))
}
