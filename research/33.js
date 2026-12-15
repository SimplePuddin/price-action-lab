extra.push(['Hafıza',r=>{
 const v=r.memory,rows=v.examples.filter(x=>x.nearest).reverse()
 return info('Seçici · hafıza kapalı '+cash(v.without.net_usd)+'  /  açık '+cash(v.with_memory.net_usd)+'  /  reddedilen '+v.excluded)+
 '<p>En yakın 12 kapanmış örnek arasından en az 5 benzer eşleşme aranır. Örnek azsa hafıza kararı değiştirmez.</p>'+
 (rows.length?'<h3>Son eşleşmenin geçmişi</h3>'+table(['UTC','Benzerlik','Uzaklık ↓','Net R'],rows[0].nearest.map(x=>[stamp(x.t),x.reason,fmt(x.distance,2),fmt(x.r,2)]))+
 '<h3>Eşleşmeler</h3>'+table(['Karar UTC','Örnek','Pozitif','Ort. R','En düşük R','En yüksek R'],rows.map(x=>[stamp(x.t),x.n,x.positive,fmt(x.mean,2),fmt(x.low,2),fmt(x.high,2)])):info('Yeterli örnek yok'))
},r=>!!r.memory])
