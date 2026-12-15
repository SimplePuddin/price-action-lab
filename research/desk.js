// No strategy or wallet mutation from downloaded reports.
if (window.LAB_DESK) (()=>{
let R,task={},selected='V8_TAM',view=0,polling,readOnly=false,serial=0
const extra=[], extraDraw={}
const esc=escapeHTML
const cash=v=>fmt(v,2)+' $'
const labels={V8_TAM:'V8 Tam',V8_K12:'V8 K12',ELMA_TREND:'Elma Trend',LIMON_KIRILIM:'Limon · araştırma',SECICI:'Seçici',MAIN:'Ana sanal',KIRAZ_RANGE:'Kiraz'}
const label=n=>labels[n]||n
const info=(msg)=>'<div class="nNote">'+esc(msg)+'</div>'
const grid=(obj)=>Object.entries(obj).map(([k,v])=>pair(esc(k),esc(v))).join('')
const rules=(r)=>table(['Kural','Durum','Kapsam','Gerekçe'],r.map(x=>[label(x.id),x.status,x.summary,x.reason]))
const file=async id=>{const f=$(id)?.files[0];if(!f)return '';need(f.size<=44000000,'Dosya çok büyük');return await f.text()}
const req=async (path,body)=>{
 const res=await fetch('lab/'+path,body?{method:'POST',body:JSON.stringify(body),headers:{'X-Lab':'1','Content-Type':'application/json'}}:{cache:'no-store'})
 const v=await res.json();if(!res.ok)throw Error(v.error||'İstek tamamlanamadı');return v
}
function curve(b){
 const a=[10000,...b.closed.map(x=>x.balance)],hi=Math.max(...a),lo=Math.min(...a),delta=hi-lo||1
 let xy=a.map((v,i)=>[i*960/Math.max(1,a.length-1),147-132*(v-lo)/delta].map(n=>n.toFixed(2)).join(',')).join(' ')
 return '<div class="chart4"><svg viewBox="0 0 960 160" preserveAspectRatio="none" role="img" aria-label="Kapanışlarla sanal bakiye"><defs><linearGradient id="p4" x2="0" y2="1"><stop stop-color="#5fdabb" stop-opacity=".32"/><stop offset="1" stop-color="#5fdabb" stop-opacity="0"/></linearGradient></defs><path stroke="#264253" d="M0 15H960 M0 81H960 M0 147H960"/><path stroke="#83a4b4" stroke-dasharray="4 6" d="M0 '+(147-132*(10000-lo)/delta)+'H960"/><polygon fill="url(#p4)" points="0,160 '+xy+' 960,160"/><polyline fill="none" stroke="#70e3c3" stroke-width="2" vector-effect="non-scaling-stroke" points="'+xy+'"/></svg><div class="line apart hint"><span>Başlangıç 10.000 $</span><span>'+cash(lo)+' — '+cash(hi)+'</span><span>'+b.closed.length+' kapanış</span></div></div>'
}
function overview(b){
 const z=b.summary
 return '<div class="nStats">'+[['Net sonuç',cash(z.net_usd)],['Kapanış',fmt(z.n)],['Kâr faktörü',fmt(z.pf,2)],['Varlık düşüşü','%'+fmt(z.equity_dd,2)]].map(([k,v])=>'<div><span>'+k+'</span><strong>'+v+'</strong></div>').join('')+'</div>'+
 (z.n?curve(b):info('Bu aralıkta kapanış yok. Aşağıda bekleme nedenlerini kontrol et.'))+
 '<div class="nCols"><div><h3>Ne yaptı?</h3>'+grid({...R.counts,'Sinyal reddi':b.log.filter(x=>x.action==='BEKLE').length,'Kapanış düşüşü':'%'+fmt(z.max_drawdown_pct,2),'En uzun kayıp serisi':z.worst})+'</div><div><h3>Neden bekledi?</h3>'+grid(b.reject)+grid({'Açık pozisyon':b.open?'Var':'Yok','Risk aşımı':z.overshoot,'Gün bütçesi aşımı':z.day_breach,'Kesintili kapanış':z.gaps})+'</div></div>'+
 '<h3>Stratejiler • tüm dönem</h3>'+table(['Kural','Kapanış','Net USD','Toplam R','Maliyet $','Kârlı dönem','İlk dönem hariç $'],Object.entries(R.books).map(([n,x])=>[label(n),x.summary.n,fmt(x.summary.net_usd,2),fmt(x.summary.total_r,2),fmt(x.summary.cost,2),x.positive+' / '+x.folds.length,fmt(x.sample.net_usd,2)]))+
 '<p>R, başlangıçta riske edilen tutarın katıdır. Bakiyeye yalnız kapanışlar girer. Varlık düşüşü açık işlemleri de içerir. M5 içinde önce aleyhte fiyat varsayılır.</p>'+
 '<h3>Girişten itibaren maliyet testi</h3>'+table(['Maliyet','Kapanış','Net USD','Net R','Kâr faktörü','Düşüş %'],b.stress.map((x,i)=>[[1,1.5,2][i]+'×',x.n,fmt(x.net_usd,2),fmt(x.total_r,2),fmt(x.pf,2),fmt(x.equity_dd,2)]))+
 info('Sabit riskli V8 Tam '+cash(R.fixed.net_usd)+' · Son 30 örnekle kademeli risk '+cash(R.books.V8_TAM.summary.net_usd)+' · Keşif verisi. İleri doğrulama bekliyor.')
}
function detail(b){
 const k=b.uncertainty
 if(view===0)return overview(b)
 if(view===1)return '<h3>Son sinyaller</h3>'+table(['Karar TR','Karar','Piyasa','Neden','Risk $'],b.log.slice(-100).reverse().map(x=>[x.tr.slice(0,16),x.action,x.regime,x.reason,fmt(x.risk,2)]))+
 '<h3>Kapanışlar ve FAZ3 etiketleri</h3>'+table(['UTC','Yön','Giriş','Çıkış','Sonuç $','Tanı'],b.closed.slice(-100).reverse().map(x=>[stamp(x.t),x.d===1?'LONG':'SHORT',fmt(x.entry,2),x.reason,fmt(x.net,2),x.tags.join(' · ')]))+'<p>Etiketler kapanış sonrasında hesaplanır. Tüm kayıtlar JSON içinde.</p>'
 if(view===2)return info('İlk dönem hazırlık için ayrıldı. Bunlar daha önce incelenmiş tarihler. Gelecekteki başarıyı ölçmez.')+
 (k?'<p>'+k.weeks+' hafta · 1.000 blok örneği · Toplam R için %2,5 / %50 / %97,5 değerleri '+[k.lo,k.median,k.hi].map(x=>fmt(x,2)).join(' / ')+'</p>':'<p>Blok analizi için yeterli dönem yok.</p>')+
 table(['Başlangıç UTC','Kapanış','Net USD','Toplam R','Kâr faktörü'],b.folds.map(f=>[f.start.slice(0,10),f.n,fmt(f.net_usd,2),fmt(f.total_r,2),fmt(f.pf,2)]))
 if(view===3)return '<h3>V8 Tam · aynı girişler</h3>'+info('Alternatif çıkışlarda giriş miktarı sabittir. Mumun içindeki sıra bilinmediğinden iki olasılık ayrı hesaplanır.')+
 table(['Politika','İlk uç','Eşleşen','Hariç','Net USD','Net R'],R.paired.map(x=>[x.policy,x.order==='adverse_first'?'Aleyhte':'Lehte',x.n,x.excluded,fmt(x.net,2),fmt(x.total_r,2)]))+(extraDraw.exits?.(R)||'')
 if(view===4){
  let s=R.source,a=R.audit
  return '<div class="nCols"><div><h3>Deney verisi</h3>'+grid({'Kaynak':s.source,'İstenen UTC':s.requested.map(v=>v||'Tümü').join(' – '),'İlk UTC':s.first_utc,'Son UTC':s.last_utc,'M5':s.m5,'Kesinti':s.gaps,'Boş M5 aralığı':s.missing,'Tekrar':s.duplicates,'Gözlenen makas':s.applied_real,'Varsayım':s.applied_fallback})+'</div><div><h3>Saat kontrolü • karşılaştırma</h3>'+grid({'Ortak OHLC':a.overlap,'Tam eşleşme':a.equal,'Farklı':a.mismatches,'H4 başlangıç farkı':a.offsets_s.join(', ')+' sn','MT5 M5':a.mt5.m5,'MT5 başlangıç':a.mt5.first_utc,'MT5 bitiş':a.mt5.last_utc})+'</div></div>'+info(s.profile+' · Boş aralıklara tatiller ve kapalı saatler de dahildir. Karşılaştırma aynı fiyatları iki kez kanıt saymaz.')+'<h3>İzinler</h3>'+rules(R.registry)
 }
 return extra[view-5][1](R,b)
}
function render(){
 if(!$('nResults')||!R)return
 const b=R.books[selected],items=['Özet','Kararlar','Dönemler','Çıkışlar','Veri ve izinler',...extra.filter(t=>t[2](R)).map(t=>t[0])]
 html('nResults','<div class="nTop"><div><small>'+esc((readOnly?'KAYIT • SALT OKUMA':'DENEY TAMAMLANDI')+'  /  '+R.run.slice(0,10))+'</small><h2>'+esc(R.source.first_utc.slice(0,10))+' – '+esc(R.source.last_utc.slice(0,10))+'</h2></div><div class="line"><select aria-label="Sonuç stratejisi" id="nBook">'+Object.keys(R.books).map(n=>'<option value="'+esc(n)+'" '+(selected===n?'selected':'')+'>'+esc(label(n))+'</option>').join('')+'</select>'+btn('nExport','JSON indir')+btn('nCSV','Kapanış CSV')+'</div></div><div class="nTabs">'+items.map((t,i)=>btn('nv'+i,t,i===view?'cta':'')).join('')+'</div><div class="nDetail">'+detail(b)+'</div>')
 $('nBook').onchange=()=>{selected=$('nBook').value;render()}
 items.forEach((_,i)=>click('nv'+i,()=>{view=i;render()}))
 click('nExport',()=>download('Lab_'+R.run+'.json',JSON.stringify(R)))
 click('nCSV',()=>download('Kapanis.csv',['utc,side,entry,stop,target,net,r',...b.closed.map(x=>[stamp(x.t),x.d,x.entry,x.sl,x.tp,x.net,x.r].join(','))].join('\r\n')))
 extraDraw.bind?.()
}
async function status(){
 let seq=serial
 try{
  let v=await req('status')
  if(!$('nStatus')||seq!==serial)return
  task=v;const running=v.running
  $('nStart').disabled=running;$('nPause').hidden=!running
  txt('nPause',v.paused?'Devam et':'Duraklat')
  txt('nStatus',v.error?'Hata · '+v.error:v.paused?'Duraklatıldı':running?v.stage+' · '+fmt(v.n)+' mum':readOnly?'Kayıt açıldı':v.stage)
  $('nProgress').hidden=!running;$('nProgress').value=v.n
  txt('nBeat',v.ts?'Son kontrol '+dateTR(v.ts)+' TR · '+(running?'Yeni kontrol 1 sn içinde':'Sonraki kontrol yeni deneyde'):'Çevrimdışı araştırma hazır. Henüz kontrol yapılmadı.')
  if(v.registry&&$('nReg'))html('nReg',rules(v.registry))
  extraDraw.live?.(v)
  if(v.id&&!running&&!v.error&&!readOnly&&R?.run!==v.id){
   const result=await req('result')
   if(seq!==serial)return
   R=result;view=0;selected='V8_TAM';render()
  }
 }catch(e){if($('nStatus'))txt('nStatus','Hizmete ulaşılamıyor · '+e.message)}
}
async function start(){
 const source=$('nSource').value,raw=source==='csv'?await file('nFile'):''
 need(source!=='csv'||raw,'Önce bir CSV seç.')
 serial++;readOnly=false;R=null;html('nResults','')
 $('nProgress').max=source==='train'?283077:source==='utc'?35269:raw.split('\n').length
 $('nStart').disabled=true;txt('nStatus','Hazırlanıyor')
 await req('start',{source,raw,start:$('nLo').value,end:$('nHi').value,calendar:await file('nCal')})
 await status()
}
async function reopen(){
 const r=JSON.parse(await file('nImport'))
 if(r.schema==='LAB3-RUN'){
  modal('Eski deney · salt okunur',info('Kayıtlı saat yorumu korunuyor. '+(r.source==='train'?'Kaynak saati belirsiz.':'Kayıt saati UTC.'))+grid({'Kaynak':r.source,'Mum':r.count,'Kapanış':r.summary.n,'Net USD':fmt(r.summary.net,2)})+table(['Karar','Net USD'],r.orders.slice(-40).map(x=>[stamp(x.t),fmt(x.net,2)])))
  return
 }
 need(!task.running&&r.schema==='LAB4/1'&&typeof r.run==='string'&&r.books?.V8_TAM&&Object.keys(r.books).every(k=>['V8_TAM','V8_K12','ELMA_TREND','LIMON_KIRILIM','SECICI'].includes(k)),'Uyumsuz veya izinsiz deney')
 // Reopened files are inert. Escape text, validate every displayed number and list.
 const serialized=JSON.stringify(r)
 need(!/<(?![0-9])/.test(serialized),'Dosyada geçersiz metin')
 serial++;readOnly=true;view=0;selected='V8_TAM';R=r;render()
}
function mount(){
 put('<div id="nLab"><section id="nScan"></section><section class="nPanel"><div class="nTop"><div><small>XAUUSD  /  M5 &nbsp; · &nbsp; ARAŞTIRMA</small><h2>Geçmişi test et</h2></div><span class="nTag">Bağımsız sanal bakiye</span></div>'+
 '<div class="line nSetup"><label>Veri kaynağı<select id="nSource"><option value="train">2022–2025 · Saat düzeltmeli</option><option value="utc">2026 · Ocak–Temmuz UTC</option><option value="csv">Yerel UTC CSV</option></select></label><label>İlk gün · UTC<input type="date" id="nLo"></label><label>Son gün dahil<input type="date" id="nHi"></label>'+btn('nStart','4 yıllık deneyi başlat','cta')+btn('nPause','Duraklat')+'</div><label id="nUp" hidden>UTC onaylı XAUUSD M5<input type="file" id="nFile" accept=".csv"></label>'+
 '<div class="nSub">10.000 USD &nbsp; / &nbsp; %0,25 risk &nbsp; / &nbsp; Makas, komisyon ve kayma dahil</div><div class="nMeter"><b id="nStatus" role="status">Hazır</b><span id="nBeat"></span></div><progress id="nProgress" hidden></progress>'+
 '<details><summary>Deney kaydı ve veri seçenekleri</summary><div class="line nSetup"><label>Eski veya yeni deney · JSON<input type="file" accept=".json" id="nImport"></label>'+btn('nOpen','Kaydı aç')+(REV>=35?'<label>Takvim · CSV<input type="file" id="nCal" accept=".csv"></label>':'')+'</div><p>Kaydı açmak kuralları değiştirmez. CSV saatleri UTC olmalıdır. Makas USD/ons. Kaynak saati belirsizse seans sonucu kullanma.</p></details></section><div id="nResults"></div></div>')
 if(!R)html('nResults','<div class="nIntro"><div><small>01 &nbsp; / &nbsp; VERİ</small><h3>Mumları sırayla aç</h3><p>Her kararda yalnız kapanmış M5, M15, H1 ve H4 mumları görülür.</p></div><div><small>02 &nbsp; / &nbsp; KARAR</small><h3>Beklemeyi de ölç</h3><p>Yapı, fiyat veya risk uygun değilse gerekçesini gör.</p></div><div><small>03 &nbsp; / &nbsp; SONUÇ</small><h3>Kuralları karşılaştır</h3><p>Aynı dönemi üç maliyetle sınayıp sonuçları indir.</p></div></div><section class="nDetail"><h2>Strateji izinleri</h2><div id="nReg"></div></section>')
 const refresh=()=>{$('nUp').hidden=$('nSource').value!=='csv';txt('nStart',$('nSource').value==='train'&&!$('nLo').value&&!$('nHi').value?'4 yıllık deneyi başlat':'Deneyi başlat')}
 for(let k of ['nSource','nLo','nHi'])$(k).onchange=refresh
 $('nPause').hidden=true;click('nStart',start);click('nOpen',reopen);click('nPause',async()=>{await req(task.paused?'resume':'pause',{});await status()})
 render();status();clearInterval(polling);polling=setInterval(status,1000)
}
// EXTENSIONS
nav('Araştırma','PRICEACTION  /  YEREL LAB','Araştırma merkezi','M4 18V6m5 12v-8m5 8V3m5 15v-5',mount,()=>{clearInterval(polling);serial++})
})()
