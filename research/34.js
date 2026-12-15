extraDraw.exits=r=>!r.policies?'':'<h3>Baştan oynatma · V8 Tam</h3>'+
 info('İlk %60 bölümde en az 30 kapanışla pozitif toplam R ölçütü • '+r.policies.selected+'. Sınır '+stamp(r.policies.split/1000)+' UTC. Bu seçim yalnız keşif içindir.')+
 table(['Çıkış','N','Net $','1,5× $','2× $','Belirsiz mumlu','Lehte $','Son %40 $'],r.policies.choices.map(x=>[x.policy,x.cost[0].n,...x.cost.map(v=>fmt(v.net_usd,2)),x.ambiguous,fmt(x.favorable.net_usd,2),fmt(x.test.net_usd,2)]))+
 '<p>ATR_15 stopu 1,5 ATR uzağa taşır. TRAIL, 1R sonrası 1 ATR izler. Kısmi çıkışta tam ons kullanılır. Sabit giriş eşleştirmesi ile bağımsız oynatma farklı sonuç verebilir.</p>'
