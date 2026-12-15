// Research data never passes through the live paper command endpoint.
const Studio=(()=>{
const C=Chrono,level=REV
const fed=['01-28T19','03-18T18','04-29T18','06-17T18'].map(s=>[Date.parse('2026-'+s+':00:00Z')/1000,'FOMC'])
let archive,step=300,data=sample8.bars,source='utc',sim,end=0,first=0,cfg,timer,epoch=0,view='review',news=fed,design,results,series,runSource
const used=new Set()
const money=n=>finite(n)?fmt(n,2)+' $':'—'
const clock=()=>runSource==='train'?'kaynak saati':'UTC'
const family=k=>v8Names[k]
const dir=d=>d>0?'LONG':'SHORT'
const off=()=>{clearInterval(timer);timer=null;if($('go3'))txt('go3','Oynat')}
const leave=()=>{off();epoch++}
const options=a=>a.map(([v,t])=>'<option value="'+v+'">'+t+'</option>').join('')
const safeText=x=>String(x).replace(/[",\n\r]/g,' ')
function csv(name,rows){
 if(!rows.length)return toast('Henüz kayıt yok.')
 const keys=Object.keys(rows[0])
 download(name+'.csv',[keys.join(','),...rows.map(x=>keys.map(k=>safeText(x[k]??'')).join(','))].join('\r\n'))
}
function loadCSV(text){
 const q=readCSV(text)
 need(q.sym==='XAUUSD'&&['M1','M5'].includes(q.tf),'Lab biçiminde UTC XAUUSD M1 veya M5 seç.')
 C.validate(q.rows,sec[q.tf])
 return q
}
async function trainData(){
 if(archive)return archive
 const bytes=Uint8Array.from(atob($('train3').textContent),s=>s.charCodeAt(0))
 const s=await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).text()
 const rows=s.trim().split('\n').slice(1).map(line=>{let [t,...r]=line.split(',');return [Date.parse(t+'Z')/1000,...r.map(Number)]})
 C.validate(rows,300);need(rows.length===283077,'Eksik arşiv.')
 archive=rows;return archive
}
function diagnostics(rows){
 if(!rows.length)return '<p>Kapanış yok. Açık işlemlere sonuç yazılmaz.</p>'
 const bad=rows.filter(x=>x.net<0)
 const regroup=(a,k)=>table(['Grup','Adet','Net USD','Ort. R','Kâr faktörü'],C.group(a,k).map(z=>[z.label,z.n,fmt(z.net,2),fmt(z.r,3),fmt(z.pf,2)]))
 return '<div class="split"><div><h3>Zarar kayıtları</h3>'+(bad.length?regroup(bad,C.diagnosis):'<p>Negatif sonuç yok.</p>')+'</div><div><h3>Yapı başına sonuç</h3>'+regroup(rows,x=>family(x.k))+'</div></div><p class="hint space">Etiketler gözlenen sonuçları açıklar. Bir zararın kesin nedenini kanıtlamaz. Kesintiler toplamda kalır, öğrenmeye girmez.</p>'+
 table(['Karar','Yön','Yapı','Çıkış','Net USD','Net R','Gözlem'],rows.slice(-100).reverse().map(x=>[stamp(x.t),dir(x.d),family(x.k),x.reason,fmt(x.net,2),fmt(x.r,2),C.diagnosis(x)]))
}
async function oldReport(){
 const w=live?await api('paper?all=1'):sample8.paper[0]
 if(!$('old3'))return
 const rows=w.rows.slice().reverse()
 html('old3','<p>'+ (live?'Canlı sanal cüzdandan salt okunur kopya':'2.1 standart arşiv deneyi')+' · '+rows.length+' kapanış · UTC</p>'+diagnostics(rows)+btn('oldOut3','Tanıları indir'))
 click('oldOut3',()=>csv('tani',rows.map(x=>({...x,diagnosis:C.diagnosis(x)}))))
}
async function checkLocked(){
 off()
 const el=$('checkOut3'),a=$('locked3').files[0],b=$('fresh3').files[0]
 el.textContent=''
 need(a&&b&&a.size<100000&&b.size<64000000,'Kural kaydı ve uygun CSV dosyası gerekli.')
 const {sha256,...p}=JSON.parse(await a.text())
 need(sha256===await digest(p)&&p.schema==='LAB3-FROZEN'&&Number.isSafeInteger(p.after)&&p.after>0,'Kural kaydı değişmiş veya uyumsuz.')
 const q=loadCSV(await b.text()),c=C.config(p.cfg)
 need(p.memory&&Object.entries(p.memory).every(([k,list])=>/^[123][|](Yatay|Trend|Yüksek oynaklık)$/.test(k)&&Array.isArray(list)&&list.length<=30&&list.every(finite)),'Bellek biçimi geçersiz.')
 need(q.rows[0][0]>=p.after+(p.source==='train'?86400:0)&&sec[q.tf]===p.step,'Önceki dönemle çakışıyor veya süre farklı.')
 const out=C.exam(q.rows,p.step,c,false,{pick:c.id,until:0,ranked:[{id:c.id,memory:p.memory}]})
 const dataHash=await digest(q.rows)
 if(el!==$('checkOut3')||$('locked3').files[0]!==a||$('fresh3').files[0]!==b)return
 el.innerHTML='<p class="space">'+C.names[c.id]+' · '+stamp(q.rows[0][0])+' UTC · Yalnız yeni seri. Dosyanın daha önce görülmediği doğrulanamaz.</p>'+examTable(out)+btn('fileOut3','Sonuç dosyası')
 click('fileOut3',()=>download('Ileri_deney.json',JSON.stringify({sha256,dataHash,out},null,2)))
}
function mount(){
 if(S.cut!=null){
 put(card('Oynatma açık','<p>Araştırma geçmişine dönmek için oynatma kesimini kaldır.</p>'+btn('reset3','Tam veriye dön')))
 click('reset3',()=>{S.cut=null;draw()});return
 }
 if(level>=23){
 put(`<section class="card run3"><div class="line apart"><div><small>XAUUSD &nbsp; / &nbsp; GEÇMİŞ FİYATLAR</small><h2>Deneyini kur</h2></div><span class="tag3">Sanal cüzdandan bağımsız</span></div>
 <div class="fast3"><button class="cta" id="full3">4 yıllık deneyi başlat</button><span>2022–2025 · 283.077 mum · Eski saat yorumu · V8 temel · Kademeli risk · Varsayılan maliyetler</span></div>
 <div id="fastInfo3" role="status"></div>
 <div class="line form"><label>Veri kaynağı<select id="source3">${options([['utc','2026 · Ocak–Temmuz · UTC'],['train','2022–2025 · Kaynak saati'],['file','Kendi XAUUSD dosyam']])}</select></label>
 <label>İlk gün<input type="date" id="date3"></label><label>Son gün (dahil)<input type="date" id="to3"></label>
 ${btn('run3','Deneyi hazırla','cta')}${level>=29?btn('blind3','Sınavı hazırla'):''}</div>
 <div id="upload3" hidden><label>UTC · Lab CSV<input type="file" id="csv3" accept=".csv"></label><p class="hint">Kayıt → XAUUSD → M1 veya M5 → Mumları indir. En çok 500.000 satır.</p></div>
 <p id="meta3" class="hint space"></p><button id="example3">14 Ocak 2026’yı dene</button>
 <details><summary>Bakiye, maliyetler ve kurallar</summary><div class="line form">${[['cash','Bakiye · USD'],['spread','Makas · USD/ons'],['fee','Komisyon · USD/lot'],['slip','Kayma · USD/ons/yön']].map(([k,name])=>'<label>'+name+'<input id="'+k+'3" type="number" step=".01" value="'+C.defaults[k]+'"></label>').join('')}
 ${level>=26?'<label>Öğrenme<select id="adapt3"><option value="yes">Kademeli risk</option><option value="no">Sabit risk</option></select></label>':''}
 ${level>=28?'<label>Kural<select id="rule3">'+options(C.names.map((n,i)=>[i,n]))+'</select></label>':''}</div><p class="hint">Sabit makas ve her yönde olumsuz kayma kullanılır. Komisyon gidiş dönüş toplamıdır. Ayarlar yeni deney hazırlanınca uygulanır.</p></details></section>`)
 if(level>=30){
 put('<details class="card"><summary>Sabit kuralı yeni bir dönemde dene</summary><p>Önce Sınavı hazırla ile kural kaydını indir. Sonra o dosyayı ve daha ileri tarihli, aynı süreli UTC mumlarını burada seç. Kuralı değiştirmeden test eder.</p><div class="line form"><label>Kural JSON<input id="locked3" type="file" accept=".json"></label><label>İleri UTC CSV<input type="file" id="fresh3" accept=".csv"></label>'+btn('check3','Kontrol et')+'</div><div id="checkOut3"></div></details>')
 click('check3',checkLocked)
 for(const id of ['locked3','fresh3'])$(id).onchange=()=>html('checkOut3','')
 }
 put('<section id="lab3" class="stack"></section>')
 $('source3').value=source
 click('full3',async()=>{
 const button=$('full3'),panel=$('fastInfo3'),seq=++epoch
 off()
 button.disabled=true
 panel.textContent='Dört yıllık arşiv açılıyor…'
 try{
 const a=await trainData()
 if(seq!==epoch||button!==$('full3'))return
 data=a;source='train';step=300;$('source3').value=source;$('upload3').hidden=true
 range()
 for(const k of ['cash','spread','fee','slip'])$(k+'3').value=C.defaults[k]
 if($('adapt3'))$('adapt3').value='yes'
 if($('rule3'))$('rule3').value='0'
 start(false)
 const run=sim,token=epoch
 while(run.i<end){
 if(sim!==run||token!==epoch||button!==$('full3'))return
 const target=Math.min(end,run.i+15000)
 while(run.i<target)run.push(a[run.i])
 panel.textContent='İşleniyor · '+fmt(run.i)+' / '+fmt(end)+' mum · '+run.book.rows.length+' kapanış'
 $('bar3').value=run.i
 await new Promise(resolve=>setTimeout(resolve,20))
 }
 if(sim===run&&token===epoch&&button===$('full3'))paint()
 }catch(e){panel.textContent='Arşiv açılamadı. Güncel Edge veya Chrome ile tekrar dene. '+e.message}
 finally{button.disabled=false}
 })
 $('source3').onchange=safe(async()=>{
 const seq=++epoch
 off();txt('fastInfo3','');source=$('source3').value;data=null;sim=null;design=null;step=300;html('lab3','')
 $('csv3').value='';$('upload3').hidden=source!=='file'
 range()
 if(source==='file')return
 txt('meta3','Arşiv okunuyor…')
 const a=source==='train'?await trainData():sample8.bars
 if(seq!==epoch)return
 data=a;range()
 })
 $('upload3').hidden=source!=='file'
 $('csv3').onchange=safe(async e=>{
 const f=e.target.files[0];if(!f)return
 const seq=++epoch;off();sim=null;design=null;data=null;html('lab3','');range()
 need(f.size<64000000,'Dosya 64 MB sınırını aşıyor.')
 const u=loadCSV(await f.text())
 if(seq!==epoch)return
 data=u.rows;step=sec[u.tf];range()
 })
 click('example3',()=>{
 source='utc';data=sample8.bars;step=300;$('source3').value='utc';$('upload3').hidden=true
 range();$('date3').value=$('to3').value='2026-01-14'
 if($('rule3'))$('rule3').value='0'
 start(false);advance(Infinity,true);$('time3').scrollIntoView({block:'center'})
 })
 click('run3',()=>start(false))
 if(level>=29)click('blind3',()=>start(true))
 range()
 if(cfg){
 for(const k of ['cash','spread','fee','slip'])$(k+'3').value=cfg[k]
 if(level>=26)$('adapt3').value=cfg.adapt?'yes':'no'
 if(level>=28)$('rule3').value=cfg.id
 }
 if(sim||design){$('date3').value=iso(data[first][0]).slice(0,10);$('to3').value=iso(data[end-1][0]).slice(0,10)}
 if(design)showDesign()
 else if(sim){shell();paint()}
 else if(data){start(false)}
 }
 put(card('Hata analizi · '+(live?'Sanal cüzdan':'Önceki arşiv'),'<p>Önceki kayıtları ayrı incele. Bu bölüm deneye veri eklemez.</p>'+btn('review3','Kapanışları incele')+'<div class="space" id="old3"></div>'))
 click('review3',oldReport)
 if(level===22)oldReport().catch(e=>toast(e.message))
}
function range(){
 const yes=!!data
 $('run3').disabled=!yes
 if($('blind3'))$('blind3').disabled=!yes
 if(!yes){txt('meta3','Bir veri kaynağı seç.');return}
 const d=t=>iso(t).slice(0,10)
 const low=d(data[0][0]),high=d(data.at(-1)[0])
 for(let k of ['date3','to3']){
 const el=$(k);el.min=low;el.max=high;el.value=k==='date3'?low:high
 }
 txt('meta3',fmt(data.length)+' adet M'+step/60+' · '+(source==='train'?'Saat dilimi belirsiz. Seans ve haber analizi kapalı. 10–19 filtresi kaynak saatinde.':'Saatler UTC. Giriş penceresi hafta içi Türkiye saatiyle 10.00–19.00.')+' Bir gün için iki tarihi aynı seç.')
}
function start(blind){
 off()
 txt('fastInfo3','')
 need(data,'Önce veri yükle.')
 let lo=$('date3').valueAsNumber/1000,hi=$('to3').valueAsNumber/1000+86400
 const i=data.findIndex(x=>x[0]>=lo),j=data.findIndex(x=>x[0]>=hi),last=j<0?data.length:j
 need(finite(lo)&&finite(hi)&&lo<hi&&i>=0&&last>i,'İstenen aralıkta mum yok.')
 const c=C.config({cash:number($('cash3').value),spread:number($('spread3').value),slip:number($('slip3').value),fee:number($('fee3').value),adapt:$('adapt3')?.value==='yes',id:+($('rule3')?.value||0)})
 need(c.id!==7||step===60,'M1 teyidi için dakika verisi gerekli.')
 if(blind)need(last-i>=7*86400/step&&c.fee<=250&&c.slip<=2.5&&c.spread<=2.5,'Sınav için en az 7 tam gün kadar mum ve iki katına çıkarılabilir maliyetler gerekli.')
 cfg=c;runSource=source;first=i;end=last;view='review';sim=design=results=null;epoch++
 if(blind){
 series=data.slice(i,last)
 design=C.race(series,step,cfg,source==='train',true)
 showDesign();return
 }
 sim=new C.Replay(step,cfg,source==='train',data[i][0])
 sim.i=Math.max(0,i-86400*7/step)
 while(sim.i<i)sim.push(data[sim.i])
 shell();paint()
}
function shell(){
 const views=[['review','Tanı'],['trail','Kararlar']]
 if(level>=24)views.push(['regime','Piyasa türü'])
 if(level>=25)views.push(['event','Seans ve haber'])
 if(level>=26)views.push(['learn','Hafıza'])
 if(level>=27)views.push(['what','Alternatifler'])
 if(level>=28)views.push(['race','Stratejiler'])
 if(level>=30)views.push(['report','Deney dosyası'])
 html('lab3',`<section class="card"><div class="line apart"><h2 id="time3"></h2><span class="hint" id="progress3"></span></div>
 <progress id="bar3" max="${end-first}" value="0"></progress>
 <div class="line controls3">${btn('go3','Oynat','cta')}<select id="speed3" aria-label="Oynatma hızı"><option value="1">1 mum</option><option value="12">12 mum</option><option value="288" selected>288 mum</option><option value="7200">7.200 mum</option></select>${btn('one3','+1 mum')}${btn('next3','Sonraki yapı')}${btn('finish3','Sona git')}${btn('again3','Başa dön')}</div>
 <p class="hint space">${stamp(data[first][0])} – ${stamp(data[end-1][0]+step)} · ${clock()} · ${C.names[cfg.id]} · ${cfg.adapt?'Kademeli':'Sabit'} · Her adımda yalnız kapanmış mumlar görünür.</p>
 <canvas id="chart3" class="chart" aria-label="Şu ana kadar görülen mumlar"></canvas><div id="chart3Info" class="hint"></div>
 <div class="space" id="frames3"></div><div id="decision3" class="space"></div></section>
 <div id="kpis3" class="cards"></div>
 <section class="card"><div class="line sub3">${views.map(([id,n])=>btn('view3'+id,n)).join('')}</div><div id="analysis3" class="space"></div></section>`)
 for(const [id] of views)click('view3'+id,()=>{off();view=id;detail()})
 click('go3',()=>{
 if(timer){off();return}
 if(sim.i===end)return
 view='trail';txt('go3','Durdur')
 timer=setInterval(()=>advance(+$('speed3').value),260)
 })
 click('one3',()=>{off();advance(1)})
 click('next3',()=>{off();advance(Infinity,true)})
 click('finish3',()=>{off();advance(Infinity)})
 click('again3',()=>start(false))
}
function advance(count,next=false){
 if($('full3')?.disabled){epoch++;txt('fastInfo3','')}
 const n=sim.book.trail.length
 while(sim.i<end&&count-->0){
 sim.push(data[sim.i])
 if(next&&sim.book.trail.length>n)break
 }
 if(sim.i>=end)off()
 paint()
}
function paint(){
 const b=sim.book,p=b.pos,f=sim.frames,s=C.summary(b.rows,cfg.cash),stamp3=sim.i>first?stamp(f.last):'Başlangıç'
 const done=sim.i===end
 txt('time3',(done?'Deney tamamlandı · ':'')+stamp3+' · '+clock())
 if(done){
 html('fastInfo3','<strong>Deney tamamlandı</strong> · '+fmt(end-first)+' mum · '+s.n+' kapanış · Net '+money(s.net)+' · Bakiye '+money(b.cash)+'<p class="hint">Seçtiğin tarih aralığı bitti. Bu deney yeni fiyat beklemez. Yeni bir tarih aralığı hazırlayabilir veya sonuçları indirebilirsin.</p>'+btn('quickOut3','Kapanışları indir')+(level>=30?' '+btn('quickJSON3','Deney dosyasını indir'):''))
 click('quickOut3',()=>csv('kapanis',b.rows.map(x=>({...x,diagnosis:C.diagnosis(x)}))))
 if(level>=30)click('quickJSON3',()=>{view='report';detail();$('export3').click()})
 }else if(!$('full3').disabled)txt('fastInfo3','Hazır · Oynat ile ilerle veya Sona git ile bütün mumları işle.')
 
 txt('progress3',fmt(sim.i-first)+' / '+fmt(end-first)+' mum')
 $('bar3').value=sim.i-first
 for(const id of ['go3','one3','next3','finish3'])$(id).disabled=sim.i>=end
 $('chart3').hidden=!sim.i
 if(sim.i)chart(data.slice(Math.max(0,sim.i-260),sim.i),'chart3',step,clock())
 else{const can=$('chart3');can.width=can.width;txt('chart3Info','Oynat ile başla veya Sonraki yapı ile ilk karara git. Ardından +1 mum ile işlemi adım adım izle.')}
 const arrows=d=>d==null?'—':d>0?'↑':d<0?'↓':'→'
 html('frames3','<div class="line">'+[['M1',f.minute],...f.frames.map((v,i)=>[['M5','M15','H1','H4'][i],v.bars.at(-1)]),['D1',f.daily[0]]].map(([n,r])=>'<span class="tag3">'+n+' '+arrows(r?Math.sign((n==='D1'?r[2]:r.at(-1))-r[1]):null)+'</span>').join('')+'</div><p class="hint">Son kapalı mumun yönü · D1 önceki gözlenen gün · — veri yok. M1 yalnız gerçek M1 dosyasında görünür.</p>')
 const last=b.trail.at(-1)
 txt('decision3',done&&!p?'Deney bitti · Açık işlem yok. '+(b.rows.length?'Son çıkış · '+b.rows.at(-1).reason+' · '+money(b.rows.at(-1).net):'Uygun giriş oluşmadı.'):p?dir(p.d)+' açık · Giriş '+fmt(p.entry,2)+' · Stop '+fmt(p.sl,2)+' · Hedef '+fmt(p.tp,2)+' · '+p.oz+' ons':last?'Son yapı · '+stamp(last.t)+' · '+family(last.k)+' · '+last.reason:'Bekle · '+fmt(b.checks)+' uygun kapanış incelendi. '+(sim.i===end?'Deney bitti.':'Yeni yapı bekleniyor.'))
 html('kpis3',box('BAKİYE',money(b.cash),money(cfg.cash)+' ile başladı')+box('NET SONUÇ',money(s.net),'Açık işlem hariç',s.net<0?'down':'up')+box('KAPANIŞ',fmt(s.n),s.wins+' pozitif · '+s.bad+' kesintili')+box('EN BÜYÜK DÜŞÜŞ','%'+fmt(s.drop*100,2),'Kapanışlar üzerinden'))
 detail()
}

function metrics(a,key){
 return table(['Grup','Kapanış','Net USD','Ort. net R','Kâr faktörü'],C.group(a,key).map(g=>[g.label,g.n,fmt(g.net,2),fmt(g.r,3),fmt(g.pf,2)]))
}
function eventView(a,rows){
 if(runSource==='train')return '<p>Saat dilimi doğrulanmamış. UTC arşivini veya UTC dosyasını seç.</p>'
 const n=3600/step,idx=new Map(a.map((x,i)=>[x[0],i]))
 const opens=regions.map(()=>[])
 for(let j=n;j+n<=a.length;j++){
 const t=a[j][0]
 if(t%1800)continue
 for(const [k,r] of regions.entries()){
 const [day,m]=local(t,k)
 if(m===r[2]&&day!=='Sun'&&day!=='Sat'){
 let w=windowAt(a,j,n,step);if(w)opens[k].push(w)
 }
 }
 }
 const found=new Map()
 for(const [t,label] of news){
 const j=idx.get(t)
 if(j==null)continue
 const w=windowAt(a,j,n,step)
 if(!w)continue
 if(!found.has(label))found.set(label,[])
 found.get(label).push(w)
 }
 const sessionLabel=x=>regions.filter((r,k)=>session(x.t,k)).map(r=>r[0]).join(' + ')||'Diğer'
 return '<h3>Açılış ve olay saatinin iki yanında 60 dakika</h3><p>Yalnızca tamamlanmış ve boşluksuz pencereler. Yerel saat ve yaz saati hesaba katılır. Resmî tatil ve erken kapanış filtresi yoktur.</p>'+
 table(winHeads,[...regions.map(([n],i)=>winRow(n,opens[i])),...[...found].map(([n,l])=>winRow(n,l))])+
 '<p class="hint">Δ fiyat değişimi, aralık yüksek ile düşük arasındaki farktır. Tick fiyat güncelleme sayısıdır. Gömülü OHLC’de hacim yoktur. Karşılaştırma nedensellik göstermez.</p>'+
 '<p>Fed’in dört 2026 kararı yüklü. Görünen tamamlanmış olay sayısı '+[...found.values()].reduce((s,a)=>s+a.length,0)+'. Yeni dosya bunlara eklenir.</p><label>Olay CSV · utc,event<input type="file" id="event3" accept=".csv"></label>'+
 '<div class="space"><h3>Karar saati ve kapanışlar</h3>'+metrics(rows,sessionLabel)+'</div>'
}
function detail(){
 const b=sim.book,rows=b.rows,area=s=>html('analysis3',s)
 for(const el of document.querySelectorAll('.sub3 button'))el.classList.toggle('active',el.id==='view3'+view)
 if(view==='review'){
 area(btn('save3','Kapanış CSV')+diagnostics(rows))
 click('save3',()=>csv('kapanis',rows.map(x=>({...x,diagnosis:C.diagnosis(x)}))))
 }else if(view==='trail'){
 area(btn('trail3','Kararları indir')+'<p class="space">Sinyal kapalı mumdan üretilir. Pozisyonun açılabilmesi için bir sonraki mumun açılışı gerekir.</p>'+
 table(['Karar','Yön','Yapı','Durum','Ons'],b.trail.slice(-30).reverse().map(x=>[stamp(x.t),dir(x.d),family(x.k),x.reason,x.oz||'—'])))
 click('trail3',()=>csv('kararlar',b.trail.map(x=>({t:x.t,d:x.d,k:x.k,reason:x.reason,oz:x.oz,factor:x.factor}))))
 }else if(view==='regime'){
 area('<h3>Karar anındaki piyasa</h3><p>Son dört M15 aralığı önceki ortalamanın 1,5 katını aşarsa yüksek oynaklık. Diğer durumda 10 mumun net hareketi toplam aralığın %32’sine ulaşıyorsa trend, altında yatay.</p>'+metrics(rows,x=>x.regime)+metrics(rows,x=>x.daily==null?'Günlük veri yok':x.daily===x.d?'D1 aynı yön':'D1 farklı yön'))
 }else if(view==='event'){
 area(eventView(data.slice(first,sim.i),rows))
 if($('event3'))$('event3').onchange=safe(async e=>{
 const f=e.target.files[0];if(!f)return
 need(f.size<1000000,'Dosya 1 MB sınırını aşıyor.')
 const custom=readEvents(await f.text())
 news=[...new Map([...fed,...custom].map(x=>[x.join('|'),x])).values()]
 detail()
 })
 }else if(view==='learn'){
 const original=C.drive(data,step,{...cfg,adapt:false},runSource==='train',first,sim.i)
 area('<h3>Her yapı ve piyasa türü için son 30 sonuç</h3><p>En az 12 geçerli sonuçtan sonra ortalama net R negatifse kademeli mod bir sonraki riski yarıya indirir. Yalnız kapanmış, kesintisiz işlemler kullanılır. Net R, sonucun planlanan riske oranıdır.</p>'+
 table(['Yapı','Piyasa','Adet','Ort. R','Risk çarpanı'],Object.keys(b.memory).map(k=>{let [id,g]=k.split('|'),m=C.learn(b.memory,{k:id,regime:g});return [family(+id),g,m.n,fmt(m.avg,3),cfg.adapt?fmt(m.factor,1):'1,0']}))+
 '<p class="space">Riskin azaltıldığı kapanışlar '+rows.filter(x=>x.learn<1).length+' · Seçili deney '+money(b.cash-cfg.cash)+' · Aynı akışta sabit risk '+money(original.cash-cfg.cash)+'.</p>')
 }else if(view==='what'){
 const visible=data.slice(first,sim.i)
 const compare=rows.filter(x=>x.eligible).map(x=>[stamp(x.t),...C.scenarios(visible,step,x,cfg).map(money)])
 area('<h3>Aynı kararda başka ne olabilirdi?</h3><p>Yalnızca kapanmış işlemler. Alternatiflerde miktar sabit, hedef stop mesafesinin iki katıdır. Geniş stop 1,5 kat mesafe kullanır ve riski artırır. Eksik veya henüz görülmemiş sonuçlar — ile gösterilir. Bu gözlemler öğrenmeye katılmaz.</p>'+table(['Karar','Seçilen','Bekle','Ters yön','15 dk geç','Geniş stop'],compare.reverse()))
 }else if(view==='race'){
 area('<h3>Kural karşılaştırması</h3><p>Her aday kendi bakiyesiyle yeniden oynar. Geçmişi incelemek için kullan. Aynı dönemden seçilen birinci, bağımsız başarı kanıtı değildir.</p>'+btn('comp3','Adayları çalıştır','cta')+'<div id="rank3"></div>')
 click('comp3',()=>{
 need(sim.i>first,'Önce birkaç mum ilerle.')
 const r=C.race(data.slice(first,sim.i),step,cfg,runSource==='train')
 html('rank3',rankTable(r,false))
 })
 }else if(view==='report'){
 const s=C.summary(rows,cfg.cash)
 area('<h3>Tek deney, ayrı kayıtlar</h3><p>Görülen verinin kimliği, maliyetler, kararlar, kapanışlar, açık işlem ve hafıza JSON dosyasında saklanır. Dosya canlı cüzdana uygulanmaz.</p>'+pair('Net maliyet',money(s.cost))+pair('Kâr faktörü',fmt(s.pf,2))+pair('İncelenen kapanışlar',fmt(b.checks))+pair('Yapı adedi',fmt(b.trail.length))+pair('Öğrenmeden ayrılan',s.bad)+'<div class="line space">'+btn('export3','Deney dosyasını indir','cta')+btn('audit3','Baştan doğrula')+'</div><p class="space" id="auditMsg3"></p>')
 click('export3',async()=>{
 const o={schema:'LAB3-RUN',source:runSource,step,cfg,first,count:sim.i,summary:s,orders:b.rows,decisions:b.trail,open:b.pos,memory:b.memory}
 o.sha256=await digest(data.slice(0,sim.i));download('Deney_3.json',JSON.stringify(o,null,2))
 })
 click('audit3',()=>{
 const y=C.drive(data,step,cfg,runSource==='train',first,sim.i)
 const sig=z=>JSON.stringify([z.trail,z.rows,z.cash,z.pos,z.memory])
 txt('auditMsg3',sig(b)===sig(y)?'Doğrulandı. Kararlar, bakiye, işlemler ve hafıza aynı.':'Eşleşmedi. Sonucu kullanma.')
 })
 }
}
function rankTable(r,split){
 return table(['Kural','Eğitim n','Eğitim $',...(split?['Doğrulama n','Doğrulama $']:[]),'Kâr faktörü','Düşüş','Durum'],r.ranked.map(z=>[C.names[z.id],z.fit.n,fmt(z.fit.net,2),...(split?[z.check.n,fmt(z.check.net,2)]:[]),fmt(z.check.pf,2),pct(z.check.drop*100),z.score==null?'Az örnek':z.id===r.pick?'Seçildi':'Aday']))
}
async function digest(value){
 const a=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify(value)))
 return Array.from(new Uint8Array(a),x=>x.toString(16).padStart(2,'0')).join('')
}
function examTable(out){
 return table(['Koşul','Adet','Net USD','Ort. R','Kâr faktörü','Düşüş','Açık'],out.map(z=>[z.mult===1?'Standart':'2 kat maliyet',z.n,fmt(z.net,2),fmt(z.r,3),fmt(z.pf,2),pct(z.drop*100),z.open?'Evet':'Hayır']))
}
function showDesign(){
 const d=design,pick=d.ranked.find(x=>x.id===d.pick)
 const status=d.low?'Aday seçimi için yeterli örnek yok. V8 temel yalnız karşılaştırma amacıyla sabitlendi.':'Seçim doğrulama döneminin net USD sonucuna göre yapıldı.'
 const key=[runSource,step,series[d.until][0],series.at(-1)[0]].join('-')
 let seen=used.has(key)
 try{seen=seen||!!localStorage.getItem('lab3:'+key)}catch{}
 html('lab3',card('Kronolojik seçim',`<p>İlk %60 eğitim, sonraki %20 doğrulama, son %20 sınav. Eğitimde en az 12, doğrulamada 5 kapanış aranır. Eğitim hafızası dondurulur. Sınırda açık işlemler sonuçlara girmez.</p>
 <div class="line">${[0,d.mid,d.until].map((n,i)=>'<span class="tag3">'+['Eğitim','Doğrulama','Sınav'][i]+' · '+stamp(series[n][0])+'</span>').join('')}</div>${rankTable(d,true)}
 <p class="space">${status} Sınırda açık işlemler (seçili kural) · ${pick.open.map(x=>x?'1':'0').join(' / ')}.</p>`)+
 card('Sabit kural · '+C.names[d.pick],'<p>Bu arşivler daha önce incelendi. Ayırma yöntemi kronolojik bir kontrol sağlar. Gerçek bir ileri sınav için daha sonra gelen ayrı bir UTC dosyası kullan.</p>'+
 (seen?'<p class="gold">Bu aralık daha önce açıldı. Tekrar sonuçlarını yeni kanıt sayma.</p>':'')+
 '<div class="line">'+btn('exam3','Son %20’yi aç','cta')+(level>=30?btn('seal3','Kural kaydını indir'):'')+'</div><div id="examOut3"></div>')+
 (level>=30?card('Yeni dönem kontrolü','<p>Seçilen kural ve eğitim hafızası sabit kalır. Yalnız seçili serinin bitişinden sonraki XAUUSD verisi kabul edilir. Yeni serinin başında üst süreler yeniden birikir. Dosyanın daha önce görülmediğini yazılım doğrulayamaz.</p><label>Ayrı UTC CSV<input id="forward3" type="file" accept=".csv"></label><div id="later3"></div>'):''))
 function show(){
 $('exam3').disabled=true
 const z=results[0]
 html('examOut3',examTable(results)+'<p class="space">'+(z.n<300?'300 kapanış eşiğine ulaşılmadı. ':'')+(z.net<=0?'Standart koşulda net kazanç yok. ':'')+'Bu ekran hiçbir hesapta emir yetkisi açmaz.</p>'+btn('outExam3','Sınav sonuçlarını indir'))
 click('outExam3',()=>download('Sinav.json',JSON.stringify({source:runSource,cfg,design,results,step,cutoff:series[d.until][0]},null,2)))
 }
 if(results)show()
 click('exam3',()=>{
 if(results)return
 results=C.exam(series,step,cfg,runSource==='train',d)
 used.add(key);try{localStorage.setItem('lab3:'+key,'yes')}catch{}
 show()
 })
 if(level>=30){
 click('seal3',async()=>{
 const record={schema:'LAB3-FROZEN',source:runSource,step,cfg:{...cfg,id:d.pick},memory:pick.memory,fitUntil:series[d.mid][0],checkUntil:series[d.until][0],after:series.at(-1)[0]+step}
 record.sha256=await digest(record)
 download('Sabit_kural.json',JSON.stringify(record,null,2))
 })
 $('forward3').onchange=safe(async e=>{
 const file=e.target.files[0];if(!file)return
 const seq=epoch
 html('later3','')
 need(file.size<64000000,'Dosya çok büyük.')
 const q=loadCSV(await file.text())
 if(epoch!==seq)return
 need(sec[q.tf]===step&&q.rows[0][0]>=series.at(-1)[0]+step,'Sınav dosyası daha yeni ve aynı mum süresinde olmalı.')
 need(runSource!=='train'||q.rows[0][0]>=series.at(-1)[0]+86400,'Saat belirsiz. En az bir gün boşluk bırak.')
 const z=C.exam(q.rows,step,cfg,false,{...d,until:0})
 html('later3',examTable(z)+btn('laterOut3','Yeni dönem raporu'))
 click('laterOut3',()=>download('Yeni_donem.json',JSON.stringify({z,step,from:q.rows[0][0],to:q.rows.at(-1)[0],rule:d.pick,cfg},null,2)))
 })
 }
}
nav(level===22?'Hata analizi':'Tarihsel eğitim','XAUUSD    /    ARAŞTIRMA',level===22?'Kapanış incelemesi':'Tarihsel eğitim','M3 12a9 9 0 1 0 3-6L3 9m0-6v6h6m3-2v6l4 2',mount,leave)
return {start,advance,get sim(){return sim},get results(){return results},get design(){return design},get data(){return data}}
})()

