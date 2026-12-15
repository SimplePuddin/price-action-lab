function inspectCSV(csv){
 const lines=csv.replace(/^\uFEFF/,'').trim().split(/\r?\n/);
 if(lines.shift()!=='schema,utc,event,bar,family,side,lot,price,sl,tp,net,balance,hourTR,bid,ask,meanRange,edge,normalLot,smallLot,riskPerLot,exitCode,gross,fees,mae,mfe,phase,group,change,observed,deltaR'||!lines.length)throw Error('V8 olay başlığı veya işlem kaydı bulunamadı.');
 let state=null,errors=0,prev=0,seen=new Set(),expected=null,initial=0,session=0,events=[],byDay={},sizeByDay={},cutoff=0;
 const day=t=>Math.floor((t+10800)/86400),check=(a,m)=>{if(!a)throw Error(m)};
 for(const line of lines){
  const f=line.split(',');
  check(f[0]!=='ARCHIVE8','Bu bir arşiv denemesi. Canlı demo günlüğü olarak kullanılamaz.');
  check(f[0]==='PA8'&&f.length===30,'V8 demo günlüğü bekleniyor.');
  const event=f[2],values=f.filter((x,i)=>i!==0&&i!==2);
  check(values.every(x=>/^-?\d+(?:\.\d+)?$/.test(x)&&Number.isFinite(+x)&&Math.abs(+x)<1e13),'Bozuk sayı veya eksik alan.');
  const [t,b,k,s,v,p,sl,tp,net,bal,hour,bid,ask,amp,edge,base,half,risk,reason,gross,fees,mae,mfe,phase,group,change,observed,delta]=values.map(Number);
  check(Number.isInteger(t)&&t>=prev&&t>1600000000&&t<=(Date.now()/1000+180),'Zaman sırası veya bilgisayar saati tutarsız.');prev=t;
  if(!initial){check(event==='SESSION'||event==='WATCH','İlk oturum eksik. Dosyanın tümünü seç.');check(bal>0,'Açılış bakiyesi eksik.');expected=initial=bal}
  if(['SESSION','WATCH','STOP','FAULT','REVIEW'].includes(event)){
   if(event==='FAULT'||event==='REVIEW')errors++;
   if(event==='REVIEW')state=null;
   if(event==='SESSION'||event==='WATCH'){check(!state,'Önceki emir tamamlanmadan oturum başladı.');if(Math.abs(bal-expected)>.05)errors++}
   if(event==='SESSION')session=t;else session=0;continue
  }
  check(['INTENT','OPEN','CLOSE','MANUAL'].includes(event),'Bilinmeyen olay.');
  check(Number.isInteger(b)&&b>0&&[1,2,3].includes(k)&&[1,-1].includes(s)&&v>0&&p>0&&sl>0&&tp>0,'İşlem bilgisi eksik.');
  if(event==='INTENT'){
   check(!state && !seen.has(b),'Çift emir veya açık pozisyon var.');
   check(session>0&&day(session)===day(t),'İşlem günü onayı eksik.');
   sizeByDay[day(t)]=(sizeByDay[day(t)]||0)+1;
   if(t<cutoff||Math.abs(bal-expected)>.05||sizeByDay[day(t)]>2)errors++;
   const tm=(t+10800)%86400;if(tm<36000||tm>=68400||(day(t)+3)%7>=5)errors++;
   check(hour>=10&&hour<19&&hour===Math.floor(((t+10800)%86400)/3600)&&bid>0&&ask>bid&&amp>0&&edge>0&&base>=v&&half>0&&half<=base&&risk>0,'İşlem öncesi verisi tutarsız.');
   seen.add(b);state={b,k,s,v,sl,tp,t,hour,bid,ask,amp,base,planned:p};continue
  }
  check(state&&[b,k,s,v,sl,tp].every((x,i)=>x===[state.b,state.k,state.s,state.v,state.sl,state.tp][i]),'Kimlik, yön, lot veya koruma bilgisi eşleşmedi.');
  if(event==='OPEN'){
   check(!state.open && (p-sl)*s>0 && (tp-p)*s>0,'Açılış ikinci kez geldi veya koruma yok.');
   state.open=t;state.entry=p;continue
  }
  check(state.open>0,'Açılış bulunmadan kapanış kaydedildi.');
  if(event==='MANUAL'||Math.abs(bal-(expected+net))>.05)errors++;
  if(net<0)cutoff=t+1800;
  check(Math.abs(gross+fees-net)<.001&&[0,1,2,3,4,5,6].includes(reason)&&Number.isInteger(change)&&change>=0&&change<=6&&Number.isInteger(group)&&group>=-1&&group<=16,'Olay tutarları veya model kaydı tutarsız.');
  if(reason<1||reason>3)errors++;
  expected+=net;events.push({time:t,live:true,net,kind:k,side:s,entry:state.entry,planned:state.planned,lot:v,sl,tp,fill:p,hour:state.hour,bid:state.bid,amp:state.amp,spread:state.ask-state.bid,gross,mae,mfe,phase,group,change,inMin:state.open/60,outMin:t/60,exit:['OTHER','SL','TP','TIME','USER','OTHER','OTHER'][reason]});state=null;byDay[day(t)]=(byDay[day(t)]||0)+net;
 }
 if(state)errors++;
 const n=events.length,d=Object.values(byDay),days=d.length;
 let total=0,best=initial,drop=0,wins=0,gain=0,loss=0;
 for(const r of events){
  total+=r.net;best=Math.max(best,initial+total);drop=Math.max(drop,(best-initial-total)/best);
  if(r.net>0){wins++;gain+=r.net}else loss-=r.net;
 }
 const mean=total/(days||1),sd=days>1?Math.sqrt(d.reduce((a,x)=>a+(x-mean)**2,0)/(days-1)):Infinity,lower=mean-1.96*sd/Math.sqrt(days||1);
 const passed=[n>=100,days>=20,total>0,gain>0&&gain>=1.2*loss,drop<=.05,lower>0,!errors&&n>0];
 return {passed,n,days,total,drop,lower,wins,gain,loss,errors,events}
}
