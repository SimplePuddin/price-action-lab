"""XAUUSD M5 normalization. No calls to the terminal."""
import csv, gzip, json, hashlib, math, io, sqlite3
from datetime import datetime, timezone
from pathlib import Path
from functools import lru_cache
import walkforward as wf, diagnostics as diag
ROOT=Path(__file__).resolve().parents[1]
PLAN=json.loads((ROOT/'PLAN.json').read_text('utf8'))
def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def stamp(s):
    if str(s).isdigit():return int(s)
    t=datetime.fromisoformat(str(s).replace('Z','+00:00'))
    if t.microsecond:raise ValueError('Kesirli saniye')
    return int((t if t.tzinfo else t.replace(tzinfo=timezone.utc)).timestamp())
@lru_cache(None)
def transitions(y):
    return diag._sunday(y,3,-1,1).timestamp(),diag._sunday(y,10,-1,1).timestamp()
def offset(t):
    start,end=transitions(datetime.fromtimestamp(t,timezone.utc).year)
    if start+7200<=t<start+10800 or end+7200<=t<end+10800:
        raise ValueError('Geçiş saatinde belirsiz yerel zaman')
    return 10800 if start+10800<=t<end+7200 else 7200
def archive(key,raw=None,start='',end='',tick=lambda *a:None):
    if key in ('train','utc'):
        basename='XAUUSD_'+key.upper()
        path=ROOT/'V8'/'Veri'
        data=(path/(basename+'.csv.gz')).read_bytes()
        sha=hashlib.sha256(data).hexdigest()
        if sha!=json.loads((path/'kaynaklar.json').read_text('utf8'))[basename]['file_sha256']:
            raise ValueError('Arşiv özeti değişti')
        content=gzip.decompress(data).decode('utf-8-sig')
    elif key=='csv':
        content=(raw or '').lstrip('\ufeff')
        sha=hashlib.sha256(content.encode()).hexdigest()
    else:raise ValueError('Bilinmeyen veri kaynağı')
    lo=stamp(start) if start else 0
    hi=stamp(end)+86400 if end else 4102444800
    if lo>=hi:raise ValueError('Tarih sırası hatalı')
    d=wf.MarketData([],source=key)
    d.vol={}; d.orig={}; prev=None; sp=None; holes=missing=0
    file=csv.reader(io.StringIO(content))
    head=next(file,[])
    if len(set(head))!=len(head):raise ValueError('Tekrarlanan başlık')
    ix={v:i for i,v in enumerate(head)}
    fields=('clock','open','high','low','close') if 'clock' in ix else ('t','o','h','l','c')
    if not all(k in ix for k in fields):raise ValueError('XAUUSD M5 CSV gerekli. clock,open,high,low,close veya Lab UTC dışa aktarımı.')
    ids=[ix[k] for k in fields]
    for j,r in enumerate(file):
        if not j%8000:tick('Saat ve fiyat denetimi',j)
        if j>=500000 or len(r)!=len(head):raise ValueError('Eksik satır veya 500.000 sınırı aşıldı')
        if any(k in ix and r[ix[k]]!=v for k,v in [('symbol','XAUUSD'),('frame','M5')]):raise ValueError('Yalnız XAUUSD M5')
        z,o,h,l,c=[r[i] for i in ids]
        rawtime=stamp(z)
        shift=offset(rawtime) if key=='train' else 0
        t=rawtime-shift
        o,h,l,c=map(float,(o,h,l,c))
        if not (0<t<4102444800 and t%300==0 and (prev is None or prev<t)
                and all(map(math.isfinite,(o,h,l,c))) and 0<l<=min(o,c)<=max(o,c)<=h):
            raise ValueError(f'{j+2}. satır bozuk, tekrar veya sıra hatası')
        def num(col):
            if col not in ix or r[ix[col]]=='':return None
            v=float(r[ix[col]])
            if not math.isfinite(v) or v<0:raise ValueError('Hacim veya makas hatası')
            return v
        cur=num('spread') or None
        if lo<=t<hi:
            gap=bool(d.bars and prev+300!=t)
            if gap:holes+=1;missing+=(t-prev)//300-1
            used=sp if d.bars and not gap else None
            d.bars.append((t,o,h,l,c,used or PLAN['fallback']))
            d.closed_spreads.append(cur or PLAN['fallback'])
            d.used_real+=int(bool(used));d.real_count+=int(bool(cur))
            if 'ticks' in ix or 'real' in ix:d.vol[t]=(num('ticks'),num('real') or None)
        prev=t;sp=cur
    if not d.bars:raise ValueError('Seçilen aralıkta mum yok')
    d.info=dict(d.describe(),sha256=sha,requested=[start,end],gaps=holes,missing=missing,duplicates=0,
      profile='EU +2/+3 · 2025 ortak kesitte doğrulandı, diğer tarihler çıkarım' if key=='train' else
            ('Kullanıcı beyanı UTC' if key=='csv' else 'UTC · kaydırma yok'))
    return d
def rawtime(d,t):
    if d.source!='train':return t,0
    h=(diag.utc_offsets(t)[0]+2)*3600
    return t+h,h

def audit(mt5,sql):
    train=archive('train'); mt=archive('csv',Path(mt5).read_text(encoding='utf-8-sig'))
    x={r[0]:r[1:5] for r in mt.bars}
    match=[(r[0],r[1:5]==x[r[0]]) for r in train.bars if r[0] in x]
    c=sqlite3.connect(Path(sql).resolve().as_uri()+'?mode=ro',uri=True)
    native=list(c.execute("SELECT t,o,h,l,c FROM bars WHERE symbol='XAUUSD' AND frame='H4' ORDER BY t"));c.close()
    def agg(t):
        if not all(i in x for i in range(t,t+14400,300)):return
        g=[x[i] for i in range(t,t+14400,300)]
        return g[0][0],max(b[1] for b in g),min(b[2] for b in g),g[-1][-1]
    a=[(t,t%14400,agg(t),agg(t//14400*14400),tuple(v)) for t,*v in native]
    return dict(overlap=len(match),first=wf.iso(match[0][0]),last=wf.iso(match[-1][0]),
      equal=sum(int(i[1]) for i in match),mismatches=sum(not i[1] for i in match),
      ratio=sum(i[1] for i in match)/len(match),mt5=mt.info,archive=train.info,
      h4_count=len(a),offsets_s=sorted({b for t,b,*_ in a}),aligned=sum(b==0 for t,b,*_ in a),
      same_native_boundaries=sum(v==q for t,b,v,w,q in a if v),complete_native=sum(bool(v) for t,b,v,w,q in a),
      complete_utc=sum(bool(w) for t,b,v,w,q in a),utc_close_deltas=[round(q[3]-w[3],3) for t,b,v,w,q in a if w])
if __name__=='__main__':
    import sys
    print(json.dumps(audit(*sys.argv[1:]),ensure_ascii=False,indent=2))

