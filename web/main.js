const $=id=>document.getElementById(id),html=(id,s)=>$(id).innerHTML=s,txt=(id,s)=>$(id).textContent=s
const escapeHTML=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';')
const fmt=(v,n=0)=>finite(v)?v.toLocaleString('tr-TR',{minimumFractionDigits:n,maximumFractionDigits:n}):'—'
const price=(v)=>fmt(v,S.sym==='XAUUSD'?2:5)
const iso=t=>new Date(t*1000).toISOString(),stamp=t=>finite(t)?iso(t).slice(0,16).replace('T',' '):'—'
const ist=new Intl.DateTimeFormat('tr-TR',{timeZone:'Europe/Istanbul',day:'2-digit',month:'short',hour:'2-digit',minute:'2-digit'})
const dateTR=t=>ist.format(t*1000)
const live=location.protocol==='http:'&&location.hostname==='127.0.0.1'
const seed=JSON.parse($('seed').textContent)
const S={sym:'XAUUSD',tf:'M5',rows:[],mode:live?'live':'example',tab:0,meta:{},status:{},stopped:false}
const tabs=[],onChange=[],onStatus=[]
let timerToast,loadID=0,pending=false
function toast(msg){txt('toast',msg);$('toast').hidden=false;clearTimeout(timerToast);timerToast=setTimeout(()=>$('toast').hidden=true,4700)}
function safe(f){return async e=>{try{await f(e)}catch(x){toast(x.message)}}}
function click(id,f){$(id).onclick=safe(f)}
function modal(title,body){txt('modalTitle',title);html('details',body);$('modal').showModal()}
function intro(){
 modal('İlk beş dakika',`<ol><li><b>Araştırma.</b> Sol üst sekmeden arşivi incele. Eğitim için tarih seç, Deneyi hazırla ve Oynat düğmelerini kullan. Ayrıntılar DENEY.md dosyasında.</li><li><b>Sanal cüzdan.</b> Canlı fiyatla denemek için MT5_BASLAT.cmd dosyasını çalıştır. İlk ayarları seçip Sanal deneyi başlat düğmesine bas. Eski robotu açma. Demo bakiyesi kullanılmaz.</li><li><b>V8 deneyini aç.</b> Altın PA V8 sekmesinde bir kapanış seç, Karar anını aç veya Gölge deneyi aç düğmesine bas.</li><li><b>Örnekle başla.</b> Arşiv Mart–Nisan 2026 döneminden. Sembolü değiştir ve mumların üzerine gel.</li>
 <li><b>MT5 kaydı için</b> ZIP’i tamamen çıkar. Windows’ta 64 bit Python 3.12 ve açık MT5 demo hesabı gerekir. Algoritmik ticaret kapalı kalsın.</li>
 <li><code>MT5_BASLAT.cmd</code> dosyasını aç. İlk kullanımda Python paketleri internetten kurulur. Açılan yerel sayfada iki fiyatı ve son okuma saatini kontrol et.</li>
 <li>Komut penceresini küçült. Tarayıcıyı kapatsan da kayıt sürer. Bitirirken Kayıt ekranında <b>Kaydı durdur</b> düğmesine bas.</li></ol>
 <p>Geçmiş arşivde hacim ve makas ölçümü yok. Fiyattaki zaman boşluklarını otomatik doldurmuyoruz. CSV yüklemek için Kayıt ekranına git.</p>
 <p><b>Altın PA V8</b> sekmesinde geçmiş günlüğü açabilir veya aktif USD demo hesabının XAUUSD kaydını izleyebilirsin. V8 kaydı olmasa da MT5 fiyat kaydı çalışır.</p><p>Dosyalar bilgisayarında kalır. Program işlem emri göndermez.</p>`)
}
const btn=(id,label,style='')=>`<button id="${id}" class="${style}">${label}</button>`
const pair=(key,value)=>`<div class="pair"><span>${key}</span><b>${value}</b></div>`
const box=(label,v,sub='',style='')=>`<div class="card"><small>${label}</small><div class="value ${style}">${v}</div><div class="hint">${sub}</div></div>`
const card=(label,body)=>`<section class="card"><h2>${label}</h2>${body}</section>`
const table=(heads,rows)=>`<div class="table"><table><thead><tr>${heads.map(h=>'<th>'+h+'</th>').join('')}</tr></thead><tbody>${rows.map(row=>'<tr>'+row.map(v=>'<td>'+escapeHTML(v)+'</td>').join('')+'</tr>').join('')}</tbody></table></div>`
function nav(name,kicker,title,path,draw,leave){tabs.push({name,kicker,title,path,draw,leave})}
function activeRows(){return S.cut==null?S.rows:S.rows.slice(0,S.cut)}
function switchTab(i){
 clearTimeout(timerToast);$('toast').hidden=true
 tabs[S.tab]?.leave?.()
 S.tab=i
 document.querySelectorAll('nav button').forEach(b=>{const j=+b.id.slice(3);b.classList.toggle('active',j===i);b.setAttribute('aria-pressed',String(j===i))})
 draw()
}
function draw(){
 const tab=tabs[S.tab],a=activeRows()
 $('selectors').hidden=S.tab>=8
 txt('topic',tab.kicker);txt('headline',tab.title)
 $('sym').value=S.sym;$('sym').disabled=S.mode==='file'||S.mode==='v8'
 $('tf').value=S.tf;$('tf').disabled=S.mode!=='live'
 $('refresh').hidden=S.mode!=='live'||S.stopped
 txt('connect',live&&S.mode!=='live'?'MT5 ekranına dön':live?'Kayıt ekranı':'Nasıl başlatırım?')
 txt('badge',S.mode==='live'?'MT5 • DEMO':S.mode==='v8'?'V8 • ALTIN ARŞİVİ':S.mode==='file'?'YÜKLENEN CSV':'TARİHSEL ARŞİV')
 txt('foot',S.sym+' · '+S.tf+' · '+fmt(a.length)+' mum · '+(a.length?stamp(a[0][0])+' — '+stamp(a.at(-1)[0])+' UTC · ':'')+(S.mode==='example'?'Ork.ad • PriceAction FX 7.0.1 arşivi · ':'')+'Araştırma amaçlıdır. Emir gönderilmez.')
 if(S.tab===8){
 txt('badge',live?'SANAL • XAUUSD':'ARŞİV • XAUUSD')
 txt('foot','Research Lab 2.1.1 · Fiyat kaynağı ve cüzdan birbirinden ayrıdır. MT5’e emir gönderilmez.')
 }
 if(S.tab===9){
 txt('badge','ARAŞTIRMA • XAUUSD')
 txt('foot','Tarihsel deneyler ayrıdır. Canlı sanal cüzdanın ayarları ve bakiyesi korunur.')
 }
 if(S.tab===10){txt('badge','XAUUSD • SANAL');txt('foot','Araştırma ve simülasyon  /  Demo ve gerçek hesaba emir iletilmez.')}
 html('page','')
 if(S.cut!=null&&S.tab!==4)html('page','<div class="notice">Oynatma zamanı sabit. Diğer araçlar yalnız bu ana kadar açılan mumları görüyor. Tam veriye Oynatma ekranından dön.</div>')
 if(!a.length&&S.tab!==10&&S.tab!==0&&S.tab!==2&&S.tab!==1&&S.tab!==7&&S.tab!==8&&S.tab!==9){
   $('page').insertAdjacentHTML('beforeend',card('Veri bekleniyor','<p>Önce kayıt ekranında örnek arşivi aç veya MT5 verisini yenile.</p>'))
 }else{tab.draw(a)}
 health()
}
function put(body){$('page').insertAdjacentHTML('beforeend',body)}
function setData(mode,sym,tf,rows,meta={}){
 tabs[S.tab]?.leave?.();loadID++;pending=false
 for(const f of onChange)f()
 Object.assign(S,{mode,sym,tf,rows,meta,cut:null,v8mark:null})

 draw()
}
function download(name,text){
 let a=document.createElement('a')
 const url=URL.createObjectURL(new Blob([text],{type:name.endsWith('.json')?'application/json':'text/csv;charset=utf-8'}))
 a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),5000)
}
function endpoint(path){return path+'?symbol='+S.sym+'&frame='+S.tf}
async function api(path,post=false){
 need(live,'Bağlantı için MT5_BASLAT.cmd kullan.')
 const res=await fetch(path,post?{method:'POST',headers:{'X-Lab':'1'}}:{cache:'no-store'})
 const data=await res.json()
 need(res.ok,data.error||'İstek tamamlanamadı.');return data
}
async function loadLive(s,f,range=''){
 const id=++loadID;pending=true
 try{
 const x=await api('data?symbol='+s+'&frame='+f+range)
 if(id!==loadID)return
 S.status=x;S.lost=false
 setData('live',s,f,x.rows,{range,total:x.totals[0]})
 }catch(e){if(id===loadID){S.lost=true;draw();toast('Yerel hizmete ulaşılamadı. Komut penceresini kontrol et.')}}finally{if(id===loadID)pending=false}
}
function health(){
 const x=S.status,q=S.cut==null&&!S.lost&&!S.stopped?(x.quotes||{}):{}
 const alerts=[...new Set([...(x.alerts||[]),x.error].filter(Boolean))]
 const msg=S.stopped?'Kayıt sonlandırıldı.':S.lost?'Yerel kayıt hizmetine ulaşılamıyor. Son okuma gösteriliyor.':alerts.join(' • ')
 txt('health',live?S.stopped?'Durduruldu':S.lost?'Bağlantı yok':(x.stage==='Demo kayıt'&&S.tab===8?'Fiyat akışı':x.stage||'Bağlanıyor')+(x.last?' · '+iso(x.last).slice(11,19)+' UTC':''):'Çevrimdışı • Canlı fiyat yok')
 $('warning').hidden=!msg;txt('warning',msg)
 if($('quotes')&&S.cut==null){
 html('quotes',symbols.map(s=>{
 let v=q[s],age=v?Math.max(0,Math.floor(x.now-v.ms/1000)):null
 return pair(s,v?fmt(v.bid,s==='XAUUSD'?2:5)+' / '+fmt(v.ask,s==='XAUUSD'?2:5)+'<div class="hint">'+age+' sn önce</div>':'—')
 }).join('')+pair('Bu oturumda eklenen',fmt(x.inserted))+pair('Reddedilen satır',fmt(x.bad)))
 }
 const c=x.clock||{}
 if($('clockInfo')&&S.cut==null){
 let label=c.active&&!S.lost&&!S.stopped?('UTC • MT5 farkı '+(c.offset_s>0?'+':'')+(c.offset_s/3600)+' sa'):'Beklemede'
 let note=c.active?(x.held?'Önceki haftanın saatleri ayrıldı. Veri kalitesi ekranına bak.':''):(c.message||'İlk ölçüm bekleniyor.')
 if(S.stopped||S.lost)note='Kayıt hizmeti etkin değil.'
 html('clockInfo',pair('Saat',label)+'<p class="hint">'+escapeHTML(note)+'</p>')
 }
 onStatus.forEach(f=>f(x))
}
async function poll(){
 if(!live||S.stopped)return
 try{
 const seq=loadID
 let x=await api(endpoint('status'))
 if(pending||seq!==loadID)return
 if(S.stopped)return
 S.status=x;S.lost=false
 if(S.mode==='live'&&S.tab===0&&S.cut==null&&!S.meta.range&&x.totals[2]&&(x.totals[2]!==S.rows.at(-1)?.[0]||x.totals[0]!==S.meta.total)&&!(LEVEL>=5&&journal.length)){
  await loadLive(S.sym,S.tf)
 }
 }catch{S.lost=true}
 health()
}
function chart(a,id='chart',frameStep=sec[S.tf],zone='UTC'){
 const can=$(id);if(!can||!a.length)return
 const w=can.clientWidth,h=can.clientHeight,d=window.devicePixelRatio||1
 if(!w)return
 can.width=w*d;can.height=h*d
 const c=can.getContext('2d');c.scale(d,d)
 const right=w-73,bars=a.slice(-Math.max(18,Math.floor(right/8))),step=right/bars.length
 const low=Math.min(...bars.map(r=>r[3])),high=Math.max(...bars.map(r=>r[2])),span=(high-low)||1
 const vol=Math.max(0,...bars.map(r=>r[5]||0)),base=h-(vol?76:37)
 function y(p){return 13+(high-p)/span*(base-18)}
 function line(x,y,X,Y,color){c.beginPath();c.strokeStyle=color;c.moveTo(x,y);c.lineTo(X,Y);c.stroke()}
 c.font='11px Segoe UI, sans-serif';c.fillStyle='#9DB0C3'
 for(let i=0;i<=4;i++){
 let p=high-i*(high-low)/4;line(0,y(p),right,y(p),'#233442');c.fillText(price(p),right+7,y(p)+4)
 }
 for(let i=0;i<bars.length;i++){
 const [t,o,hi,lo,cl,v]=bars[i],x=(i+.5)*step,col=cl>=o?'#68dfc0':'#fb8987'
 if(i&&t-bars[i-1][0]!==frameStep){c.setLineDash([4,5]);line(x-step/2,0,x-step/2,base,'#ae8958');c.setLineDash([])}
 line(x,y(lo),x,y(hi),col);c.fillStyle=col
 c.fillRect(x-step*.31,Math.min(y(o),y(cl)),step*.62,Math.max(1,Math.abs(y(cl)-y(o))))
 if(vol&&v){c.globalAlpha=.45;c.fillRect(x-step*.31,h-26,step*.62,-38*v/vol);c.globalAlpha=1}
 if(i%Math.ceil(110/step)===0&&x+75<w){c.fillStyle='#9db0c3';c.fillText(iso(t).slice(5,16).replace('T',' '),x-2,h-5)}
 }
 function details(i){const r=bars[i];txt(id+'Info',stamp(r[0])+' '+zone+'  •  A '+price(r[1])+'   Y '+price(r[2])+'   D '+price(r[3])+'   K '+price(r[4]))}
 details(bars.length-1)
 can.onpointermove=e=>details(Math.min(bars.length-1,Math.max(0,Math.floor(e.offsetX/step))))
 can.onpointerleave=()=>details(bars.length-1)
}
const plot=(id='chart')=>`<canvas class="chart" id="${id}" aria-label="Kapanmış mum grafiği"></canvas><div class="hint" id="${id}Info"></div>`
nav('Kayıt','PİYASA VERİSİ','Kayıt merkezi','M3 12h3l3-9 5 18 3-9h4',a=>{
 const r=a.at(-1),prev=a.at(-2)
 const delta=prev?(r[4]/prev[4]-1)*100:null
 put(`<div class="cards">${box('SON KAPANIŞ',price(r?.[4]),r?dateTR(r[0]+sec[S.tf])+' TSİ':'Mum yok')}${box('DEĞİŞİM',finite(delta)?(delta>0?'+':'')+fmt(delta,3)+'%':'—','Önceki kayda göre',delta>0?'up':delta<0?'down':'')}${box('TİCK HACMİ',fmt(r?.[5]),'Son kapalı mum')}${box('MAKAS',price(r?.[7]),'Mum • fiyat birimi')}</div>
 <div class="split"><section class="card"><div class="line apart"><h2>${S.sym} <span class="hint"> / ${S.tf}</span></h2><span class="hint">UTC · ${fmt(a.length)} mum</span></div>
 ${r?plot():'<p>Henüz mum yok. MT5 demo hesabını ve bağlantı durumunu kontrol et. Örnek arşiv çevrimdışı kullanılabilir.</p>'}</section>
 ${live?card('MT5 veri akışı','<p>Bid / Ask • Anlık fiyatlar</p><div id="quotes"></div><div id="clockInfo"></div><p>Komut penceresi açık kaldığı sürece kayıt sürer.</p>'+btn('stop','Kaydı durdur')+' '+btn('clockLog','Saat raporu')):
 card('İlk kullanım',`<p>Şu an internet bağlantısı gerektirmeyen çalışma alanındasın.</p><div class="pair"><b>01</b><span>Üstten altın veya euro seç.</span></div><div class="pair"><b>02</b><span>Bir mumun üzerine gel.</span></div><div class="pair"><b>03</b><span>İlk kayıt için demo MT5’i aç.</span></div><p>Arşivde makas ve hacim yok.</p>${btn('help','Bağlantıyı göster')}`)}</div>
 <div class="card"><div class="line apart"><h2>Veri dosyaları</h2><div class="line">${btn('sample','Örnek arşiv')}${btn('load','CSV aç')}${btn('save','Mumları indir')}</div></div>
 <input type="file" id="upload" accept=".csv" hidden>
 <p class="hint">CSV • Bir sembol, tek zaman dilimi, UTC saniyesi. Kesikli sarı çizgiler süre atlamalarını gösterir.</p>
 ${live?'<div class="line">'+btn('all','MT5 • Tüm mumlar')+btn('ticks','MT5 • Tüm tickler')+'</div>':''}</div>`)
 if(r)chart(a)
 if(live){
 if(S.cut!=null)txt('quotes','Oynatma sırasında kotasyonlar gizlenir.')
 click('clockLog',()=>{
 const c=S.status.clock||{}
 const names=['Ölçüm saati UTC','Durum','Ham fark (sn)','Uygulanan fark (sn)','Ham MT5','Düzeltilen UTC']
 modal('Saat raporu','<p>Fark, iki sembolün zaman damgaları ile bilgisayarın UTC saati karşılaştırılarak ölçülür. Windows saat dilimini değiştirme.</p>'+
 symbols.map(k=>'<h3>'+k+'</h3>'+[stamp(c.host),c.active?'Etkin':'Bekliyor',fmt(c.delta_s?.[k],2),c.active?fmt(c.offset_s):'—',stamp(c.raw_ms?.[k]/1000),stamp(c.utc_ms?.[k]/1000)].map((v,i)=>pair(names[i],v)).join('')).join('')+
 '<p>Rapora kullanıcı adı, hesap numarası veya fiyat eklenmez.</p>'+btn('diag','Raporu indir'))
 click('diag',()=>download('saat_raporu.json',JSON.stringify({version:'2.1.1',clock:c,held:!!S.status.held},null,2)))
 })
 click('stop',async()=>{if(!confirm('Kayıt ve sanal takip duracak. Açık sanal işlemin çıkışı tekrar bağlantı kurulana kadar izlenemez. Kapatılsın mı?'))return;await api('stop',true);S.stopped=true;S.status.quotes={};draw()})
 if(S.stopped)$('stop').disabled=true
 for(let [id,name] of [['all','bars.csv'],['ticks','ticks.csv']])click(id,()=>{need(!S.stopped&&S.cut==null,'Önce kaydı aç ve tam veriye dön.');location.href=endpoint(name)})
 }else click('help',intro)
 click('sample',()=>example(S.sym))
 click('save',()=>{need(a.length,'Veri yok.');download(S.sym+'_'+S.tf+'_'+S.mode+'.csv',candleCSV(S.sym,S.tf,a))})
 click('load',()=>$('upload').click())
 $('upload').onchange=safe(async()=>{const file=$('upload').files[0];if(!file)return;need(file.size<64000000,'Dosya 64 MB sınırını aşıyor.');let d=readCSV(await file.text());setData('file',d.sym,d.tf,d.rows,{dup:d.dup,reverse:d.reverse});toast('CSV açıldı. Veritabanına yazılmadı.')})
})
function example(s){setData('example',s,'M5',seed[s])}
function boot(){
 html('nav',tabs.map((t,i)=>'<button id="tab'+i+'"><svg viewBox="0 0 24 24"><path d="'+t.path+'"/></svg>'+t.name+'</button>').join(''))
 $('nav').prepend($('tab9'),$('tab8'))
 tabs.forEach((t,i)=>click('tab'+i,()=>switchTab(i)))
 html('tf',Object.keys(sec).map(f=>'<option>'+f+'</option>').join(''))
 $('sym').onchange=$('tf').onchange=()=>S.mode==='live'?loadLive($('sym').value,$('tf').value):example($('sym').value)
 click('refresh',()=>loadLive(S.sym,S.tf,S.meta.range||''))
 click('how',intro);click('close',()=>$('modal').close())
 click('connect',()=>{if(!live)return intro();switchTab(0);return loadLive(S.sym,S.tf)})
 if(window.LAB_DESK)$('nav').prepend($('tab10'))
 switchTab(window.LAB_DESK?10:live?8:9)
 if(live){loadLive(S.sym,S.tf);setInterval(poll,4000)}else example(S.sym)
 window.addEventListener('resize',()=>{if($('chart'))chart(activeRows())})
}
