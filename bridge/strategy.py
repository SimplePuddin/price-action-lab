"""AltinPA V8 price filter for completed XAUUSD M5 candles. No terminal dependency."""
from collections import deque
from math import ceil, floor

def structure(b):
    def both(fn, i):
        return fn(x[i] for x in list(b)[3:]) - fn(x[i] for x in list(b)[:3])
    high, low = both(max,2), both(min,3)
    return 1 if high>0 and low>0 else -1 if high<0 and low<0 else 0

def setup(h4,h1,m15,m5):
    trend=structure(h4)
    if not trend or trend!=structure(h1):
        return
    earlier=list(m15)[:8]
    prev=m15[8]
    _,o,h,l,c=m15[9]
    hi=max(b[2] for b in earlier)
    lo=min(b[3] for b in earlier)
    amp=sum((b[2]-b[3])/8 for b in earlier)
    span=h-l
    if amp<=0 or span<.55*amp or span>2.2*amp or c==o:
        return
    d=1 if c>o else -1
    if (m5[4]-m5[1])*d<=0 or abs(c-o)<.3*span or (h-c if d==1 else c-l)>.25*span:
        return
    pivot,edge=(l,hi) if d==1 else (h,lo)
    low,high=min(lo,prev[3]),max(hi,prev[2])
    ext,rev=(low,high) if d==1 else (high,low)
    if l<low and h>high:
        return
    if (d==trend and (prev[4]-edge)*d>.05*amp and (prev[1]-edge)*d<=0 and
            -.35*amp<=(pivot-edge)*d<=.12*amp and (c-edge)*d>.15*amp):
        kind=1
    else:
        if (ext-pivot)*d<=.04*amp or (c-ext)*d<=.12*amp or (rev-c)*d<=0:
            return
        edge=ext
        if d==trend:
            kind=2
        else:
            if (c-(prev[2]+prev[3])*.5)*d<=0 or (o-pivot)*d<.2*span:
                return
            kind=3
    return dict(d=d,k=kind,edge=edge,pivot=pivot,amp=amp,close=c)

def window(t):
    tr=t+10800
    return (tr//86400+4)%7 in range(1,6) and 36000<=tr%86400<68400

def evaluate_frames(h4_bars, h1_bars, m15_bars, m5_bar):
    """Use already closed, chronological broker candles in canonical UTC.

    The data reader checks completeness and freshness before consuming a
    decision. Keep this signal path independent of SQLite and the M5 replay.
    """
    if not m5_bar or min(len(h4_bars), len(h1_bars)) < 6 or len(m15_bars) < 10:
        return None
    end = m5_bar[0] + 300
    if end % 900 or not window(end):
        return None
    # Guard direct callers as well as the time-bounded SQLite reader.
    if (h4_bars[-1][0] + 14400 > end or h1_bars[-1][0] + 3600 > end
            or m15_bars[-1][0] + 900 != end):
        return None
    return setup(h4_bars[-6:], h1_bars[-6:], m15_bars[-10:], m5_bar)

def scans(rows,offset=0):
    frames=[(q,[],deque(maxlen=n)) for q,n in ((14400,6),(3600,6),(900,10))]
    last=-1
    for r in rows:
        t=r[0]
        end=t+300
        for size,buf,bars in frames:
            if (t+offset)%size==0 or last+300!=t:
                buf.clear()
            buf.append(r)
            if (end+offset)%size==0 and len(buf)==size//300:
                if size==900 and bars and t+300-bars[-1][0]>1800:
                    bars.clear()
                bars.append((buf[0][0],buf[0][1],max(x[2] for x in buf),min(x[3] for x in buf),r[4]))
        last=t
        if end%900 or not window(end):
            continue
        if any(len(bars)!=bars.maxlen or not 0<=end-bars[-1][0]-size<size for size,_,bars in frames):
            continue
        yield end, setup(*(bars for _,_,bars in frames),r)

def plan(hit,bid,ask):
    d,amp=hit['d'],hit['amp']
    spread=ask-bid
    if spread<=0 or spread>min(.5,.10*amp)+1e-9:
        return None,'Makas uygun değil'
    if abs(bid-hit['close'])>.15*amp or (bid-hit['edge'])*d<=0:
        return None,'Fiyat yapıdan uzaklaştı'
    ref=ask if d==1 else bid
    p=hit['pivot']-d*.10*amp+(spread if d<0 else 0)
    stop=(floor(p/.01) if d==1 else ceil(p/.01))/100
    dist=d*(ref-stop)
    if stop<=0 or not .50*amp<=dist<=2.50*amp or dist<5*spread:
        return None,'Stop mesafesi uygun değil'
    raw=(ref+d*2*dist)/.01
    target=(ceil(raw) if d==1 else floor(raw))/100
    if target<=0:
        return None,'Hedef geçersiz'
    return (ref,stop,target),''


# Observation score, version 1. These are points, not estimated probabilities.
KIND_LABELS = {1: 'Kırılım ve geri test', 2: 'Trend yönünde süpürme', 3: 'Karşı trend dönüşü'}
KIND_POINTS = {1: 20.0, 2: 18.0, 3: 12.0}


def _clarity(bars):
    bars = bars[-6:]
    if len(bars) < 6 or not structure(bars):
        return 0.0
    typical = sum(b[2] - b[3] for b in bars) / 6
    if typical <= 0:
        return 0.0
    high = abs(max(b[2] for b in bars[3:]) - max(b[2] for b in bars[:3]))
    low = abs(min(b[3] for b in bars[3:]) - min(b[3] for b in bars[:3]))
    return 6.25 * (1 + min(1.0, min(high, low) / typical))


def score(t, hit, h4, h1, m5, bid, ask, metrics):
    """Deterministic 15/25/20/20/20 allocation, independent of trade outcomes."""
    hour_tr = ((t + 10800) // 3600) % 24
    session = (15.0 if hour_tr < 13 or hour_tr >= 16 else 10.0) if window(t) else 0.0
    clarity = _clarity(h4) + _clarity(h1)
    family = KIND_POINTS[hit['k']]
    d = hit['d']
    _, o, h, low, c = m5[:5]
    span = h - low
    trigger = 0.0
    if span > 0 and (c - o) * d > 0:
        wick = h - c if d == 1 else c - low
        trigger = 12 * min(1.0, abs(c - o) / (.70 * span)) + 8 * (1 - wick / span)
    efficiency = 20 * max(0.0, 1 - (ask - bid) / (.10 * hit['amp']))
    raw = round(min(100.0, max(0.0, session + clarity + family + trigger + efficiency)), 2)
    final = 0.0 if metrics['hard_veto'] else round(max(0.0, raw - metrics['penalty']), 2)
    return dict(raw_score=raw, final_score=final, countertrend=hit['k'] == 3)
