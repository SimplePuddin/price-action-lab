import os,sys,json,hashlib,subprocess as sp, time, tempfile, urllib.request as ur
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path.cwd()
out=Path(sys.argv[1]).resolve();out.mkdir(exist_ok=True,parents=True)
v=int((root/'VERSION').read_text().strip().replace('.',''))
p=sp.Popen([sys.executable,'-B','bridge/desk.py','--no-browser'],stdout=sp.PIPE,text=True)
def log(x):print('PASS',x,flush=True)
try:
 url=p.stdout.readline().strip()
 assert url.startswith('http://127.0.0.1:')
 again=sp.run([sys.executable,'-B','bridge/desk.py','--no-browser'],capture_output=True,timeout=8)
 assert again.returncode!=0;log('single instance')
 with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('LAB_BROWSER','/usr/bin/chromium'))
    page=browser.new_page(viewport={'width':1420,'height':960},locale='tr-TR')
    errors=[]
    page.on('pageerror',lambda exc:errors.append(str(exc)))
    page.set_default_timeout(14000)
    page.goto(url);print(browser.version,flush=True)
    f=lambda name:page.locator('#'+name)
    def check(s,timeout=16000):
        stop=time.time()+timeout/1000
        while time.time()<stop:
            if page.evaluate("()=>("+s+")"):return
            page.wait_for_timeout(80)
        raise AssertionError((s,errors,page.locator("body").inner_text()[:600]))
    def click(n):f(n).click()
    def snap(n):page.screenshot(path=out/(n+'.png'))
    def download(n):
        with page.expect_download(timeout=17000) as d:click(n)
        return d.value.path().read_bytes()
    check('document.querySelector("#nReg table")!==null')
    snap('home')
    log('new dashboard')
    click('nStart')
    f('nPause').wait_for(state='visible');click('nPause')
    check('document.querySelector("#nStatus").textContent.includes("Duraklatıldı")')
    time.sleep(.4);click('nPause')
    check('document.querySelector("#nExport")!==null',90000)
    raw=download('nExport');r=json.loads(raw)
    assert r['source']['m5']==283077 and r['books']['V8_TAM']['sample']['net_usd']==239.94
    assert len(download('nCSV').splitlines())==220
    assert 'KIRAZ_RANGE' not in r['books']
    assert len(r['books']['V8_TAM']['stress'])==3
    log('4y, pause/resume, 283077 bars, 219 reference trades, export')
    (out/'summary.json').write_text(json.dumps({k:(x['summary'],x['stress'],x['sample']) for k,x in r['books'].items()} | {'run':r['run'],'code':r['code'],'digest':hashlib.sha256(raw).hexdigest(),'source':r['source'],'model':r.get('model',{}).get('metrics')},ensure_ascii=False,indent=2))
    page.evaluate("document.querySelector('#nResults').scrollIntoView()");snap('results')
    for i in range(page.locator('.nTabs button').count()):
        click('nv'+str(i))
        assert len(page.locator('.nDetail').inner_text())>15
    click('nv0')
    page.set_viewport_size({'width':390,'height':844})
    page.evaluate("document.querySelector('#nResults').scrollIntoView()")
    snap('phone')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+2'),page.evaluate('document.documentElement.scrollWidth')
    log('all analytical tabs and small screen')
    page.set_viewport_size({'width':1420,'height':920})
    page.locator('.nPanel summary').click()
    def reportfile(data):
        f('nImport').set_input_files({'name':'deney.json','mimeType':'application/json','buffer':data})
        click('nOpen')
    reportfile(raw)
    check('document.querySelector("#nResults").innerText.includes("SALT OKUMA")')
    r['books']['KIRAZ_RANGE']={}
    reportfile(json.dumps(r).encode())
    check('document.querySelector("#toast").textContent.includes("izinsiz")')
    reportfile(b'{"schema":"LAB3-RUN","summary":{"n":0,"net":0},"orders":[],"source":"train","count":100}')
    f('modal').wait_for(state='visible')
    click('close')
    log('report reopen, restricted candidate blocked, old clock view')
    f('nSource').select_option('csv')
    f('nFile').set_input_files({'name':'wrong.csv','mimeType':'text/csv','buffer':b'a,b\n2,3'})
    click('nStart');check('document.querySelector("#nStatus").textContent.includes("Hata")')
    log('invalid input, visible error')
    f('nSource').select_option('utc');click('nStart')
    check('document.querySelector("#nExport")!==null',30000)
    small=json.loads(download('nExport'))
    assert small['books']['V8_TAM']['summary']['net_usd']==-46.06
    assert small['code']==r['code']
    log('error recovery and UTC regression')
    if errors:raise AssertionError(errors)
    page.evaluate("fetch('stop',{method:'POST',headers:{'X-Lab':'1'}}).then(r=>r.json())")
    browser.close()
    assert p.wait(10)==0;log('clean shutdown')
finally:
 if p.poll() is None:p.terminate();p.wait(10)

