"""Local dashboard service. Each process has a random path and a single MT5 reader."""
import collections
import csv
import io
import json
import os
import secrets
import sqlite3
import threading
import time
import webbrowser
import dashboard
from contextlib import closing
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit,parse_qs

from pa8 import read_demo
from paper import Wallet, settle
from recorder import SYMBOLS,FRAMES,BAR,TICK,Reader,Sampling,Fault,create,db,jobs,event

ROOT=Path(__file__).resolve().parent.parent
LEVEL=6
if LEVEL>=2:
    import guardian

class Lab:
    def __init__(self,folder,*,archive_only=False):
        folder.mkdir(parents=True,exist_ok=True)
        self.path=folder/'lab.sqlite3'
        create(self.path)
        self.wallet=Wallet(self.path,archive_only=archive_only)
        self.stop=threading.Event()
        self.freeze=threading.Event()
        self.lock=threading.RLock()
        self.queue=collections.deque()
        self.v8until=0
        self.v8log=None
        self.v8message='Günlük bekleniyor.'
        now=time.time()
        self.info=dict(clock={},beat=now,ok=now,quotes={},alerts=[],error='',last=0,
                       history={},free=None,inserted=0,bad=0,stage='Bağlanıyor')
    def state(self):
        with self.lock:return dict(self.info)
    def update(self,**kw):
        with self.lock:self.info.update(kw)
    def demo_read(self,reader):
        with self.lock:
            if time.monotonic()>self.v8until or self.wallet.active():
                self.v8log=None
                return
        data,message=read_demo(reader)
        with self.lock:
            if time.monotonic()<=self.v8until:
                self.v8log=data
                self.v8message=message
    def journal(self,enabled):
        with self.lock:
            if enabled and self.wallet.active():
                raise Fault('Sanal cüzdan çalışırken V8 günlüğü izlenmez.')
            now=time.monotonic()
            expired=now>self.v8until
            if expired or not enabled:
                self.v8log=None;self.v8message='Okuyucu bekleniyor.'
            self.v8until=now+12 if enabled else 0
            healthy=(not self.stop.is_set() and not self.freeze.is_set() and
                     not self.info['error'] and self.info['clock'].get('active') and
                     abs(time.time()-self.info['ok'])<12)
            return dict(csv=self.v8log if healthy else None,
                        message=self.v8message if healthy else 'Demo bağlantısı veya saat doğrulaması bekleniyor.')
    def paper_view(self,all_rows=False):
        w=self.wallet.read(all_rows)
        x=self.state()
        quote=x['quotes'].get('XAUUSD')
        now=int(time.time()*1000)
        fresh=bool(not (x['error'] or self.stop.is_set() or self.freeze.is_set())
                   and x['clock'].get('active') and quote and 0<=now-quote['ms']<=12000)
        mark=settle(w['pos'],w['cfg'],quote['bid'],quote['ask'])['net'] if fresh and w['pos'] else None
        return dict(**w,fresh=fresh,mark=mark,quote=quote if fresh else None)
    def paper_command(self,cmd,q):
        if self.stop.is_set() or self.freeze.is_set():
            raise Fault('Yerel hizmet duraklatıldı.')
        with self.lock:
            self.wallet.command(cmd,{k:q.get(k) for k in ('initial','fee','slip')})
            self.v8until=0
            self.v8log=None
        return self.paper_view()
    def schedule(self,days,ticks):
        if LEVEL<1 or (ticks and days!=1):raise ValueError
        with self.lock:
            if self.queue:raise Fault('Geçmiş aktarımı sürüyor.')
            self.queue.extend(jobs(int(time.time()),days,ticks))
            self.update(history=dict(total=len(self.queue),done=0,added=0,empty=0,failed=0,rejected=0))
    def process(self,reader):
        with self.lock:
            if not self.queue:return
            job=self.queue[0]
        failed=added=bad=0;count=None
        try:count,added,bad=reader.backfill(job)
        except Sampling:raise
        except Fault as exc:
            reader.check()  # Never continue this loop under a changed identity
            failed=1
            event(self.path,'geçmiş',str(exc))
        with self.lock:
            self.queue.popleft()
            h=self.info['history'].copy()
            h.update(done=h['done']+1,added=h['added']+added,empty=h['empty']+int(count==0),
                     failed=h['failed']+failed,rejected=h['rejected']+bad)
            self.update(history=h)
    def run(self,api):
        r=Reader(api,self.path)
        first=True; previous=''; next_poll=0; last_shift=None
        try:
            while not self.stop.is_set():
                now=int(time.time())
                self.update(beat=now)
                if self.freeze.is_set():
                    self.update(stage='Disk bekleniyor')
                    self.stop.wait(2); continue
                try:
                    if not r.connected or previous:r.connect()
                    if now>=next_poll or next_poll-now>4:
                        quotes,n,bad=r.poll(now,include_current=True)
                        if hasattr(self,'tasks') and self.tasks.live:
                            self.tasks.live.step(r,quotes['XAUUSD'],self.path)
                        notice=self.wallet.step(quotes['XAUUSD'],int(time.time()*1000),r.clock.shift)
                        if notice:guardian.notice(notice)
                        next_poll=now+2
                        st=self.state()
                        if last_shift!=r.clock.shift:
                            last_shift=r.clock.shift
                            msg=f'İki sembol için ölçülen fark {last_shift//3600:+d} saat. Kayıt zamanı UTC.'
                            event(self.path,'saat',msg)
                            print(msg,flush=True)
                        self.update(clock=r.clock.report.copy(),ok=time.time(),last=now,quotes=quotes,error='',stage='Demo kayıt',
                                    inserted=st['inserted']+n,bad=st['bad']+bad)
                        self.demo_read(r)
                        if first and LEVEL>=1:
                            with closing(db(self.path)) as c:
                                new=c.execute('select count(*) from checks where frame!=?',('tick',)).fetchone()[0]==0
                            if new and not st['history']:self.schedule(7,False)
                        first=False
                        if previous:event(self.path,'normal','Demo bağlantısı yeniden kuruldu.')
                        previous=''
                    if self.queue:self.process(r)
                    self.stop.wait(0.11 if self.queue else 0.65)
                except Sampling as exc:
                    with self.lock:self.v8log=None
                    self.update(stage='Saat ölçülüyor',clock=r.clock.report.copy(),quotes={},error='')
                    next_poll=0
                    self.stop.wait(2)
                except Exception as exc:
                    with self.lock:self.v8log=None
                    msg=str(exc) if isinstance(exc,Fault) else 'Okuma başarısız · '+type(exc).__name__
                    self.update(stage='Kayıt durakladı',error=msg,quotes={},clock=dict(r.clock.report,active=False))
                    if msg!=previous:
                        try:event(self.path,'hata',msg)
                        except sqlite3.Error:pass
                        print(msg,flush=True)
                    if hasattr(self,'tasks') and self.tasks.live:self.tasks.live.fault(msg)
                    previous=msg; r.close()
                    self.stop.wait(5)
        finally:r.close()
    def snapshot(self,s,f,limit,lo,hi):
        with closing(db(self.path)) as c:
            rows=c.execute('select t,o,h,l,c,ticks,real,spread from bars where symbol=? and frame=? and t>=? and t<? order by t desc limit ?',
                           (s,f,lo,hi,limit)).fetchall()[::-1]
            totals=c.execute('select count(*),min(t),max(t) from bars where symbol=? and frame=?',(s,f)).fetchone()
            held=c.execute('select exists(select 1 from held_bars) or exists(select 1 from held_quotes)').fetchone()[0]
            events=c.execute('select t,kind,msg from events order by id desc limit 12').fetchall()
            checks=c.execute('select symbol,frame,start,end,received,written,rejected,first,last from checks order by id desc limit 25').fetchall()
        return dict(**self.state(),held=bool(held),rows=rows,totals=totals,events=events,checks=checks,now=time.time())

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def output(self,code,body,kind='application/json'):
        if not isinstance(body,bytes):body=json.dumps(body,allow_nan=False).encode()
        self.send_response(code)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)
    def dispatch(self,post=False):
        srv=self.server; app=srv.app
        u=urlsplit(self.path)
        if (self.headers.get('Host')!=srv.host or not u.path.startswith(srv.prefix)
            or (post and (self.headers.get('Origin')!='http://'+srv.host or self.headers.get('X-Lab')!='1'))):
            return self.output(403,{})
        action=u.path[len(srv.prefix):]
        if hasattr(app,'tasks'):
            if action.startswith('lab/'):return app.tasks.handle(self,action,post)
            if action=='paper' and post:raise Fault('Eski sanal cüzdan yalnız arşiv ve çıkış takibi için açık.')

        q={k:v[-1] for k,v in parse_qs(u.query).items()}
        if post:
            if action=='paper':return self.output(200,app.paper_command(q.get('cmd'),q))
            if action=='v8log':return self.output(200,app.journal(q.get('on')=='1'))
            if action=='stop':
                try:
                    self.output(200,{'ok':True})
                    self.wfile.flush()
                finally:
                    app.stop.set()
                return
            elif action=='notice' and LEVEL>=2:guardian.notice('Research Lab · bildirim denemesi')
            elif action=='history':app.schedule(int(q['days']),q.get('ticks')=='1')
            else:raise ValueError
            return self.output(200,{'ok':True})
        if action=='paper':return self.output(200,app.paper_view(q.get('all')=='1'))
        if not action:return self.output(200 if srv.ui else 503,srv.ui or dashboard.HELP,'text/html')
        s=q.get('symbol','XAUUSD'); f=q.get('frame','M5')
        if s not in SYMBOLS or f not in FRAMES:raise ValueError
        lo=int(q.get('from',0)); hi=int(q.get('until',4102444800))
        if not 0<=lo<hi<=4102444800:raise ValueError
        if action=='status':return self.output(200,app.snapshot(s,f,0,lo,hi))
        if action=='data':return self.output(200,app.snapshot(s,f,50000,lo,hi))
        if action in ('bars.csv','ticks.csv','raw-bars.csv','raw-ticks.csv'):
            tick=action.endswith('ticks.csv')
            held=action.startswith('raw-')
            prefix='held_' if held else ''
            with closing(db(app.path)) as c:
                rows=(c.execute('select * from '+prefix+'quotes where symbol=? and ms>=? and ms<? order by ms,bid,ask,last,vol,flags,ordinal',(s,lo*1000,hi*1000))
                    if tick else c.execute('select * from '+prefix+'bars where symbol=? and frame=? and t>=? and t<? order by t',(s,f,lo,hi)))
                self.send_response(200)
                self.send_header('Content-Type','text/csv; charset=utf-8')
                self.send_header('Cache-Control','no-store')
                self.send_header('Content-Disposition','attachment; filename="'+s+'_'+f+'_'+action+'"')
                self.end_headers()
                buf=io.StringIO(); w=csv.writer(buf)
                header=TICK if tick else BAR
                if held:header=header.replace(',ms,',',mt5_ms,').replace(',t,',',mt5_t,')
                w.writerow(header.split(','))
                for row in rows:
                    w.writerow(row)
                    if buf.tell()>65536:
                        self.wfile.write(buf.getvalue().encode());buf.seek(0);buf.truncate()
                self.wfile.write(buf.getvalue().encode())
            return
        self.output(404,{})
    def handle_lab(self,post):
        try:self.dispatch(post)
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
        except (ValueError,KeyError,Fault) as exc:self.output(400,{'error':str(exc) if isinstance(exc,Fault) else 'Geçersiz istek'})
        except (sqlite3.Error,OSError) as exc:
            print('Yerel veri erişimi',type(exc).__name__,getattr(exc,'sqlite_errorname',''),flush=True)
            self.output(503,{'error':'Yerel veri okunamadı. Yazma iznini ve açık ikinci Lab kopyasını kontrol et.'})
    def do_POST(self):self.handle_lab(True)
    def do_GET(self):self.handle_lab(False)

def server(app,root=ROOT):
    srv=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    srv.ui=dashboard.load(root)
    srv.app=app; srv.prefix='/'+secrets.token_hex(24)+'/'
    srv.host='127.0.0.1:'+str(srv.server_port)
    srv.timeout=.5
    return srv

if __name__=='__main__':
    import desk
    desk.main()
