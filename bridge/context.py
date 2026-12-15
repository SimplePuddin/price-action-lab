"""Event-time as-of joins. Descriptive event windows are isolated from decisions."""
import csv,io,statistics,collections,bisect
from datetime import datetime,timezone
from functools import lru_cache
from market import stamp
from diagnostics import utc_offsets

MARKETS={'Tokyo':(540,930),'Londra':(480,990),'New York':(570,960)}
def calendar(text):
    if not text.strip():return []
    rows=csv.DictReader(io.StringIO(text.lstrip('\ufeff')))
    if not {'utc','event'}<=set(rows.fieldnames or []):raise ValueError('Takvimde utc,event gerekli')
    out=[]
    for row in rows:
        if len(out)>=4000:raise ValueError('En fazla 4000 olay')
        name=row['event'].strip()
        if not name or len(name)>110 or '<' in name:raise ValueError('Olay adı geçersiz')
        t=stamp(row['utc']);known=stamp(row.get('known_at') or row['utc'])
        revision=stamp(row['revision_at']) if row.get('revision_at') else None
        release=stamp(row.get('released_at') or row['utc'])
        if revision and revision<release:raise ValueError('Revizyon açıklamadan önce olamaz')
        kind=(row.get('impact') or 'high').lower()
        if kind=='holiday' and name not in MARKETS:raise ValueError('Tatil adı Tokyo, Londra veya New York olmalı')
        out.append(dict(t=t,name=name,known=known,kind=kind,release=release,value=row.get('actual') or None,
                   revision=revision,revised=row.get('revised') or None))
    return sorted(out,key=lambda r:r['t'])
def near(t,events):
    k=bisect.bisect_left(events,t-1800,key=lambda e:e['t'])
    for j in range(k,len(events)):
        e=events[j]
        if e['t']>t+1800:break
        if e['known']<=t and e['kind'] in ('high','yüksek','yuksek'):return True
    return False
def asof(e,t):
    if t<e['known']:return None
    x={'name':e['name'],'utc':e['t']}
    if t>=e['release']:x['actual']=e['value']
    if e['revision'] and e['revision']<=t:x['revised']=e['revised']
    return x
@lru_cache(4096)
def openings(day):
    if (day+3)%7>=5:return {}
    uk,us=utc_offsets(day*86400+43200)
    return {key:day*86400+MARKETS[key][0]*60-offset*3600 for key,offset in zip(MARKETS,(9,uk,us))}
def days_off(events):
    return {(z['name'],z['t']//86400) for z in events if z['kind']=='holiday'}
def venues(t,off):
    day=t//86400;active=[]
    for n,start in openings(day).items():
        duration=(MARKETS[n][1]-MARKETS[n][0])*60
        if start<=t<start+duration and (n,day) not in off and not(n=='Tokyo' and 9000<=t-start<12600):active.append(n)
    return active
def snapshot(t,d,events):
    day=t//86400
    known=[x for e in events if abs(e['t']-t)<=1800 and (x:=asof(e,t))]
    return dict(venues=venues(t,days_off(e for e in events if e['known']<=t)),events=known,
                volume=d.vol.get(t-300),near=near(t,events))
def stats(section,d):
    x=section[0][1];ranges=[max(q[2],section[i-1][4] if i else q[1])-min(q[3],section[i-1][4] if i else q[1]) for i,q in enumerate(section)]
    def vols(k):
        a=[d.vol.get(q[0],(None,None))[k] for q in section]
        return None if None in a else sum(a)
    sp=[q[5] for q in section]
    return dict(move=round(100*(section[-1][4]/x-1),5),span=round(100*(max(q[2] for q in section)-min(q[3] for q in section))/x,5),
      atr=statistics.fmean(ranges),spread=statistics.fmean(sp),ticks=vols(0),volume=vols(1),
      friction=round(100*sum(sp)/sum(ranges),4) if sum(ranges)>0 else None)
def avg(rows):
    return {k:round(statistics.fmean(a),6) if (a:=[r[k] for r in rows if r[k] is not None]) else None
            for k in ('move','span','atr','spread','ticks','volume','friction')}
def study(d,cal):
    bars=d.bars;idx={r[0]:i for i,r in enumerate(bars)}
    off=days_off(cal);groups=collections.defaultdict(list);overlap=collections.Counter()
    def valid(t):return d.source!='train' or stamp0<=t<=stamp1
    stamp0=stamp('2025-07-07T15:15Z');stamp1=stamp('2025-12-31T21:55Z')
    def window(t):
        i=idx.get(t,-1)
        if i<6 or i+6>len(bars) or bars[i-6][0]!=t-1800 or bars[i+5][0]!=t+1500 or not valid(t-1800):return
        return (stats(bars[i-6:i],d),stats(bars[i:i+6],d))
    def compare(label,t):
        w=window(t)
        if not w:return
        matches=[q[1] for k in range(1,5) if (q:=window(t-k*604800)) and not near(t-k*604800,cal)]
        groups[label].append((*w,avg(matches) if matches else None))
    for day in range(bars[0][0]//86400,bars[-1][0]//86400+1):
        for name,t in openings(day).items():
            if (name,day) not in off and valid(t):compare(name,t)
    for b in bars:
        if valid(b[0]):
            active=venues(b[0],off)
            if len(active)>1:overlap[' + '.join(active)]+=1
    for e in cal:
        if e['kind']!='holiday' and valid(e['t']):compare('Haber · '+e['name'],((e['t']+299)//300)*300)
    return dict(news=sum(e['kind']!='holiday' for e in cal),holidays=len(off),overlap=dict(overlap),
        scope='Yalnız saat eşleşmesi olan Temmuz–Aralık 2025' if d.source=='train' else 'Seçilen UTC aralığı',
        events=cal,groups=[dict(name=k,n=len(v),control_n=sum(x[2]!=None for x in v),
        before=avg([x[0] for x in v]),after=avg([x[1] for x in v]),control=avg([x[2] for x in v if x[2]])) for k,v in groups.items()])
