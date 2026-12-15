"""Loopback workspace. Archive runs never receive a live wallet/terminal object."""
import argparse, threading, json, time, sys, os, webbrowser, contextlib, traceback
import server,guardian,dashboard,recorder
from laboratory import research,REV,ROOT,V,CODE,registry
class Tasks:
    def __init__(self):
        self.status={'stage':'Hazır','n':0,'running':False}
        self.report=None;self.mutex=threading.RLock();self.go=threading.Event();self.go.set()
        self.live=None;self.connection='';self.connect=None
    def start(self,p):
        with self.mutex:
            if self.status['running']:raise recorder.Fault('Deney zaten çalışıyor')
            self.go.set();self.report=None
            self.status={'stage':'Hazırlanıyor','running':True,'n':0,'paused':False,'ts':time.time()}
            def tick(step,n):
                self.go.wait()
                self.status.update(stage=step,n=n,ts=time.time())
            def job():
                try:
                    r=research(p,tick);tick('Sonuç kontrolü',r['source']['m5'])
                    self.report=json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf8')
                    self.status.update(stage='Tamamlandı',running=False,id=r['run'],ts=time.time())
                except Exception as e:
                    if not isinstance(e,ValueError):traceback.print_exc()
                    self.status.update(stage='Hata',running=False,error=(str(e)[:200] if isinstance(e,ValueError) else 'Dosya veya hesaplama hatası'))
            threading.Thread(target=job,daemon=True).start()
    def handle(self,h,action,post):
        op=action.split('/')[-1]
        payload={}
        if post:
            n=int(h.headers.get('Content-Length','0'))
            if not 0<=n<=48000000:raise recorder.Fault('Dosya 48 MB sınırını aşıyor')
            if n:payload=json.loads(h.rfile.read(n))
            if not isinstance(payload,dict):raise ValueError()
            if op=='connect' and self.connect:self.connect()
            elif op=='start':self.start(payload)
            elif op in ('pause','resume'):
                if self.status['running']:
                    self.status['paused']=op=='pause'
                    if op=='pause':self.go.clear()
                    else:self.go.set()
            elif op=='scan' and self.live:self.live.command(payload)
            else:raise ValueError
        if op=='journal' and self.live:
            with self.live.lock:return h.output(200,self.live.s)
        if op=='result':
            if not self.report:raise recorder.Fault('Henüz sonuç yok')
            return h.output(200,self.report)
        return h.output(200,dict(**self.status,scan=self.live.view() if self.live else None,
                                  version=V,connection=self.connection,registry=registry(),code=CODE))

@contextlib.contextmanager
def one(path):
    path.mkdir(exist_ok=True,parents=True)
    with (path/'oturum.lock').open('a+b') as f:
        f.seek(0)
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--record',action='store_true')
    parser.add_argument('--no-browser',action='store_true')
    args=parser.parse_args()
    folder=ROOT/'veri_21'
    with one(folder):
        app=server.Lab(folder,archive_only=True)
        app.tasks=Tasks()
        app.update(stage='Yerel araştırma')
        worker=None
        with server.server(app) as srv:
            if not srv.ui:raise SystemExit('Arayüz bozuk. Yeni klasöre ayıkla.')
            srv.ui=srv.ui.replace(b'<script>\'use strict\';',b'<script>\'use strict\'; window.LAB_DESK=true;')
            url='http://'+srv.host+srv.prefix
            print(url,flush=True)
            def link():
                nonlocal worker
                with app.tasks.mutex:
                    if worker and worker.is_alive():return
                    def read_loop():
                        try:
                            import connector
                            if sys.platform!='win32':raise ValueError('Windows 11 x64 gerekli')
                            mt=connector.load(folder)
                            # Only an explicit reader connection starts exit-only recovery.
                            with contextlib.closing(recorder.db(app.path)) as c,c:
                                w=app.wallet.load(c)
                                if w['pos']:app.wallet.interrupt(w)
                                w['run']=False
                                app.wallet.save(c,w)
                            if REV>=37:
                                import forward
                                app.tasks.live=forward.Scanner(folder)
                            app.tasks.connection='Demo doğrulanıyor'
                            threading.Thread(target=guardian.watch,args=(app,),daemon=True).start()
                            app.update(stage='Demo doğrulanıyor')
                            app.run(mt)
                        except Exception as e:
                            app.tasks.connection='Bağlanamadı · Windows x64, internet ve MT5 kurulumunu kontrol et. '+type(e).__name__
                            print(app.tasks.connection,flush=True)
                    app.tasks.connection='Bağlanıyor'
                    worker=threading.Thread(target=read_loop,daemon=True);worker.start()
            if REV>=37:app.tasks.connect=link
            if args.record:link()
            print('PriceAction '+V+' | Bu pencere açık kaldığı sürece yerel hizmet çalışır. Ctrl+C ile durur.',flush=True)
            if not args.no_browser:threading.Thread(target=webbrowser.open,args=(url,),daemon=True).start()
            try:
                while not app.stop.is_set():srv.handle_request()
            except KeyboardInterrupt:pass
            finally:
                app.stop.set()
                if worker:worker.join(15)
                if app.tasks.live:app.tasks.live.close()
if __name__=='__main__':
    try:main()
    except OSError as e:
        print('Çalışma klasörü kilitli veya yazılamıyor. Açık kopyayı kapatın.',e)
        sys.exit(1)

