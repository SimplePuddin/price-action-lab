extra.push(['Seans ve haber',r=>{
 const c=r.context
 return info(c.scope+' · '+(c.news?c.news+' takvim olayı':'Haber etkisi ölçülmedi')+' · '+c.holidays+' tatil kaydı')+
 '<p>Seanslar yerel borsa saatlerini izler. XAUUSD işlem saatleri farklı olabilir. Tatil ve erken kapanışlar otomatik alınmaz. Kontrol, aynı UTC saatinin önceki dört haftadaki uygun günleridir. Aynı açılışı da içerebilir. Nedensellik göstermez.</p>'+
 table(['Pencere','30 dk','N','Fiyat %','Aralık %','Ort. TR $','Makas $','Tick','Gerçek hacim','Makas/TR %'],c.groups.flatMap(g=>['before','after','control'].map((k,i)=>[g.name,['Önce','Sonra','Kontrol'][i],i===2?g.control_n:g.n,...['move','span','atr','spread','ticks','volume','friction'].map(x=>fmt(g[k][x],x==='ticks'?0:3))])))+
 '<p>TR, mumun gerçek fiyat aralığıdır. Likidite göstergesi makasın ortalama aralığa oranıdır. Varsayılan makas kullanılıyorsa bu bir senaryodur. Çizgi, gözlenmeyen veriyi gösterir.</p><h3>Aynı anda açık borsalar · M5 adedi</h3>'+grid(c.overlap)
},r=>!!r.context])
