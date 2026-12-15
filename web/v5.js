function contiguous(a,i,j,step){
 if(i<0||j>=a.length||i>j)return false
 for(let k=i+1;k<=j;k++)if(a[k][0]-a[k-1][0]!==step)return false
 return true
}
function atr(a,i,step){
 if(!contiguous(a,i-14,i,step))return null
 let sum=0
 for(let j=i-13;j<=i;j++){
 const b=a[j],c=a[j-1][4];sum+=Math.max(b[2]-b[3],Math.abs(b[2]-c),Math.abs(b[3]-c))
 }
 return sum/14||null
}
function simulate(a,i,step,dir,hold,sl,tp,fee,wait=0){
 need([1,-1].includes(dir)&&Number.isInteger(hold)&&hold>0&&Number.isInteger(wait)&&wait>=0&&[sl,tp,fee].every(finite)&&sl>0&&tp>0&&fee>=0,'Deney parametreleri geçersiz.')
 const scale=atr(a,i,step)
 if(!scale)return {why:'14 aralık eksik veya hareketsiz'}
 const j=i+1+wait,last=i+hold
 if(j>last)return {why:'Bekleme ufku aşıyor'}
 if(last>=a.length)return {why:'Sonuç için daha fazla mum gerekli'}
 if(!contiguous(a,i,last,step))return {why:'Zaman boşluğu var'}
 const entry=a[j][1],risk=sl*scale,stop=entry-dir*risk,target=entry+dir*tp*risk
 if(Math.min(stop,target)<=0)return {why:'Seviye geçersiz'}
 function end(k,exit,why){
 const gross=dir*(exit-entry)
 return {entry,stop,target,exit,why,open:a[j][0],end:a[k][0]+step,net:gross-fee,r:(gross-fee)/risk,feeR:fee/risk}
 }
 for(let k=j;k<=last;k++){
 const [t,o,h,l]=a[k]
 if(dir*(o-stop)<=0)return end(k,o,'Stop • açılış')
 if(dir*(o-target)>=0)return end(k,target,'Hedef • açılış')
 const adverse=dir===1?l<=stop:h>=stop
 const take=dir===1?h>=target:l<=target
 if(adverse)return end(k,stop,take?'İkisi de • önce stop':'Stop')
 if(take)return end(k,target,'Hedef')
 }
 return end(last,a[last][4],'Süre sonu')
}
function lastValid(a,step,n){
 for(let i=a.length-n-1;i>=14;i--)if(contiguous(a,i-14,i+n,step)&&atr(a,i,step))return i
 return Math.max(0,a.length-n-1)
}
function choices(a,i,step,hold,sl,tp,fee){
 const run=(dir,w=0,stop=sl,goal=tp)=>simulate(a,i,step,dir,hold,stop,goal,fee,w)
 const delay=900/step
 const rows=[['LONG',run(1)],['SHORT',run(-1)],['BEKLE',{net:0,r:0,why:'İşlem yok'}]]
 for(const d of [1,-1]){
 const side=d===1?'LONG':'SHORT'
 if(Number.isInteger(delay)&&delay<hold)rows.push([side+' • 15 dk sonra',run(d,delay)])
 rows.push([side+' • geniş stop',run(d,0,sl*1.5,tp/1.5)],[side+' • uzak hedef',run(d,0,sl,tp*1.5)])
 }
 return rows
}
const fixedCost=()=>S.sym==='XAUUSD'?0.3:0.0001
const numeric=(id,label,v,min=0,step='any')=>'<label>'+label+'<input type="number" id="'+id+'" min="'+min+'" step="'+step+'" value="'+v+'"></label>'
function parameters(){
 const sl=number($('sl').value),tp=number($('tp').value),fee=number($('fee').value),hold=number($('hold').value)
 need(sl>0&&tp>0&&sl<=100&&tp<=100&&fee>=0&&Number.isInteger(hold)&&hold>0&&hold<=5000,'Stop ve hedef 0–100 arasında, maliyet sıfır veya üstü, ufuk 1–5000 tam mum olmalı.')
 return [hold,sl,tp,fee]
}
function paramUI(n){
 return numeric('hold','Ufuk • mum',n,1,1)+numeric('sl','Stop • ATR',1.5)+numeric('tp','Hedef • R',2)+numeric('fee','Toplam maliyet • fiyat',fixedCost())
}
function paramHelp(){return '<p class="hint">ATR son 14 gerçek aralığın ortalamasıdır. 1R başlangıç stop mesafesidir. Maliyet, alış-satış farkı, ücret ve kayma için gidiş-dönüş toplam fiyat varsayımıdır. Ölçülen makas otomatik eklenmez. Finansman dahil değildir.</p>'}
nav('Gölge deney','AYNI VERİ, FARKLI KARARLAR','Gölge işlem','M4 5h6v6H4z M14 13h6v6h-6z M14 5h6v4 M4 15v4h6',a=>{
 const step=sec[S.tf],linked=S.v8mark&&S.cut==null&&S.sym==='XAUUSD'&&S.tf==='M5',n=linked?24:Math.max(1,Math.round(14400/step))
 const i=linked?S.v8mark.index:lastValid(a,step,n)
 if(linked)put('<div class="notice">V8 • '+S.v8mark.label+' · '+stamp(S.v8mark.t)+' UTC. Başlangıç ayarları bu karar zamanı ve iki saatlik ufuktur. Laboratuvarın ATR ve maliyet varsayımları V8’in kendi gerçekleşmelerinden ayrıdır.</div>')
 put(card('Karar anını seç',`<p>Seçilen saatte kapanan muma göre bir sonraki açılışta sanal giriş yapılır. Sonuçlar aynı son saatte karşılaştırılır.</p>
 <div class="line form"><label>Karar saati · UTC<input type="datetime-local" id="when" value="${stamp(a[i][0]+step).replace(' ','T')}"></label>${paramUI(n)}${btn('compare','Karşılaştır','cta')}</div>
 ${paramHelp()}`))
 put('<div id="results"></div>')
 function compare(){
 html('results','')
 const idx=prefixAt(a,$('when').valueAsNumber/1000,step)-1
 need(idx>=0&&a[idx][0]+step===$('when').valueAsNumber/1000,'Tam bir mum kapanışı seç.')
 const params=parameters(),out=choices(a,idx,step,...params)
 const heads=['Senaryo','Giriş','Stop','Hedef','Çıkış','Net fiyat','Net R','Sonuç']
 const rows=out.map(([k,u])=>[k,...['entry','stop','target','exit','net'].map(x=>price(u[x])),fmt(u.r,2),u.why])
 html('results',card('Sanal karşılaştırma',table(heads,rows)+'<p>Stop ve hedef aynı mumda görülürse önce stop sayılır. Stop ötesi açılışta açılış fiyatı kullanılır. Geniş stopta ilk hedef fiyatı korunur. 15 dakika gecikme yalnız uygun mum süresinde gösterilir.</p>'+btn('out','Deneyi indir')))
 click('out',()=>download(S.sym+'_golge.csv',['symbol,frame,decision_utc,hold,stop_atr,target_r,fee,case,entry,stop,target,exit,net,r,exit_utc,reason',...out.map(([k,u])=>[S.sym,S.tf,a[idx][0]+step,...params,k,u.entry,u.stop,u.target,u.exit,u.net,u.r,u.end,u.why].join(','))].join('\n')))
 }
 for(let el of $('page').querySelectorAll('input'))el.oninput=()=>html('results','')
 click('compare',compare);compare()
})
