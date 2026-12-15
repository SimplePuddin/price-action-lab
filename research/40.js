extraDraw.proof=s=>{
 const z=s.proof,m=s.rows.find(x=>x.name==='MAIN')
 return (s.last_price&&!s.issue?'<p>XAUUSD · Son Bid / Ask &nbsp; '+fmt(s.last_price[0],2)+' / '+fmt(s.last_price[1],2)+' USD · Makas '+fmt(s.last_price[1]-s.last_price[0],2)+' USD/ons</p>':'')+'<div class="nMain"><div><small>ANA SANAL CÜZDAN</small><strong>'+cash(m.balance)+'</strong><span>'+m.n+' kapanış · '+(m.pos?'Açık sanal işlem':'Pozisyon yok')+'</span></div><div><small>'+esc(z.frozen)+' &nbsp; / &nbsp; İLERİ DOĞRULAMA</small><p>'+esc(z.message)+'</p>'+
 '<span>Gölge retleri '+fmt(s.rejected)+' · '+esc(Object.entries(s.rejections).map(([k,n])=>k+' × '+n).join(' / ')||'Henüz ret yok')+'</span></div></div>'+
 '<div class="nProof">'+Object.entries(z.lanes).map(([n,v])=>'<div><b>'+esc(label(n))+'</b><progress max="1" value="'+Math.min(1,v.n/z.required[0],v.weeks/z.required[1],v.days/z.required[2])+'"></progress><span>'+v.n+' / '+z.required[0]+' kapanış · '+v.weeks+' / '+z.required[1]+' hafta · '+v.days+' / '+z.required[2]+' gün</span></div>').join('')+'</div>'+
 '<p>Bu sayılar asgari örnek koşullarıdır. Net beklenti, referansa katkı, düşüş ve maliyet testleri ayrıca geçilmelidir.</p>'+
 (s.decision&&!s.approval?btn('nEpoch','Yeni bağımsız dönem'):'')+
 '<details id="nQuiet"><summary>Sessiz saatler ve uyarılar</summary><div class="line nSetup"><label>Başlangıç TR<input type="number" min="0" max="23" id="nFrom" value="'+s.quiet[0]+'"></label><label>Bitiş TR<input type="number" min="0" max="23" id="nTo" value="'+s.quiet[1]+'"></label>'+btn('nQuietSave','Saatleri kaydet')+'</div><p>Yalnız ana sanal cüzdanda 80 puan ve üzerindeki girişler bildirilir. Puan bir olasılık değildir.</p>'+s.alerts.map(info).join('')+'</details>'
}
extraDraw.quiet=()=>{
 click('nQuietSave',async()=>{if(!['nFrom','nTo'].every(id=>$(id).value!==''&&$(id).checkValidity())){toast('0 ile 23 arasında saat gir.');return}await req('scan',{op:'quiet',start:+$('nFrom').value,end:+$('nTo').value});lastScan='';await status();toast('Sessiz saatler kaydedildi')})
 if($('nEpoch'))click('nEpoch',async()=>{if(confirm('Geçmiş korunarak yeni doğrulama dönemi başlatılsın mı?')){await req('scan',{op:'epoch'});await status()}})
}
extraDraw.compare=s=>{
 const c=s.comparison
 if(!c)return ''
 return '<h3>Ortak girişler</h3><p>Son ortak başlangıçtan sonra kesintisiz kapanan işlemler. '+fmt(c.unique)+' farklı giriş zamanı var. Dördünün de aynı anda girdiği '+fmt(c.shared)+' olay ayrı karşılaştırılıyor.</p>'+
 table(['Hesap','Geçerli kapanış','Net USD','Ortak net USD','Ortak net R'],c.groups.map(x=>[label(x.name),x.all.n,fmt(x.all.net_usd,2),x.matched.n?fmt(x.matched.net_usd,2):'—',x.matched.n?fmt(x.matched.total_r,2):'—']))
}
