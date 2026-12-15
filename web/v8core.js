// Pure, read-only port of AltinPA_V8.mq5 StructureSide, ReadSetup and TimeSlot.
// Input is an ordered, already visible XAUUSD M5 prefix. No execution API.
function structure8(b){
 const left=b.slice(0,3),right=b.slice(3,6)
 const hi=x=>Math.max(...x.map(c=>c[2])),lo=x=>Math.min(...x.map(c=>c[3]))
 if(hi(right)>hi(left)&&lo(right)>lo(left))return 1
 if(hi(right)<hi(left)&&lo(right)<lo(left))return -1
 return 0
}
function setup8(h4,h1,m15,m5){
 const trend=structure8(h4)
 if(!trend||trend!==structure8(h1))return null
 const earlier=m15.slice(0,8),prev=m15[8],[t,o,h,l,c]=m15[9]
 const hi=Math.max(...earlier.map(b=>b[2])),lo=Math.min(...earlier.map(b=>b[3]))
 const amp=earlier.reduce((sum,b)=>sum+(b[2]-b[3])/8,0),span=h-l
 if(amp<=0||span<.55*amp||span>2.2*amp||c===o)return null
 const d=c>o?1:-1
 if((m5[4]-m5[1])*d<=0||Math.abs(c-o)<.3*span||(d===1?h-c:c-l)>.25*span)return null
 const pivot=d===1?l:h,edge=d===1?hi:lo,min=Math.min(lo,prev[3]),max=Math.max(hi,prev[2])
 const ext=d===1?min:max,reverse=d===1?max:min
 if(l<min&&h>max)return null
 if(d===trend&&(prev[4]-edge)*d>.05*amp&&(prev[1]-edge)*d<=0&&(pivot-edge)*d<=.12*amp&&
 (pivot-edge)*d>=-.35*amp&&(c-edge)*d>.15*amp)return {d,k:1,edge,amp,pivot}
 if(!((ext-pivot)*d>.04*amp&&(c-ext)*d>.12*amp)||(reverse-c)*d<=0)return null
 if(d===trend)return {d,k:2,edge:ext,amp,pivot}
 if((c-(prev[2]+prev[3])*.5)*d<=0||(o-pivot)*d<.2*span)return null
 return {d,k:3,edge:ext,amp,pivot}
}
function scan8(a,offset=0){
 const sets=[[14400,6],[3600,6],[900,10]].map(([size,n])=>({size,n,buf:[],bars:[],end:0}))
 let last=-1,valid=0;const hits=[]
 for(const r of a){
 const t=r[0],end=t+300
 for(const s of sets){
 if((t+offset)%s.size===0||last+300!==t)s.buf=[]
 s.buf.push(r)
 if((end+offset)%s.size===0&&s.buf.length===s.size/300){
 if(s.size===900&&end-s.end>900)s.bars=[]
 s.end=end;s.bars.push([s.buf[0][0],s.buf[0][1],Math.max(...s.buf.map(x=>x[2])),Math.min(...s.buf.map(x=>x[3])),r[4]])
 if(s.bars.length>s.n)s.bars.shift()
 }
 }
 last=t
 const tr=end+10800,day=(Math.floor(tr/86400)+4)%7,h=tr%86400
 if(end%900||!day||day===6||h<36000||h>=68400||!sets.every(s=>s.bars.length===s.n&&end-s.end<s.size))continue
 valid++
 const hit=setup8(sets[0].bars,sets[1].bars,sets[2].bars,r)
 if(hit)hits.push({t:end,...hit})
 }
 return {valid,hits}
}
