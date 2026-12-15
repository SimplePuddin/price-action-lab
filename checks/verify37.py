import forward,league
from types import SimpleNamespace
check(set(x['name'] for x in r['race']['groups'])==set(league.NAMES),'race registry')
check(r['race']['unique']<=r['race']['all_count'],'same signal not pooled')
x=SimpleNamespace(trade_contract_size=100,volume_step=.01,volume_min=.01,trade_tick_size=.01,currency_profit='USD')
check(forward.valid_symbol(x) and not forward.valid_symbol(SimpleNamespace()),'contract check')
with tempfile.TemporaryDirectory() as tmp:
    g=forward.Scanner(Path(tmp));g.command({'op':'start'})
    e=next(a for a in ev if a['t']==r['books'][l.BASE]['closed'][0]['t'] and a['hit']['k']<3)
    t=e['t'];ms=t*1000
    for b in g.s['b'].values():b['since']=ms-1000000
    g.s.update(started=ms-1000000,seen=t-900)
    def emit(u,bid,now=None,inject=e):
        g.update({'ms':u,'bid':bid,'ask':bid+.2},now or u,injected=inject)
    emit(ms-2000,e['bid'])
    emit(ms+100,e['bid'])
    b=g.s['b'][forward.key(l.BASE,1)];k12=g.s['b'][forward.key(l.K12,1)]
    assert b['w']['pos'] and k12['w']['pos']
    emit(ms+100,e['bid'])
    check(g.s['checks']==1 and len(b['log'])==1,'once-only forward entry')
    g.command({'op':'hold','name':l.BASE})
    check(not k12['paused'] and b['paused'],'independent pause')
    emit(ms+200,b['w']['pos']['sl']-1)
    check(b['w']['n']==1 and k12['w']['n']==1,'monitor open trades during pause')
    g.command({'op':'reset','name':l.BASE})
    check(g.s['b'][forward.key(l.BASE,1)]['w']['balance']==10000 and k12['w']['n']==1,'independent reset and archival')
    g.close()
    g=forward.Scanner(Path(tmp))
    check(g.s['b'][forward.key(l.K12,1)]['w']['n']==1,'persisted recovery')
    emit(ms+300,e['bid'],ms+14000)
    check(g.s['issue'] and g.s['action']=='BEKLE','stale quote rejected')
    emit(ms+900100,e['bid'])
    check(g.s['checks']==1,'no backdated fills after disconnect')
    g.close()
