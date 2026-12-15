function historyStatus(x){
 if(!$('progress')||S.cut!=null)return
 $('held').hidden=!x.held
 const h=x.history
 txt('progress',!h?.total?'Henüz geçmiş isteği yok.':h.done+' / '+h.total+' parça · '+fmt(h.added)+' yeni kayıt · '+h.empty+' boş · '+h.failed+' hata · '+h.rejected+' geçersiz')
 $('request').disabled=S.stopped||!!h?.total&&h.done<h.total
 html('audit',table(['Araç','Süre','Başlangıç UTC','Bitiş UTC','Alınan','Eklenen','Ret','İlk kayıt','Son kayıt'],(x.checks||[]).map(([s,f,b,e,r,w,d,lo,hi])=>[s,f,stamp(b),stamp(e),r,w,d,stamp(lo),stamp(hi)])))
}
onStatus.push(historyStatus)
nav('Veri kalitesi','ARŞİV VE DENETİM','Geçmiş veriler','M4 3h16v5H4z M6 8v13h12V8 M10 12h4',a=>{
 const skip=gaps(a,sec[S.tf])
 put('<div class="cards">'+box('GÖRÜNEN MUM',fmt(a.length),S.mode==='live'&&S.cut==null?'Toplam '+fmt(S.meta.total):'Seçili veri')+box('ZAMAN ATLAMASI',fmt(skip.length),'Seans araları dahil',skip.length?'gold':'up')+box('AYNI CSV SATIRI',fmt(S.meta.dup),'Kopyalar ayıklandı')+box('SIRASIZ SATIR',fmt(S.meta.reverse),'CSV girişinde')+'</div>')
 if(live&&S.cut==null) {
 put(card('MT5’ten geçmiş getir',`<p>İki araç birlikte alınır. Önceden kayıtlı veriler korunur. Saat farkı varsa önceki haftaların verileri ham olarak ayrılır. Terminalin sunduğu geçmiş sınırlı olabilir.</p>
 <div class="line"><select id="days" aria-label="Geçmiş süresi"><option value="7">7 gün</option><option value="1">1 gün</option><option value="30">30 gün</option><option value="90">90 gün</option><option value="365">365 gün</option><option value="tick">24 saat • tick</option></select>${btn('request','Aktarımı başlat','cta')}</div><p id="progress"></p>
 <div class="notice" id="held" hidden>Önceki haftalarda MT5 saat farkı değişmiş olabilir. Doğrulanamayan kayıtlar ayrı tutulur. Bu iki dosyada saatler ham MT5 zamanıdır. Seçili sembol ve mum süresi kullanılır.<div class="line space">${btn('rawbars','Ham mumları indir')}${btn('rawticks','Ham tickleri indir')}</div></div>
 <details><summary>Son 25 aktarımı denetle</summary><div id="audit"></div></details>
 <hr><h3>Kayıtlı mumları tarih aralığıyla aç</h3>
 <div class="line form"><label>İlk gün · UTC<input type="date" id="from"></label><label>Son gün · UTC<input type="date" id="until"></label>${btn('filter','Aralığı aç')}${btn('clear','Son veriye dön')}</div>
 <p>Grafik en son 50.000 mumu gösterir. Tüm kayıtlar Kayıt sekmesinde indirilebilir.</p>`))
 for(const [id,name] of [['rawbars','raw-bars.csv'],['rawticks','raw-ticks.csv']])click(id,()=>{need(!S.stopped,'Önce kaydı başlat.');location.href=endpoint(name)})
 click('request',async()=>{let d=$('days').value;await api('history?days='+(d==='tick'?'1&ticks=1':d),true);await poll();toast('Aktarım başladı. Bitince Yenile düğmesini kullan.')})
 click('filter',()=>{const u=$('from').valueAsNumber/1000,v=$('until').valueAsNumber/1000+86400;need(u<v,'İki geçerli tarih seç.');return loadLive(S.sym,S.tf,'&from='+u+'&until='+v)})
 click('clear',()=>loadLive(S.sym,S.tf))
 }else if(!live)put('<div class="notice">Bu sayfa açık arşivi denetler. Geçmiş indirmek için MT5_BASLAT.cmd ile başlat.</div>')
 put(card('Aralık denetimi','<p>İki açılış arasındaki süre beklenenden farklı. Hafta sonları ve seans kapanışları da listelenir. Eksik fiyatlar üretilmez.</p>'+
 (skip.length?btn('gapCsv','Tüm atlamaları indir')+table(['Önceki UTC','Sonraki UTC','Geçen dakika','Beklenen dakika'],skip.slice(-100).reverse().map(([b,e,d])=>[stamp(b),stamp(e),fmt(d/60,1),sec[S.tf]/60])):'<div class="hint">'+(a.length>1?'İç aralıklarda atlama yok.':'Yeterli veri yok.')+'</div>')))
 if(skip.length)click('gapCsv',()=>download('araliklar.csv',['before_utc,after_utc,seconds',...skip.map(r=>r.join(','))].join('\n')))
})
