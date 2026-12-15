"""Comparison windows use the intersection of observation periods, never a pooled win rate."""
import walkforward as wf
NAMES=('V8_TAM','V8_K12','ELMA_TREND','SECICI')
def compare(books):
    lanes=[books[n] for n in NAMES]
    times=[{z['t'] for z in b['closed']} for b in lanes]
    shared=set.intersection(*times)
    return dict(unique=len(set.union(*times)),all_count=sum(map(len,times)),shared=len(shared),
      groups=[dict(name=n,all=wf.summarize(b['closed']),
        matched=wf.summarize([x for x in b['closed'] if x['t'] in shared])) for n,b in zip(NAMES,lanes)])

