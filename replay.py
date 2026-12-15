"""Archived bid OHLC, assumed spread, adverse extreme first. Never call the live service."""
import csv, datetime, gzip, json
from pathlib import Path
import sys
root=Path(__file__).parent
sys.path.insert(0,str(root/'bridge'))
import paper
from strategy import scans

def replay(bars,spread=.2,fee=7.,slip=.05):
    cfg=paper.config(10000.,fee,slip)
    s=paper.initial(cfg)
    s['run']=True
    signals={t:h for t,h in scans(bars) if h}
    done=[]
    last=None
    for t,o,h,l,c in bars:
        at=t*1000
        if s['pos'] and t-last>300:
            s['pos']['gap']=True
        last=t
        if s['pos']:
            row=paper.exit_tick(s,at,o,o+spread)
            if row:
                done.append(row)
        elif t in signals:
            paper.consider(s,t,signals[t],at,o,o+spread)
        if s['pos']:
            for i,x in enumerate((l,h) if s['pos']['d']==1 else (h,l)):
                p=s['pos']
                level=p['sl'] if i==0 else p['tp']
                if (x+(spread if p['d']==-1 else 0)-level)*p['d']*(-1 if i==0 else 1)<0:
                    continue
                row=paper.exit_tick(s,at+100000*(i+1),level if p['d']==1 else level-spread,level+spread if p['d']==1 else level)
                if row:
                    done.append(row)
                    break
    result=paper.report(s,done[::-1])
    result.update(assumed=spread,hits=len(signals))
    return result

if __name__=='__main__':
    with gzip.open(root/'V8/Veri/XAUUSD_UTC.csv.gz','rt') as f:
        bars=[[int(datetime.datetime.fromisoformat(r['clock']+'+00:00').timestamp()),*[float(r[k]) for k in ('open','high','low','close')]] for r in csv.DictReader(f)]
    for cost in [1,2]:
        o=replay(bars,.2*cost,7*cost,.05*cost)
        print({k:v for k,v in o.items() if k not in ('rows','models')})

