function guardianPanel(x){
 if(!$('mon'))return
 const age=v=>x.now&&v?fmt(Math.round(x.now-v))+' sn':'—'
 html('mon','<div class="cards">'+box('SON OKUMA',age(x.last),'Terminal yanıtı')+box('KAYIT DÖNGÜSÜ',age(x.beat),'Son yaşam işareti')+box('BOŞ DİSK',x.free==null?'—':fmt(x.free/1024**3,2)+' GB','256 MB altında durur')+box('UYARI',live?fmt(x.alerts?.length):'—','Aktif durumlar',x.alerts?.length?'gold':'')+'</div>')
 html('eventlog',x.events?.length?table(['Zaman UTC','Tür','Açıklama'],x.events.map(r=>[stamp(r[0]),r[1],r[2]])):'<p>Olay yok.</p>')
}
onStatus.push(guardianPanel)
nav('Sistem','BAĞLANTI VE UYARILAR','Sistem denetimi','M12 2 4 5v6q0 7 8 11 8-4 8-11V5z M8 12l3 3 5-6',()=>{
 put('<div id="mon"></div>'+card(live?'Kayıt gözetimi':'Çevrimdışı önizleme',`<p>Demo hesabı değişirse veri alımı engellenir. Son fiyat 120 saniye gecikirse, disk azalırsa, sistem uykudan dönerse veya okuyucu yanıt vermezse uyarı kaydedilir.</p>
 <p>Bağlantı arızalarında tekrar deneme sürer. Fiyat sessizliği tatil veya seans kapanışından kaynaklanabilir. Bu denetim kayıt hizmeti açıkken çalışır.</p>
 ${live?btn('testNotice','Bildirim dene','cta'):'<div class="notice">Windows bildirimleri ve kayıt denetimi için MT5_BASLAT.cmd dosyasını aç.</div>'}`)+card('Son 12 olay','<div id="eventlog"></div>'))
 if(live)click('testNotice',async()=>{await api('notice',true);toast('Yerel bildirim isteği gönderildi.')})
})
