"""Offline deterministic assembler. No Node packages required to build."""
from pathlib import Path
from replay import replay
import sys,os,shutil,json,gzip,datetime,csv,hashlib
ROOT=Path(__file__).resolve().parent
def build(level,dest,rev=31):
    import base64
    assert rev in (*range(31,38),40)
    version='3.0.1' if rev==30 else f'{rev//10}.{rev%10}' 
    assert level==6
    dest.mkdir(exist_ok=True,parents=True)
    web=ROOT/'web'
    def read(f):return f.read_text(encoding='utf-8')
    parts=['core','main']+['v'+str(k) for k in range(1,level+1)]+(['practice'] if level>=5 else [])
    app='\n'.join(read(web/(p+'.js')) for p in parts)+'\nboot()'
    v8=ROOT/'V8'
    src=read(web/'pa8_inspector.js')
    inspector=src
    inspector=inspector.replace('function inspectCSV(csv)','function inspectCSV(csv,archive=false)')
    inspector=inspector.replace("check(f[0]!=='ARCHIVE8',","check(archive?csv===sample8.journal&&f[0]==='ARCHIVE8':f[0]!=='ARCHIVE8',").replace("f[0]==='PA8'&&f.length===30","f[0]===(archive?'ARCHIVE8':'PA8')&&f.length===30")
    inspector=inspector.replace('planned:p','planned:p,risk').replace('time:t,live:true','time:t,live:!archive,decision:state.t,bar:b,reason,fees,risk:state.risk*v,observed,delta,manual:event==='+chr(39)+"MANUAL"+chr(39))
    inspector=inspector.replace('return {passed,n,','return {passed:archive?null:passed,pending:!!state,n,')
    assert 'decision:state.t' in inspector and 'passed:archive?null' in inspector
    app=app.replace('\nboot()', '\n'+inspector+read(web/'v8core.js')+'\n'+read(web/'v8.js')+'\n'+read(web/'wallet.js')+'\nboot()')
    app='const REV='+str(rev)+';\n'+app.replace('\nboot()', '\n'+read(web/'chrono.js')+'\n'+read(web/'studio.js')+'\nboot()')
    plugin=read(ROOT/'research/desk.js')
    plus='\n'.join(read(f) for f in sorted((ROOT/'research').glob('[0-9]*.js')) if int(f.name[:2])<=rev)
    app=app.replace('\nboot()', '\n;'+plugin.replace('// EXTENSIONS',plus)+'\n;boot()')
    app=app.replace('2.1.1',version)
    quotes=[]
    series=v8/'Veri/XAUUSD_UTC.csv.gz'
    assert hashlib.sha256(series.read_bytes()).hexdigest()==json.loads(read(v8/'Veri/kaynaklar.json'))['XAUUSD_UTC']['file_sha256']
    with gzip.open(series,'rt') as stream:
        for r in csv.DictReader(stream):
            quotes.append([int(datetime.datetime.fromisoformat(r['clock']+'+00:00').timestamp()),*[float(r[k]) for k in ('open','high','low','close')]])
    assert len(quotes)==35269
    payload=json.dumps(dict(paper=[replay(quotes),replay(quotes,.4,14,.10)],journal=read(v8/'Kanit/akis_ornek.csv'),bars=quotes),separators=(',',':'))
    assert '<' not in payload
    training=(v8/'Veri/XAUUSD_TRAIN.csv.gz').read_bytes()
    assert hashlib.sha256(training).hexdigest()==json.loads(read(v8/'Veri/kaynaklar.json'))['XAUUSD_TRAIN']['file_sha256']
    payload3=base64.b64encode(training).decode() if rev>=23 else ''
    html=read(web/'index.html').replace('__TRAIN3__',payload3).replace('__V8DATA__',payload).replace('__V__',version).replace('__LEVEL__',str(level)).replace('__STYLE__',read(web/'style.css')+read(ROOT/'research/desk.css')).replace('__DATA__',read(ROOT/'samples/data.json')).replace('__APP__',app)
    (dest/'BASLA.html').write_text(html,encoding='utf-8',newline='\n')
    (dest/'VERSION').write_text(version+'\n',encoding='ascii',newline='\n')
    (dest/'bridge').mkdir(exist_ok=True)
    ui=(dest/'BASLA.html').read_bytes()
    (dest/'bridge/panel.gz').write_bytes(gzip.compress(ui,mtime=0))
    source=read(ROOT/'bridge/dashboard.py') .rsplit('EXPECTED=',1)[0]+'EXPECTED='+repr(hashlib.sha256(ui).hexdigest())+'\n'
    (dest/'bridge/dashboard.py').write_text(source,encoding='utf8',newline='\n')
    for name in ['Veri/Cjdfgg.txt','Veri/kaynaklar.json','Veri/Ork.txt','Kanit/akis_ornek.csv']:
        target=dest/'V8'/name
        target.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(v8/name,target)
    for src in (ROOT/'bridge').glob('*.py'):
        if src.stem in ('dashboard','start'):continue
        if rev<{'selector':32,'memory':33,'exits':34,'context':35,'learning':36,'league':37,'forward':37,'gate':40}.get(src.stem,0):continue
        shutil.copyfile(src,dest/'bridge'/src.name)
    for n in ['PLAN.json','saat.json','MIMARI.md','BASLA.cmd','MT5_BASLAT.cmd','KILAVUZ.txt']:
        shutil.copyfile(ROOT/n,dest/n)
    for data in (v8/'Veri').glob('*.csv.gz'):shutil.copyfile(data,dest/'V8/Veri'/data.name)
    import zipfile
    runtime=ROOT/'packaging/python.zip'
    assert hashlib.sha256(runtime.read_bytes()).hexdigest()=='4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3'
    with zipfile.ZipFile(runtime) as z:z.extractall(dest/'runtime')
    (dest/'runtime/python312._pth').write_bytes(b'python312.zip\r\n.\r\n..\\bridge\r\n')
    for p in (ROOT/'samples').glob('*'):
        if p.name=='data.json':continue
        if p.name.startswith('olay') and level<3:continue
        if p.name.startswith('islem') and level<6:continue
        (dest/'ornek').mkdir(exist_ok=True)
        shutil.copyfile(p,dest/'ornek'/p.name)
    for p in ['VERI.md']:
        if (ROOT/p).exists():
            doc=read(ROOT/p).split('@@')
            (dest/p).write_text(''.join(doc[:level+1]).replace('__V__',version),encoding='utf-8-sig',newline='\r\n')
    (dest/'DENEY.md').write_text(read(ROOT/'DENEY.md').replace('__V__',version),encoding='utf-8-sig',newline='\r\n')
if __name__=='__main__':
    rev=int(sys.argv[1].replace('.','')) if len(sys.argv)>1 else 40
    out=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'dist'/f'Lab_{rev//10}_{rev%10}'
    build(6,out,rev)
    print(out)
