import context
t=m.stamp('2026-01-05T13:00')
evs=context.calendar('utc,event,known_at,actual,revision_at,revised\n2026-01-05T13:00,Test,2026-01-05T12:40,5,2026-01-05T14:00,8')
a=evs[0]
check(not context.near(t-1700,evs) and context.near(t-1100,evs) and 'actual' not in context.asof(a,t-1) and 'revised' not in context.asof(a,t+1) and context.asof(a,t+3600)['revised']=='8','point-in-time news and revisions')
check(context.openings(t//86400)['Londra']%86400==28800 and context.openings(m.stamp('2026-06-08')//86400)['Londra']%86400==25200,'local exchange summer time')
check(not r['context']['news'] and all(x['after']['volume']==None for x in r['context']['groups']),'absent volume/calendar remain missing')
