"""Build and gate a standalone ZIP. Run with LAB_BROWSER set to Chromium."""
import json,hashlib,zipfile,sys,tempfile,shutil,os,subprocess as sp,concurrent.futures as cf
from pathlib import Path
from build import build
ROOT=Path(__file__).resolve().parent
FEATURES={31:'FAZ3, UTC ve keşif deneyi',32:'Piyasa koşulları ve strateji seçimi',33:'Geçmiş örnekler',34:'Çıkış ve maliyet deneyleri',35:'Haber, hacim ve piyasalar',36:'Kalibrasyon ve lojistik model',37:'Bağımsız gölge yarışı',40:'İleri doğrulama ve sanal tarayıcı'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def make(rev,out):
    rev=int(rev);assert rev in FEATURES
    name='PriceAction_Lab_'+str(rev//10)+'_'+str(rev%10)
    out.mkdir(parents=True,exist_ok=True)
    ev=out/'proof'/str(rev)
    if ev.exists():raise ValueError('Use a new output folder')
    ev.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        stage=Path(tmp)/name
        build(6,stage,rev)
        nxt=next((str(i/10)+' · '+f for i,f in FEATURES.items() if i>rev),'Yeni akışta doğrulama bekleniyor')
        doc=f'# PriceAction {rev/10}\n\n'+''.join(f'* {i/10} · {f}\n' for i,f in FEATURES.items() if i<=rev)
        doc+='\nSıradaki adım — '+nxt+'\n\nYerel doğrulama raporu kanıt paketinde. Windows masaüstü, gerçek MT5 ve bildirim teslimi doğrulanmadı. Arşiv başarı kanıtı sayılmaz. Geçmiş deneyi BASLA.cmd ile aç.\n'
        (stage/'DEVAM.md').write_text(doc,encoding='utf8')
        (stage/'SHA256.txt').write_text(''.join(sha(f)+'  '+f.relative_to(stage).as_posix()+'\n' for f in sorted(stage.rglob('*')) if f.is_file()),encoding='utf8')
        z=Path(tmp)/(name+'.zip')
        with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as a:
            for f in sorted(stage.rglob('*')):
                if not f.is_file():continue
                entry=zipfile.ZipInfo(f.relative_to(stage.parent).as_posix(),(2026,12,15,0,0,0))
                a.writestr(entry,f.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=5)
        env=dict(os.environ,LAB_GAP_HARD_MS='15000',PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
        def check(tag,cmd):
            dst=Path(tmp)/('Temiz Örnek '+tag)
            with zipfile.ZipFile(z) as a:
                assert a.testzip() is None
                assert not any(any(v in n.lower() for v in ['.sqlite','veri_21/','mt5_utc.csv','.python-mt5','__pycache__','.log','hhhhh.txt']) for n in a.namelist())
                a.extractall(dst)
            d=dst/name
            for line in (d/'SHA256.txt').read_text().splitlines():
                h,n=line.split('  '); assert sha(d/n)==h
            if tag!='desktop':
                for folder in ('tests','web'):shutil.copytree(ROOT/folder,d/folder)
            with (ev/(tag+'.log')).open('w') as f:
                p=sp.run(cmd,cwd=d,stdout=f,stderr=sp.STDOUT,env=env,timeout=240)
            if p.returncode:raise RuntimeError(tag+' failed '+(ev/(tag+'.log')).read_text()[-850:])
            print(rev,'PASS',tag,flush=True)
        py=[sys.executable,'-B']
        cmds={'desktop':py+[str(ROOT/'checks/ui.py'),str(ev)],
              'legacy':py+['tests/browser.py',str(ev/'classic')],
              'regression':py+['-m','unittest','discover','-s','tests'],
              'research':py+[str(ROOT/'checks/verify.py')],
              'javascript':['node','tests/verify.cjs']}
        if rev>=40:cmds['mock_stream']=py+[str(ROOT/'checks/stream.py'),str(ev/'stream')]
        with cf.ThreadPoolExecutor(max_workers=4) as pool:
            tasks=[pool.submit(check,*args) for args in cmds.items()]
            for t in tasks:t.result()
        record=dict(version=rev/10,zip=sha(z),plan=sha(stage/'PLAN.json'),platform=sys.platform,
         checks=list(cmds),classic_compat_ms=15000,windows='unverified',live_mt5='unverified',result='PASS')
        (ev/'receipt.json').write_text(json.dumps(record,indent=2))
        (ev/'DEVAM.md').write_text(doc+'\nGeçti — '+', '.join(cmds)+'\nSHA-256 '+sha(z)+'\n',encoding='utf8')
        shutil.copyfile(z,out/z.name)
        print('PASS',z.name,flush=True)
if __name__=='__main__':make(sys.argv[1].replace('.',''),Path(sys.argv[2]).resolve())

