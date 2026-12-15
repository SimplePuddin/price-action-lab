const sample8=JSON.parse($('sample8').textContent)
const v8Names=['—','Kırılım ve geri test','Trend yönünde süpürme','Trend zıttı dönüş']
const v8Changes=['Yok','Aday','Kabul','Ret','Geri alındı','Kanıt az','Koruma']
const lab8={mode:'archive',selected:0,info:inspectCSV(sample8.journal,true),watch:false,seq:0,last:null}
function choose8(text,mode){
 const report=inspectCSV(text,mode==='archive')
 need(report.events.every(v=>[v.risk,v.net/v.risk].every(Number.isFinite)&&v.risk>0),'V8 risk tutarı eksik.')
 const reset=mode!==lab8.mode||!lab8.info
 if(!reset&&mode==='watch'&&lab8.selected>0&&report.n>lab8.info.n)lab8.selected+=report.n-lab8.info.n
 lab8.mode=mode;lab8.info=report
 if(reset||lab8.selected>=report.n)lab8.selected=0
}
function journal8(){
 if(!$('log8'))return
 const info=lab8.info
 if(!info){html('log8','');return}
 const rows=info.events,archive=lab8.mode==='archive'
 const source=archive?'V8 tarihsel deneyi':lab8.mode==='watch'?(lab8.watch?'MT5 • USD demo':'Son okuma • izleme kapalı'):'Yüklenen PA8 dosyası'
 const list=rows.slice().reverse()
 const gates=['100 kapanış','20 işlem günü','Pozitif net','Kâr faktörü ≥ 1,2','Düşüş ≤ %5','Günlük alt sınır > 0','Kesintisiz kayıt']
 const group=([id,data])=>[v8Names[id],data.length,fmt(data.filter(v=>v.net>0).length),fmt(data.reduce((x,v)=>x+v.net,0),2),fmt(avg(data.map(v=>v.net/v.risk)),3)]
 html('log8',`<div class="cards">
 ${box('KAPANIŞ',fmt(info.n),source)}${box('NET • USD',fmt(info.total,2),fmt(info.wins)+' pozitif kapanış',info.total>=0?'up':'down')}
 ${box('İŞLEM GÜNÜ',fmt(info.days),'Türkiye saati')}${box('EN BÜYÜK DÜŞÜŞ',onePct(info.drop),'Kapanan işlemler')}</div>
 ${archive?'<div class="notice">Bu sonuçlar V8’in 2026 arşiv denemesinden. Demo hesabının performansına eklenmez.</div>':
 card('V8 günlük denetimi','<p>'+fmt(info.errors)+' açık kayıt veya tutarsızlık • '+(info.pending?'Kapanış bekleniyor.':'Kapanmamış işlem zinciri yok.')+'</p><div class="line">'+info.passed.map((v,i)=>'<span class="'+(v?'up':'gold')+'">'+(v?'✓ ':'○ ')+gates[i]+'</span>').join(' · ')+'</div><p>Bu eşikler yalnız V8 günlük denetimine aittir. Dosya imzası veya kârlılık garantisi sağlamaz.</p>')}
 ${rows.length?card('Karardan kapanışa','<div class="line form"><label>İşlem • İstanbul saati<select id="pick8">'+list.map((v,i)=>'<option value="'+i+'">'+dateTR(v.decision)+' · '+(v.side>0?'LONG':'SHORT')+' · '+fmt(v.net,2)+' USD</option>').join('')+'</select></label>'+btn('pre8','Karar anını aç','cta')+btn('shadow8','Gölge deneyi aç')+'</div><div id="trade8"></div>')+
 card('Yapıya göre sonuçlar',table(['V8 yapısı','Sayı','Pozitif','Net USD','Ortalama R'],[1,2,3].map(k=>[k,rows.filter(v=>v.kind===k)]).filter(pair=>pair[1].length).map(group))+
 '<p>1R, karar anındaki lot × lot başına risk tutarıdır. V8 günlüğü işlem başına güven puanı içermez. Manuel kapanışlar da toplamda görünür.</p>'+btn('csv8','Sonuç CSV’sini indir')):'<div class="notice">Günlük okundu. Henüz kapanmış işlem yok.</div>'}`)
 if(!rows.length)return
 function show(){
 const v=list[lab8.selected]
 html('trade8','<p>'+v8Names[v.kind]+' · '+stamp(v.decision)+' UTC · '+(v.manual?'Manuel çıkış':v.exit)+'</p>'+
 table(['Giriş','Çıkış','Stop','Hedef','Makas','Lot','Brüt USD','Ücret / swap','Net R'],[[v.entry,v.fill,v.sl,v.tp,v.spread,v.lot,v.gross,v.fees,v.net/v.risk].map(x=>fmt(x,3))])+
 '<div class="line apart space"><span>Öğrenme • '+(['Gözlem','Sınama','Azaltılmış risk'][v.phase]||'Belirsiz')+'</span><span>Değişiklik • '+(v8Changes[v.change]||'—')+'</span><span>İleri gözlem • '+fmt(v.observed)+'</span></div>'+
 '<p>Karar anını aç, yalnızca o an kapanmış mumları gösterir. Gölge deneydeki olası yollar ayrı simülasyondur.</p>')
 }
 $('pick8').value=String(lab8.selected)
 $('pick8').onchange=()=>{lab8.selected=+$('pick8').value;show()}
 show()
 click('pre8',()=>link8(list[lab8.selected],false,archive))
 click('shadow8',()=>link8(list[lab8.selected],true,archive))
 click('csv8',()=>download('V8_'+lab8.mode+'_sonuc.csv',['source,intent_utc,open_utc,close_utc,side,family,lot,entry,exit,risk_usd,net_usd,gross_usd,fees_usd,net_r,reason,manual,phase,change',...rows.map(v=>[lab8.mode,v.decision,Math.round(v.inMin*60),Math.round(v.outMin*60),v.side,v.kind,v.lot,v.entry,v.fill,v.risk,v.net,v.gross,v.fees,v.net/v.risk,v.reason,Number(v.manual),v.phase,v.change].join(','))].join('\n')))
}
async function link8(v,shadow,archive){
 let rows,mode,meta={}
 const id=lab8.seq,t=v.decision-v.decision%900
 if(archive){rows=sample8.bars;mode='v8'}
 else if(live&&!S.stopped){
 if(lab8.mode==='file'&&!confirm('Elle açılan PA8 dosyasının hesap kimliği doğrulanamaz. Açık demo hesabının XAUUSD fiyatları ile eşleştirilsin mi?'))return
 const range='&from='+(t-7*86400)+'&until='+(t+10800)
 const z=await api('data?symbol=XAUUSD&frame=M5'+range)
 rows=z.rows;mode='live';meta={range,total:z.totals[0]}
 }else{
 need(S.mode==='file'&&S.sym==='XAUUSD'&&S.tf==='M5','Önce Kayıt ekranından aynı hesaba ait UTC XAUUSD M5 CSV’sini aç.')
 rows=S.rows;mode='file';meta=S.meta
 }
 if(S.tab!==7||id!==lab8.seq)return
 const n=prefixAt(rows,t,300)
 need(n>0&&rows[n-1][0]+300===t,'Karar anına ait M5 kapanışı yok. Aynı demo hesabının doğrulanmış geçmişini yükle.')
 need(!shadow||n+24<=rows.length,'Gölge deney için iki saatlik devam verisi gerekiyor.')
 if(journal.length&&!confirm('Bu geçiş bellekteki alıştırmaları temizleyecek. Devam edilsin mi?'))return
 stop8()
 setData(mode,'XAUUSD','M5',rows,meta)
 if(shadow)S.v8mark={index:n-1,t,label:v.side===1?'LONG':'SHORT'}
 else S.cut=n
 switchTab(shadow?5:4)
 window.scrollTo(0,0)
}
function stop8(){
 lab8.seq++
 if(lab8.watch){lab8.watch=false;api('v8log?on=0',true).catch(()=>{})}
 clearInterval(lab8.timer)
 if($('watch8'))txt('watch8','MT5 günlüğünü izle')
}
async function refresh8(){
 if(!lab8.watch||lab8.busy)return
 const seq=lab8.seq;lab8.busy=true
 try{
 const data=await api('v8log?on=1',true)
 if(!lab8.watch||seq!==lab8.seq||!$('status8'))return
 txt('status8',data.message+' • '+new Date().toLocaleTimeString('tr-TR'))
 if(data.csv===lab8.last)return
 if(data.csv)choose8(data.csv,'watch')
 else lab8.info=null
 lab8.last=data.csv;journal8()
 }catch(e){
 if(seq===lab8.seq&&$('status8')){txt('status8','Okuma beklemede. '+e.message);lab8.last=null;lab8.info=null;journal8()}
 }finally{lab8.busy=false}
}
function model8(a){
 if(S.sym!=='XAUUSD'||S.tf!=='M5'||!a.length){
 html('scan8','<p>Fiyat deneyi için XAUUSD ve M5 seç. V8 yalnız altın için çalışır.</p>');return
 }
 const shift=S.mode==='live'?S.status.clock?.offset_s:0
 if(!finite(shift)){txt('scan8','MT5 saat ölçümü bekleniyor.');return}
 const res=scan8(a,shift)
 html('scan8','<p>'+fmt(a.length)+' M5 mum • '+fmt(res.valid)+' uygun kapanış • '+fmt(res.hits.length)+' teknik yapı • H4 saat farkı '+(shift/3600)+' sa.</p>'+
 '<p>H4, H1 ve M15 mumları kapanmış M5 verisinden üretilir. V8 fiyat kuralı ve Türkiye saati filtresi çalışır. Haber, işlem maliyeti, açık pozisyon ve emir kuralları burada uygulanmaz. Yapı sayısı işlem sayısından farklıdır.</p>'+
 (res.hits.length?btn('exportHits','Yapıları indir')+table(['Karar UTC','Yön','Yapı','Seviye','Ort. aralık'],res.hits.slice(-15).reverse().map(h=>[stamp(h.t),h.d>0?'Yukarı':'Aşağı',v8Names[h.k],fmt(h.edge,2),fmt(h.amp,2)])):''))
 if(res.hits.length)click('exportHits',()=>download('V8_'+S.mode+'_yapilar.csv',['source,utc,direction,family,level,mean_range,pivot',...res.hits.map(h=>[S.mode,h.t,h.d,h.k,h.edge,h.amp,h.pivot].join(','))].join('\n')))
}
nav('Altın PA V8','XAUUSD   /   SALT OKUMA','V8 araştırma masası','M3 5l5 14 5-14M16 8a3 3 0 1 0 6 0 3 3 0 1 0-6 0M16 16a3 3 0 1 0 6 0 3 3 0 1 0-6 0',a=>{
 if(S.cut!=null){
 put(card('Oynatma anına kadar fiyat deneyi','<p>Gelecekteki işlem sonuçları gizlendi. Tam veri görünümüne dönünce günlük yeniden açılır.</p>'+btn('all8','Tam veriye dön')+'<div id="scan8"></div>'))
 click('all8',()=>{S.cut=null;draw()});model8(a);return
 }
 put(card('V8 günlüğü • XAUUSD',`<p>Altın PA günlüğünü analiz et. MT5’teki robot ve hesap ayarları değişmez. Günlük ile alttaki mum taraması ayrı kaynaklar kullanabilir.</p>
 <div class="line">${btn('archive8','Arşiv örneği')}${btn('file8','PA8 CSV aç','cta')}${live?btn('watch8',lab8.watch?'İzlemeyi durdur':'MT5 günlüğünü izle'):''}</div>
 <input type="file" accept=".csv" id="input8" hidden><p id="status8" class="hint">${live?'İsteğe bağlı günlük izleme yalnız bu sekmede ve sanal cüzdan çalışmıyorken açılabilir.':'Demo CSV konumu • MT5 → Dosya → Veri klasörünü aç → MQL5 → Files → AltinPA8_…csv'}</p>`))
 put('<div id="log8" class="stack"></div>')
 put(card('Fiyat deneyi • '+S.sym+' / '+S.tf,'<div class="line space">'+btn('archiveBars8','V8 arşivini tara')+btn('current8','Seçili mumları tara')+'</div><div id="scan8"><p>V8 arşivi 35.269 adet M5 mum içerir. Kendi verin için Kayıt ekranında XAUUSD M5 aç.</p></div>'))
 click('archive8',()=>{stop8();choose8(sample8.journal,'archive');txt('status8','Arşiv deneyi açık.');journal8()})
 click('file8',()=>$('input8').click())
 $('input8').onchange=async e=>{
 const f=e.target.files[0];if(!f)return
 e.target.value='';stop8();const seq=lab8.seq
 lab8.info=null;journal8()
 try{
 need(f.size<=8388608,'8 MB sınırı aşıldı.')
 const data=await f.text()
 if(seq!==lab8.seq||!$('status8'))return
 choose8(data,'file');txt('status8','PA8 dosyası okundu. Kaynağın demo kimliği dosyadan doğrulanamaz.');journal8()
 }catch(err){if(seq===lab8.seq&&$('status8'))txt('status8',err.message)}
 }
 if(live)click('watch8',()=>{
 if(lab8.watch){stop8();journal8();txt('status8','İzleme durdu. Son okunan veri gösteriliyor.');return}
 need(!S.stopped,'MT5 bağlantısını başlat.')
 stop8();lab8.watch=true;lab8.info=null;lab8.last=null;journal8()
 txt('watch8','İzlemeyi durdur');refresh8();lab8.timer=setInterval(refresh8,4000)
 })
 click('archiveBars8',()=>{
 if(journal.length&&!confirm('Bu geçiş bellekteki alıştırmaları temizler. Devam edilsin mi?'))return
 stop8();setData('v8','XAUUSD','M5',sample8.bars);model8(S.rows);$('scan8').scrollIntoView()
 })
 click('current8',()=>model8(activeRows()))
 journal8()
},stop8)
