extra.push(['Piyasa',r=>info('Seçici yalnız önceki kapanışlara bakar. Aynı piyasa türünde en az 5 örnek ve pozitif net beklenti arar. Şokta ve belirsizlikte bekler.')+
 '<div class="nCols"><div><h3>Gözlenen durumlar</h3>'+grid(r.regimes)+'</div><div><h3>Seçicinin ret nedenleri</h3>'+grid(r.books.SECICI.reject)+'</div></div>'+
 table(['Durum','Kural','Kapanış','Net USD','Ort. R','En uzun kayıp serisi'],r.selection.map(x=>[x.regime,label(x.name),x.n,fmt(x.net_usd,2),fmt(x.mean_r,3),x.worst])),r=>!!r.selection])
