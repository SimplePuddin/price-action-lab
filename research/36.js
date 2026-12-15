extra.push(['Model',r=>{
 const z=r.model
 return info(z.status+' · Etkin seçim: '+z.use)+grid({'Eğitim / doğrulama / sınav':z.counts.join(' / '),'Dışarıda':z.excluded,'Sınav başlangıcı':stamp(z.bounds[1])})+
 '<p>Başarı etiketi, sabit V8 çıkışlarıyla maliyet sonrası pozitif kapanıştır. Düşük Brier daha iyi olasılık tahminini gösterir. Model bu ekrandan etkinleşmez.</p>'+
 (!z.metrics?info('Eğitim, doğrulama ve sınav için sırasıyla en az 60, 25 ve 25 geçerli örnek gerekli.'):
 table(['Yöntem','Brier','Kalibrasyon hatası'],['base','rule','model'].map((k,i)=>[['Taban oranı','Trend kuralı','Lojistik model'][i],fmt(z.metrics[k].brier,4),fmt(z.metrics[k].ece,4)]))+
 table(['Sınav','Kapanış','Net R','Maliyet $','Net $'],[z.base,z.filtered,z.missed].map((x,i)=>[['V8 Tam','Model filtresi','Elenenlerin varsayımsal sonucu'][i],x.n,fmt(x.total_r,2),fmt(x.cost,2),fmt(x.net_usd,2)]))+
 info(z.calibrated?'Kalibrasyon eşiği geçildi. İleri doğrulama bekliyor.':'Kalibrasyon şartı sağlanmadı. Yüzde güven gösterilmiyor.')+
 '<h3>Son adaylar · keşif</h3>'+table(['Karar UTC','Pozitif kapanış tahmini','Beklenen net R'],z.points.slice(-15).reverse().map(x=>[stamp(x.t),x.confidence==null?'—':'%'+fmt(100*x.confidence,1),fmt(x.expected_r,3)])))
},r=>!!r.model])
