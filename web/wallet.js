// The service owns all live decisions. Closing this view never stops the local worker.
let walletSeq=0,walletTimer,walletBusy=false,walletCase=0
const cash=n=>finite(n)?fmt(n,2)+' USD':'—'
function equityPlot(w){
 const a=w.rows.map(x=>x.balance).reverse()
 if(w.n===a.length)a.unshift(w.cfg.initial)
 if(a.length<2)return '<p class="blank21">İlk sanal işlem kapandığında bakiye çizgisi burada belirecek.</p>'
 const hi=Math.max(...a),lo=Math.min(...a),range=hi-lo||1
 const pts=a.map((v,i)=>(5+490*i/(a.length-1)).toFixed(2)+','+(99-88*(v-lo)/range).toFixed(2))
 const color=a.at(-1)>=a[0]?'#70e3c3':'#ff9b8c'
 return '<svg class="curve21" viewBox="0 0 500 112" role="img" aria-label="Kapanışlara göre sanal bakiye"><defs><linearGradient id="ink21" x1="0" x2="0" y1="0" y2="1"><stop stop-color="'+color+'" stop-opacity=".24"/><stop offset="1" stop-color="'+color+'" stop-opacity=".01"/></linearGradient></defs>'+
 '<path stroke="#2b414e" stroke-dasharray="4 5" d="M5 11H495 M5 55H495 M5 99H495"/>'+
 '<polygon fill="url(#ink21)" points="5,110 '+pts.join(' ')+' 495,110"/><polyline fill="none" stroke="'+color+'" stroke-width="2.5" stroke-linejoin="round" points="'+pts.join(' ')+'"/><circle cx="495" cy="'+pts.at(-1).split(',')[1]+'" r="4" fill="'+color+'"/></svg>'+
 '<div class="line apart hint"><span>En düşük '+cash(lo)+'</span><span>En yüksek '+cash(hi)+'</span></div>'
}
function renderWallet(w){
 const arc=!live,p=w.pos,cfg=w.cfg,delta=w.balance-cfg.initial
 const title=arc?'Arşiv deneyi':w.flat?'Çıkış bekleniyor':w.run?(w.fresh?'Tarama açık':'Veri bekleniyor'):p?'Yalnız çıkış takibi':w.started?'Duraklatıldı':'Başlamadı'
 const tip=arc?'2026 · Ocak–Temmuz · 35.269 M5 mum':w.fresh?'XAUUSD · '+fmt(w.quote.bid,2)+' / '+fmt(w.quote.ask,2)+' · '+dateTR(w.quote.ms/1000)+' TR':'Yeni ve doğrulanmış fiyat bekleniyor'
 txt('walletState',title)
 txt('tip21',tip)
 const state=[w.run,w.started,!!p,!!w.flat].join('/')
 if(window.LAB_DESK){
  $('config21').hidden=true
  txt('walletState',p?'Eski cüzdan · yalnız çıkış':'Eski sanal cüzdan · arşiv')
  if(!$('goLab21')){
    html('actions21',btn('goLab21','Araştırma merkezine git','cta'))
    click('goLab21',()=>switchTab(10))
  }
 }else if(!arc&&$('actions21').dataset.state!==state){
  $('actions21').dataset.state=state
  html('actions21',(w.run?btn('pause21','Yeni girişleri durdur'):!p?btn('start21',w.started?'Taramaya devam et':'Sanal deneyi başlat','cta'):'')+(p&&!w.flat?btn('flat21','Sanal işlemi kapat'):''))
  for(const cmd of ['start','pause','flat'])if($(cmd+'21'))click(cmd+'21',()=>action21(cmd))
  $('config21').hidden=!!w.started
 }
 const why=arc?'Bu veriler bilgisayarındaki sanal cüzdana eklenmez. M5 içindeki fiyat sırası varsayımsaldır.':
 (w.started?w.message:'Bakiye ve maliyetleri seç. Başlatınca ilk uygun yeni kapanışı bekleyeceğiz.')
 txt('why21',window.LAB_DESK?(p?'Eski pozisyonun çıkışını izlemek için Araştırma bölümünde demo fiyatlarını bağla.':'Burada eski kayıtlar gösterilir. Yeni deneyleri ve sanal cüzdanları Araştırma bölümünden yönet.'):why)
 html('summary21','<div class="paperGrid"><section class="card balance21"><div class="line apart"><small>SANAL BAKİYE</small><span class="'+(delta>=0?'up':'down')+'">'+(delta>0?'+':'')+cash(delta)+'</span></div>'+
 '<div class="value">'+cash(w.balance)+'</div><div class="hint">Başlangıç '+cash(cfg.initial)+' · '+(w.n>50?'Son 50':fmt(w.n))+' kapanış</div>'+equityPlot(w)+'</section>'+
 card(arc?'Deney koşulları':'Açık sanal işlem',arc?pair('Makas / ons',cash(w.assumed))+pair('Kayma / yön',cash(cfg.slip))+pair('Komisyon / lot',cash(cfg.fee))+pair('Bulunan yapı',fmt(w.hits))+'<p class="hint space">Arşivde fiyat boşluğu ve mum içi sıra sonuçları etkiler. Maliyetler lotu ve işlem seçimini değiştirebilir.</p>':p?
 pair(p.d>0?'LONG • yükseliş':'SHORT • düşüş',fmt(p.oz/100,2)+' lot')+pair('Giriş',fmt(p.entry,2))+pair('Stop / Hedef',fmt(p.sl,2)+' / '+fmt(p.tp,2))+pair('Şimdi kapansa',cash(w.mark))+pair('En geç çıkış',dateTR(p.deadline/1000)+' TR')+(p.gap?'<p class="gold">Akış kesintisi var. Öğrenmeye alınmaz.</p>':''):
 '<p class="space">Şu an işlem yok. Bot, dört zaman dilimindeki koşulları birlikte kontrol eder.</p>'+pair('Değerlendirilen kapanış',fmt(w.checks))+pair('Bulunan yapı',fmt(w.candidates))+pair('Son kontrol',w.checks?dateTR(w.checked||w.seen)+' TR':'—'))+
 '</div><div class="cards">'+box('KAPANIŞ',fmt(w.n),fmt(w.days)+' işlem günü')+box('POZİTİF SONUÇ',w.n?fmt(w.wins/w.n*100,1)+'%':'—',fmt(w.wins)+' pozitif kapanış')+box('EN BÜYÜK DÜŞÜŞ',fmt(w.dd*100,2)+'%','Kapanışlar üzerinden')+box('MALİYET',cash(w.cost),'Net sonuca dahil')+'</div>')
 html('learn21',table(['Yapı','Örnek','Ort. net R','Sonraki risk'],w.models.map((m,i)=>[v8Names[i+1],m.n,m.n?fmt(m.avg,3):'—',m.factor<1?'Yarı bütçe':m.n<12?'Gözlem':'Normal bütçe']))+
 '<p class="hint space">Her yapı için son 30 geçerli sonuç izlenir. En az 12 örnek ve negatif ortalama varsa sonraki risk bütçesi yarıya iner. 1R, girişte planlanan kayıptır. Elle kapanan veya veri kesintisi yaşayan '+fmt(w.excluded)+' sonuç öğrenme dışında.</p>')
 const host=$('rows21')
 if(host.dataset.key!==[walletCase,w.n,w.started].join('/')){
  host.dataset.key=[walletCase,w.n,w.started].join('/')
  host.innerHTML=w.n?'<div class="line apart"><p>En son '+fmt(w.rows.length)+' kapanış · İstanbul saati</p>'+btn('export21','Tüm kapanışları indir')+'</div>'+
   table(['No','Giriş','Yön','Lot','Giriş fiyatı','Çıkış fiyatı','Net USD','Net R','Neden','Öğrenme'],w.rows.map(x=>[x.id,dateTR(x.ms/1000),x.d===1?'LONG':'SHORT',fmt(x.oz/100,2),fmt(x.entry,2),fmt(x.exit,2),fmt(x.net,2),fmt(x.r,2),x.reason,x.eligible?'Dahil':'Hariç'])):
   '<p>Bir işlem kapandığında giriş, çıkış, maliyet ve sonuç kaydedilir.</p>'
  if(w.n)click('export21',async()=>{
   const data=arc?w:await api('paper?all=1')
   const keys=Object.keys(data.rows[0])
   const source=arc?'archive_'+w.assumed:'paper'
   download('XAUUSD_'+source+'.csv',['source,'+keys.join(','),...data.rows.map(r=>source+','+keys.map(k=>r[k]).join(','))].join('\n'))
  })
 }
 txt('rules21','Komisyon '+cash(cfg.fee)+' / lot gidiş dönüş · Kayma '+cash(cfg.slip)+' / ons her yön · Kâr faktörü '+(finite(w.pf)?fmt(w.pf,2):'—'))
}
async function updateWallet(){
 const seq=walletSeq
 if(!live||walletBusy||!$('summary21'))return
 try{
  const w=await api('paper')
  if(seq!==walletSeq||walletBusy||!$('summary21'))return
  renderWallet(w)
 }catch(e){
  if(seq!==walletSeq)return
  txt('walletState','Bağlantı yok');txt('tip21','Son okunan değerler gösteriliyor.')
  txt('why21','Kayıt penceresini kontrol et. Yeni işlem durumu doğrulanamıyor.')
 }
}
async function action21(cmd){
 if(walletBusy)return
 if(cmd==='flat'&&!confirm('Yeni girişler duracak. Açık sanal işlem ilk uygun fiyatta kapatılsın mı?'))return
 if(cmd==='start'&&!$('config21').hidden&&!$('config21').reportValidity())return
 const seq=++walletSeq
 walletBusy=true
 try{
  const q=new URLSearchParams({cmd})
  for(const k of ['initial','fee','slip'])q.set(k,$(k+'21').value)
  const w=await api('paper?'+q,true)
  if(walletSeq===seq&&$('summary21'))renderWallet(w)
 }finally{walletBusy=false}
}
nav('Sanal cüzdan','PAPER TRADING   /   XAUUSD','Sanal cüzdan','M4 6h15a2 2 0 0 1 2 2v11H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h12v2 M21 11h-6v4h6 M17 13h1',()=>{
 clearInterval(walletTimer);walletSeq++
 if(S.cut!=null){
 put(card('Oynatma açık','<p>Geleceğe ait sonuçlar gizli. Canlı sanal motorun çalışma durumu değişmedi.</p>'+btn('back21','Tam veriye dön')))
 click('back21',()=>{S.cut=null;draw()});return
 }
 const form='<form class="line form" id="config21" hidden><label>Sanal bakiye · USD<input required type="number" id="initial21" value="10000" min="100" max="10000000" step="0.01"></label><label>Komisyon · USD / lot<input required type="number" id="fee21" value="7" min="0" max="500" step="0.01"></label><label>Kayma · USD / ons / yön<input required type="number" id="slip21" value="0.05" min="0" max="5" step="0.01"></label></form>'
 put('<section class="card hero21"><div class="line apart"><div class="line"><b id="walletState">Yükleniyor</b><span id="tip21" class="hint"></span></div><small>MT5’E EMİR GÖNDERİLMEZ</small></div>'+
 (live?form+'<div id="actions21" class="line space"></div>':'<div class="line space"><label>Maliyet senaryosu<select id="case21"><option>Standart</option><option>İki kat maliyet</option></select></label><p>Canlı fiyatla başlamak için <code>MT5_BASLAT.cmd</code> dosyasını aç.</p></div>')+
 '<div id="why21" class="space"></div></section>')
 put('<div class="stack" id="summary21"></div>')
 put(card('Öğrenme günlüğü','<div id="learn21"></div>'))
 put(card('Sanal işlemler','<div class="space" id="rows21"></div>'))
 put(card('Deney kuralları','<p class="space" id="rules21"></p><p>V8 fiyat yapıları · H4, H1, M15 ve M5 · Hafta içi 10.00–19.00 TR · Tek açık işlem · Günlük adet sınırı yok. Planlanan risk en çok %0,25, günlük kayıp bütçesi %0,50. Kayıptan sonra 30 dakika ara. Fiyat boşluğu bütçeyi aşabilir.</p><p>Arşiv ve canlı deney ayrıdır. Demo veya gerçek hesaba otomatik geçiş yok. Sonuçlar gelecek performansı garanti etmez.</p>'))
 if(live){$('config21').onsubmit=e=>e.preventDefault();updateWallet();walletTimer=setInterval(updateWallet,3000)}
 else{
 $('case21').selectedIndex=walletCase
 $('case21').onchange=()=>{walletCase=$('case21').selectedIndex;renderWallet(sample8.paper[walletCase])}
 renderWallet(sample8.paper[walletCase])
 }
},()=>{clearInterval(walletTimer);walletSeq++})

