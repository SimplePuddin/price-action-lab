let replayTimer=null,rate=1000,credit=0
function pauseReplay(){
 clearInterval(replayTimer);replayTimer=null
 if($('play'))txt('play','Oynat')
}
onChange.push(()=>{pauseReplay();credit=0})
function prefixAt(a,t,step){
 let i=0;while(i<a.length&&a[i][0]+step<=t)i++
 return i
}
function reveal(cursor,elapsed,speed,period,len,budget=0){
 const total=budget+elapsed*speed
 return {cursor:Math.min(len,cursor+Math.floor(total/period)),credit:total%period}
}
function replayPaint(){
 if(S.tab!==4||!$('play'))return
 const a=activeRows(),r=a.at(-1)
 txt('counter',fmt(a.length)+' / '+fmt(S.rows.length))
 $('cursor').value=a.length
 txt('cutTime',stamp(r[0]+sec[S.tf])+' UTC')
 txt('cutPrice',price(r[4]))
 txt('cutMode',S.cut==null?'Tüm kayıtlar açık':'Yalnızca görünen geçmiş')
 $('step').disabled=a.length===S.rows.length
 txt('play',replayTimer?'Duraklat':'Oynat')
 txt('foot',S.sym+' · '+S.tf+' · '+fmt(a.length)+' mum · Kesim '+stamp(r[0]+sec[S.tf])+' UTC')
 $('seek').value=stamp(r[0]+sec[S.tf]).replace(' ','T')
 if(LEVEL>=5)paintJournal()
 chart(a)
}
function goCut(n){
 pauseReplay();credit=0
 S.v8mark=null
 S.cut=Math.min(S.rows.length,Math.max(1,n));draw()
}
nav('Oynatma','ZAMAN KONTROLÜ','Piyasa tekrarı','M3 12a9 9 0 1 1 3 7 M3 5v7h7 M10 8l6 4-6 4z',a=>{
 const n=S.rows.length
 const initial=Math.min(n,Math.max(1,Math.min(100,Math.floor(n/4))))
 put(`<section class="card"><div class="line apart"><div><small id="cutMode"></small><div id="cutTime" class="value"></div></div><div><small>SON KAPANIŞ</small><div class="value up" id="cutPrice"></div></div></div>
 ${plot()}
 <input type="range" min="1" max="${n}" id="cursor" aria-label="Görünen mum sayısı">
 <div class="line apart"><div class="line">${btn('start','Başa dön')}${btn('play','Oynat','cta')}${btn('step','+1 mum')}<select id="speed" aria-label="Hız">${[1,10,100,1000].map(x=>'<option value="'+x+'">'+x+'×</option>').join('')}</select></div><b id="counter"></b></div>
 <p class="hint">Oynat, sondaysan ilk ${initial} mumla başlar. 1× hızda bir ${S.tf} mumu ${sec[S.tf]/60} dakika sürer. Veri olmayan süreler atlanır. Sekme değişince oynatma durur.</p></section>
 <div class="card"><h2>Tarihe git</h2><div class="line form"><label>Kesim saati · UTC<input type="datetime-local" id="seek" value="${stamp(a.at(-1)[0]+sec[S.tf]).replace(' ','T')}"></label>${btn('jump','Uygula')}${btn('full','Tam veriye dön')}${btn('prefix','Görünen CSV')}</div><p>Kesim anına kadar kapanmış mumlar görünür. Bu denetim bir araştırma alıştırmasıdır. Kaynağın tamamı tarayıcının belleğindedir.</p></div>`)
 $('speed').value=rate
 $('speed').onchange=()=>{rate=+$('speed').value}
 $('cursor').oninput=()=>{pauseReplay();credit=0;S.cut=+$('cursor').value;replayPaint()}
 $('cursor').onchange=()=>draw()
 click('start',()=>goCut(initial))
 click('step',()=>goCut(activeRows().length+1))
 click('jump',()=>{const i=prefixAt(S.rows,$('seek').valueAsNumber/1000,sec[S.tf]);need(i>0,'Bu tarih için kapanmış mum yok.');goCut(i)})
 click('full',()=>{pauseReplay();credit=0;S.cut=null;draw()})
 click('prefix',()=>download(S.sym+'_replay.csv',candleCSV(S.sym,S.tf,activeRows())))
 click('play',()=>{
 if(replayTimer)return pauseReplay()
 if(S.cut==null||S.cut>=n)goCut(initial)
 let prev=performance.now()
 replayTimer=setInterval(()=>{
 const now=performance.now(),elapsed=(now-prev)/1000;prev=now
 const next=reveal(S.cut,elapsed,rate,sec[S.tf],n,credit);credit=next.credit
 if(S.cut!==next.cursor){S.cut=next.cursor;replayPaint()}
 if(S.cut>=n){pauseReplay();draw()}
 },100)
 replayPaint()
 })
 replayPaint()
},pauseReplay)
document.addEventListener('visibilitychange',()=>{if(document.hidden)pauseReplay()})
