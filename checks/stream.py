"""Use a read-only simulated market and the real loopback app; never open MT5."""
import os,sys,threading,sqlite3,time,tempfile,json,contextlib
from pathlib import Path
from types import SimpleNamespace
from playwright.sync_api import sync_playwright
root=Path.cwd();sys.path.insert(0,str(root/'bridge'))
import server,desk,recorder,forward,market,laboratory as l
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
def ok(x,msg):
    assert x,msg
    print('PASS',msg,flush=True)
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    folder=Path(tmp);app=server.Lab(folder);app.tasks=desk.Tasks()
    with contextlib.closing(recorder.db(app.path)) as c,c:
        w=app.wallet.load(c);w.update(run=True,started=123);app.wallet.save(c,w)
    archive=server.Lab(folder,archive_only=True)
    with contextlib.closing(recorder.db(archive.path)) as c:
        ok(archive.wallet.load(c)==w,'offline startup preserves existing legacy wallet')
    g=app.tasks.live=forward.Scanner(folder)
    browser=pw.chromium.launch(executable_path=os.getenv('LAB_BROWSER','/usr/bin/chromium'))
    errors=[]
    with server.server(app,root) as srv:
        srv.ui=srv.ui.replace(b"<script>'use strict';",b"<script>'use strict'; window.LAB_DESK=true;")
        url='http://'+srv.host+srv.prefix
        th=threading.Thread(target=srv.serve_forever,daemon=True);th.start()
        def page():
            w=browser.new_page(viewport={'width':1420,'height':970})
            w.on('pageerror',lambda e:errors.append(str(e)))
            w.set_default_timeout(9500);w.goto(url)
            w.locator('#nToggle').wait_for()
            return w
        w=page();w.locator('#nToggle').click()
        w.get_by_text('Taramayı duraklat',exact=True).wait_for()
        w.screenshot(path=out/'scanner.png')
        ok(g.s['enabled'],'scan started')
        w.close()
        d=market.archive('utc');ev,_,_=l.collect(d,lambda *a:None)
        e=next(x for x in ev if x['t']==market.stamp('2026-01-14T13:45Z'))
        t=e['t'];ms=t*1000;bid=e['bid']
        with contextlib.closing(recorder.db(app.path)) as c,c:
            c.executemany("INSERT INTO bars VALUES('XAUUSD','M5',?,?,?,?,?,10,0,.2)",[x[:5] for x in d.bars[:e['i']]])
        with g.lock:
            g.s.update(started=ms-1800000,seen=t-1800)
            for b in g.s['b'].values():b['since']=ms-1800000
        g.update(dict(ms=ms-500,bid=bid,ask=bid+.2),ms-500,app.path)
        g.update(dict(ms=ms+200,bid=bid,ask=bid+.2),ms+200,app.path)
        b=g.s['b']['V8_TAM@1']
        ok(b['w']['pos'] and b['w']['pos']['d']==1,'closed browser + SQLite M5, recovered LONG')
        ok(g.s['b']['MAIN']['w']['pos'] is None,'no main opening on discovery')
        g.update(dict(ms=ms+900,bid=b['w']['pos']['sl'],ask=b['w']['pos']['sl']+.2),ms+900,app.path)
        ok(len(b['closed'])==1 and b['closed'][0]['net']==-14.77,'shadow ledger while browser closed')
        w=page();w.locator('#nLanes summary').click()
        w.locator('#nn0').wait_for()
        ok('9.985,23' in w.locator('#nLanes').inner_text(),'dashboard restores history')
        ok('Ortak girişler' in w.locator('#nLanes').inner_text(),'matched shadow comparison')
        w.locator('#tab8').click()
        w.locator('#goLab21').wait_for()
        ok(w.locator('#start21').count()==0,'legacy wallet offers no entry controls')
        w.locator('#goLab21').click()
        w.locator('#nQuiet summary').click()
        w.locator('#nFrom').fill('19')
        w.locator('#nQuietSave').click();w.wait_for_timeout(300)
        ok(g.s['quiet']==[19,8],'quiet hours saved')
        w.locator('#nToggle').click()
        w.get_by_text('Gölgeleri başlat',exact=True).wait_for()
        ok(not g.s['enabled'],'paused at dashboard')
        ok(w.evaluate("fetch('paper?cmd=start',{method:'POST',headers:{'X-Lab':'1'}}).then(r=>r.status)") == 400,'old wallet start blocked')
        ok(w.evaluate("fetch('lab/scan',{method:'POST',headers:{'X-Lab':'1'},body:JSON.stringify({op:'reset',name:'KIRAZ_RANGE'})}).then(r=>r.status)")==400,'Kiraz blocked at handler')
        w.set_viewport_size(dict(width=390,height=844))
        ok(w.evaluate('document.documentElement.scrollWidth<=innerWidth+2'),'mobile forward no overflow')
        w.on('dialog',lambda d:d.accept());w.locator('#nStop').click()
        ok(app.stop.wait(4),'shutdown via button')
        ok(not errors,'no dashboard exceptions')
        srv.shutdown()
    browser.close()

