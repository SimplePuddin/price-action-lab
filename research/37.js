extra.push(['Yarış',r=>{
 const c=r.race
 return info('Dört ayrı başlangıç bakiyesi · '+c.all_count+' kapanış · '+c.unique+' farklı giriş anı · '+c.shared+' ortak giriş. Ortak sinyaller ayrı kanıt sayılmaz.')+
 table(['Gölge','Tümü USD','Tümü R','Aynı anda açılan','Ortak USD','Ortak R'],c.groups.map(x=>[label(x.name),fmt(x.all.net_usd,2),fmt(x.all.total_r,2),x.matched.n,fmt(x.matched.net_usd,2),fmt(x.matched.total_r,2)]))+
 '<p>Aynı dönemdeki bütün kapanışlar ve dört stratejinin aynı anda açtığı pozisyonlar ayrı gösterilir. Bu tarihsel yarış, sürekli gölge taramasından bağımsızdır.</p>'
},r=>!!r.race])
let lastScan=''
extraDraw.live=v=>{
 let node=$('nScan')
 if(!node||node.contains(document.activeElement)&&document.activeElement.tagName==='INPUT')return
 let s=v.scan,key=JSON.stringify([s?{...s,last:Math.trunc(s.last/60000)}:null,v.connection])
 if(node.innerHTML&&key===lastScan)return
 lastScan=key
 if(!s){
  html('nScan','<div class="nTop"><div><small>DEMO VERİSİ &nbsp; / &nbsp; KAPALI</small><h2>BEKLE · '+(REV>=40?'Doğrulama bekliyor':'Gölge yarışı')+'</h2></div>'+btn('nConnect',v.connection==='Bağlanıyor'?'Bağlanıyor…':'Demo fiyatlarını bağla')+'</div><p class="nSub">'+esc(v.connection||'Fiyat akışı kapalı. Aşağıdaki geçmiş deneyi hemen çalıştırabilirsin.')+'</p><span class="hint">Windows x64 · İlk bağlantıda iki veri paketi indirilir. MT5’e emir gönderilmez.</span>')
  click('nConnect',async()=>{await req('connect',{});await status()});return
 }
 const cmd=async(op,name)=>{await req('scan',{op,name});lastScan='';await status()}
 const title=s.issue?'Veri bekleniyor':s.enabled?'Tarama açık':'Duraklatıldı'
 const show=s.rows.map((x,i)=>'<tr><td>'+esc(label(x.name))+'</td><td>'+cash(x.balance)+'</td><td>'+x.n+'</td><td>%'+fmt(x.dd,2)+'</td><td>'+esc(x.pos?(x.pos.d===1?'LONG':'SHORT')+' · '+fmt(x.pos.entry,2)+(x.gap?' · Kesinti':''):x.last)+'</td><td>'+(x.name==='MAIN'?'İleri doğrulama':btn('nn'+i,x.paused?'Sürdür':'Beklet')+' '+btn('nx'+i,'Sıfırla'))+'</td></tr>').join('')
 const was=$('nLanes')?.open,quietOpen=$('nQuiet')?.open
 html('nScan','<div class="nTop"><div><small>'+esc(title)+' &nbsp; / &nbsp; MT5 • SALT OKUMA</small><h2>'+esc(s.action)+'</h2></div><div class="line">'+btn('nToggle',s.enabled?'Taramayı duraklat':'Gölgeleri başlat','cta')+btn('nStop','Güvenle kapat')+'</div></div><p>'+esc(s.issue||s.why)+'</p>'+
 '<div class="nMeter"><span>Son fiyat '+(s.last?dateTR(s.last/1000)+' TR':'bekleniyor')+' · Son kontrol '+(s.seen?dateTR(s.seen):'—')+' · Sıradaki '+dateTR(s.next)+' TR</span><span>'+fmt(s.checks)+' kontrol · '+fmt(s.hits)+' yapı</span></div>'+
 (extraDraw.proof?.(s)||'')+
 '<details id="nLanes" '+(was?'open':'')+'><summary>Dört gölge cüzdan ve karar günlüğü</summary><div class="table"><table><thead><tr><th>Hesap</th><th>Bakiye</th><th>Kapanış</th><th>Düşüş</th><th>Son durum</th><th>İşlemler</th></tr></thead><tbody>'+show+'</tbody></table></div>'+(extraDraw.compare?.(s)||'')+btn('nJournal','Sanal günlüğü indir')+'</details>')
 s.rows.forEach((x,i)=>{if(x.name==='MAIN')return;click('nn'+i,()=>cmd(x.paused?'resume':'hold',x.name));click('nx'+i,()=>{if(confirm('Geçmiş arşivlensin ve bu sanal hesap sıfırlansın mı?'))return cmd('reset',x.name)})})
 click('nToggle',()=>cmd(s.enabled?'pause':'start'))
 click('nStop',async()=>{if(confirm('Fiyat takibi ve çıkış izlemesi de duracak. Yerel hizmeti kapat?')){await api('stop',true);S.stopped=true;clearInterval(polling);html('nScan','Hizmet kapandı. Yeniden başlatmak için BASLA.cmd dosyasını aç.')}})
 click('nJournal',async()=>download('Golge.json',JSON.stringify(await req('journal'))))
 extraDraw.quiet?.();if(quietOpen&&$('nQuiet'))$('nQuiet').open=true
}
