import ast, pathlib, unittest, threading, time, tempfile, sys, json, urllib.request as http
from contextlib import closing
from types import SimpleNamespace as Obj
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'bridge'))
import recorder as r
import server as s
if s.LEVEL>=2:import guardian as g

def bar(t):
    return dict(time=t,open=10,high=12,low=9,close=11,tick_volume=8,real_volume=0,spread=5)
def tick(t):
    return dict(time_msc=t*1000,bid=9.9,ask=10,last=0,volume_real=0,flags=2)
class Mock:
    COPY_TICKS_ALL=-1
    def __init__(self):
        self.a=Obj(login=7,server='TestDemo',trade_mode=0)
        self.connected=True;self.switch=False;self.now=int(time.time())
        for f,k in r.FRAMES.items():setattr(self,'TIMEFRAME_'+f,k)
    def account_info(self):return self.a
    def terminal_info(self):return Obj(connected=self.connected)
    def initialize(self,timeout):return True
    def symbol_info(self,symbol):return Obj(point=.01)
    def symbol_select(self,*x):return True
    def symbol_info_tick(self,symbol):return Obj(**tick(self.now))
    def shutdown(self):pass
    def copy_ticks_range(self,s,a,b,flags):
        if self.switch:self.a.login=8
        return [tick(self.now-1)]*2
    def copy_rates_from_pos(self,s,f,i,n):
        assert i==1
        return [bar(self.now-f),bar(self.now)]
    def copy_rates_range(self,s,f,a,b):
        return [bar(int(a.timestamp())),bar(int(b.timestamp()))]
class Case(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='Lab Türkçe ')
        self.addCleanup(self.tmp.cleanup)
        self.app=s.Lab(pathlib.Path(self.tmp.name));self.mt=Mock()
        self.reader=r.Reader(self.mt,self.app.path)
        self.reader.connect()
    def cnt(self,table):
        with closing(r.db(self.app.path)) as c:return c.execute('select count(*) from '+table).fetchone()[0]
    def test_read_only_adapter(self):
        calls={x.attr for x in ast.walk(ast.parse((root/'bridge/recorder.py').read_text('utf8'))) if isinstance(x,ast.Attribute)}
        self.assertFalse(calls.intersection({'login_api','order_send','order_check','positions_get','orders_get'}))
    def test_idempotent_multiplicity(self):
        self.reader.poll(self.mt.now)
        self.assertEqual(self.cnt('quotes'),4)
        self.assertEqual(self.cnt('bars'),12)
        self.assertEqual(self.reader.poll(self.mt.now)[1],0)
        self.assertEqual(self.app.snapshot('XAUUSD','M5',10,0,4102444800)['rows'][0][-1],.05)
    def test_prevent_live(self):
        for state in [1,2,99]:
            self.mt.a.trade_mode=state
            with self.assertRaises(r.Fault):self.reader.poll(self.mt.now)
        self.assertEqual(self.cnt('bars'),0)
    def test_account_switched_mid_poll(self):
        self.mt.switch=True
        with self.assertRaises(r.Fault):self.reader.poll(self.mt.now)
        self.assertEqual(self.cnt('quotes'),0)
    def test_disconnect(self):
        self.mt.connected=False
        with self.assertRaises(r.Fault):self.reader.poll(self.mt.now)
    def test_missing_tick_api(self):
        self.mt.copy_ticks_range=lambda *x:None
        with self.assertRaises(r.Fault):self.reader.poll(self.mt.now)
        self.assertEqual(self.cnt('bars'),0)
    def test_reopen(self):
        self.reader.poll(self.mt.now)
        r.create(self.app.path)
        self.assertEqual(self.cnt('bars'),12)
        with self.assertRaises(r.Fault):r.commit(self.app.path,'other',[])
    def test_reconnection_recovers(self):
        self.mt.connected=False
        self.reader.close()
        with self.assertRaises(r.Fault):self.reader.connect()
        self.mt.connected=True
        self.reader.connect()
        self.assertGreater(self.reader.poll(self.mt.now)[1],0)
    def test_rollback(self):
        with self.assertRaises(r.sqlite3.ProgrammingError):
            r.commit(self.app.path,'TestDemo', [('XAUUSD','M5',0,1,[('XAUUSD','M5',1,1,1,1,1,1,1,1),('bad',)],0)])
        self.assertEqual(self.cnt('bars'),0)
    def test_structured_mt5_types(self):
        import numpy as np
        quote=np.array([(123456,1.3,1.4,0.,0.,3)],dtype=[('time_msc','i8'),('bid','f8'),('ask','f8'),('last','f8'),('volume_real','f8'),('flags','u4')])
        good,bad=r.parse_rows(quote,'EURUSD','tick',123,124,125,.00001)
        self.assertEqual(good,[('EURUSD',123456,1.3,1.4,0.,0.,3,1)])
        self.assertEqual(bad,0)
        candles=np.array([(100,1.,2.,1.,1.,11,0,7)],dtype=[('time','i8'),('open','f8'),('high','f8'),('low','f8'),('close','f8'),('tick_volume','u8'),('real_volume','u8'),('spread','i4')])
        good,bad=r.parse_rows(candles,'EURUSD','M1',0,200,200,.00001)
        self.assertEqual(bad,0)
        self.assertAlmostEqual(good[0][-1],.00007)
    def test_endpoints(self):
        self.reader.poll(self.mt.now)
        with s.server(self.app) as srv:
            th=threading.Thread(target=srv.serve_forever,args=(.02,),daemon=True);th.start()
            try:
                host='http://'+srv.host;base=host+srv.prefix
                with http.urlopen(base) as f:self.assertIn(b'Research Lab',f.read())
                self.assertEqual(len(json.load(http.urlopen(base+'data'))['rows']),1)
                self.assertEqual(len(http.urlopen(base+'ticks.csv').read().splitlines()),3)
                for path in [host+'/',base+'data?symbol=bad',base+'../SQLite']:
                    with self.assertRaises(http.HTTPError):http.urlopen(path)
                for origin in ['https://other.example',host]:
                    req=http.Request(base+'stop',method='POST',headers={'X-Lab':'1','Origin':origin})
                    if origin!=host:
                        with self.assertRaises(http.HTTPError):http.urlopen(req)
                        self.assertFalse(self.app.stop.is_set())
                    else:self.assertTrue(json.load(http.urlopen(req))['ok'])
            finally:srv.shutdown();th.join()
    def test_invalid_bars(self):
        rows=[bar(100),dict(bar(101),low=15),dict(bar(102),close=float('nan')),bar(990)]
        keep,bad=r.parse_rows(rows,'XAUUSD','M1',0,1000,1000,.1)
        self.assertEqual((len(keep),bad),(1,2))
    def test_invalid_spreads(self):
        bad=[dict(tick(55),ask=1),dict(tick(55),ask=float('inf'))]
        self.assertEqual(r.parse_rows(bad,'XAUUSD','tick',0,100,100,.1),([],2))
    def test_background(self):
        th=threading.Thread(target=self.app.run,args=(self.mt,),daemon=True)
        th.start()
        for i in range(200):
            if self.app.state()['last']:break
            time.sleep(.01)
        self.app.stop.set();th.join(3)
        self.assertFalse(th.is_alive());self.assertTrue(self.app.state()['last'])
    if s.LEVEL>=1:
        def test_queue(self):
            self.reader.poll(self.mt.now)
            self.app.schedule(7,False)
            with self.assertRaises(r.Fault):self.app.schedule(7,False)
            while self.app.queue:self.app.process(self.reader)
            self.assertEqual(self.app.state()['history']['added'],12)
            self.assertEqual(self.cnt('checks'),12)
        def test_ticks_backfill(self):
            self.app.schedule(1,True)
            self.assertEqual(len(self.app.queue),192)
            with self.assertRaises(ValueError):self.app.schedule(7,True)
        def test_empty_chunks(self):
            self.reader.poll(self.mt.now)
            self.mt.copy_rates_range=lambda *x:[]
            self.app.schedule(1,False);self.app.process(self.reader)
            self.assertEqual(self.app.state()['history']['empty'],1)
        def test_history_no_holes_between_requests(self):
            chunks=[(a,b) for sym,f,a,b in r.jobs(self.mt.now,365) if sym=='XAUUSD' and f=='M1']
            self.assertTrue(all(a[1]==b[0] for a,b in zip(chunks,chunks[1:])))
            self.assertEqual(sum(b-a for a,b in chunks),365*86400)
    if s.LEVEL>=2:
        def test_health(self):
            st=self.app.state();now=time.time()
            self.assertFalse(g.problems(st,now,2**30,0))
            st['quotes']={'EURUSD':{'ms':(now-200)*1000}}
            self.assertEqual(len(g.problems(st,now+120,1,22)),5)
        def test_future(self):
            st=self.app.state();st['quotes']={'X':{'ms':(time.time()+300)*1000}}
            self.assertEqual(len(g.problems(st,time.time(),2**30,0)),1)
        def test_watch(self):
            self.app.update(error='deneme')
            th=threading.Thread(target=g.watch,args=(self.app,),daemon=True)
            th.start()
            for _ in range(100):
                if self.cnt('events'):break
                time.sleep(.01)
            self.app.stop.set();th.join(3)
            self.assertEqual(self.app.state()['alerts'],['deneme'])
class Shifted(Mock):
    """All methods speak raw server time, including the query bounds."""
    def __init__(self,hours):
        super().__init__()
        self.now=1797254400 # 2026-12-14 13:20 UTC
        self.shift=hours*3600
        self.extra=0; self.phase=0; self.offsets=[]
    def symbol_info_tick(self,symbol):
        q=tick(self.now+self.shift+(self.extra if symbol=='EURUSD' else 0))
        q['time_msc']+=217
        return Obj(**q)
    def copy_rates_from_pos(self,s,f,i,n):
        raw=self.now+self.shift
        if i==0:
            assert f==60 and n==1
            return [bar(raw-raw%60+self.phase)]
        assert i==1
        return [bar(raw-f),bar(raw)]
    def copy_rates_range(self,s,f,a,b):
        self.offsets.append((int(a.timestamp()),int(b.timestamp())))
        return [bar(int(a.timestamp())),bar(int(b.timestamp()))]
    def copy_ticks_range(self,s,a,b,flags):
        lo,hi=int(a.timestamp()),int(b.timestamp())
        self.offsets.append((lo,hi))
        return [dict(tick(i),time_msc=i*1000+217) for i in range(lo,hi) if i<=self.now+self.shift]

class TestTime(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=pathlib.Path(self.tmp.name)/'demo.sqlite3';r.create(self.path)
    def start(self,hours):
        self.mt=Shifted(hours); self.io=r.Reader(self.mt,self.path);self.io.connect()
    def one(self):
        self.mt.now+=2
        return self.io.poll(self.mt.now)
    def wait_two(self):
        for _ in range(2):
            with self.assertRaises(r.Sampling):self.one()
    def row(self,query):
        with closing(r.db(self.path)) as c:return c.execute(query).fetchone()
    def verify_shift(self,hours):
        self.start(hours)
        self.wait_two()
        self.assertEqual(self.row('select count(*) from quotes')[0],0)
        q,n,bad=self.one()
        self.assertEqual(bad,0);self.assertGreater(n,0)
        self.assertEqual(q['EURUSD']['ms'],self.mt.now*1000+217)
        self.assertEqual(self.io.clock.shift,hours*3600)
        self.assertIn((self.mt.now+hours*3600-62,self.mt.now+hours*3600),self.mt.offsets)
        self.assertEqual(self.row('select max(ms) from quotes')[0],self.mt.now*1000-783)
        self.assertEqual(self.row("select max(t) from bars where frame='M1'")[0],self.mt.now-60)
        self.assertEqual(self.row('select count(*) from bars')[0],10 if self.mt.now-r.week_start(self.mt.now)<86400 else 12)
        self.assertEqual(self.row('select shift from clock_log')[0],hours*3600)
        self.assertEqual(self.io.poll(self.mt.now)[1],0)
        state=dict(error='',beat=self.mt.now,ok=self.mt.now,quotes=q)
        self.assertEqual(g.problems(state,self.mt.now+1,2**31,1),[])
        self.assertEqual(len(g.problems(state,self.mt.now+130,2**31,1)),4)
    def test_plus_two(self):self.verify_shift(2)
    def test_plus_three(self):self.verify_shift(3)
    def test_minus_four(self):self.verify_shift(-4)
    def test_unchanged(self):
        self.start(2)
        stale=self.mt.now+7200
        self.mt.symbol_info_tick=lambda s:Obj(**tick(stale))
        for _ in range(6):
            with self.assertRaises(r.Sampling):self.one()
        self.assertIsNone(self.io.clock.shift)
    def test_mixed(self):
        self.start(2);self.mt.extra=3600
        self.wait_two();self.wait_two()
        self.assertIsNone(self.io.clock.shift)
    def test_market_closed(self):
        self.start(-48)
        self.wait_two()
        self.assertIsNone(self.io.clock.shift)
    def test_m1_desync(self):
        self.start(2);self.mt.phase=-7200
        self.wait_two()
        with self.assertRaisesRegex(r.Sampling,'M1'):self.one()
        self.assertIsNone(self.io.clock.shift)
    def test_tick_desync(self):
        self.start(2);self.mt.copy_ticks_range=lambda *a:[]
        self.wait_two()
        with self.assertRaisesRegex(r.Sampling,'geçmişi'):self.one()
    def test_non_hour_skew(self):
        self.start(0);self.mt.shift=89
        self.wait_two();self.wait_two()
        self.assertIsNone(self.io.clock.shift)
    def test_no_unverified_history(self):
        self.start(2)
        with self.assertRaises(r.Sampling):self.io.backfill(('XAUUSD','M5',self.mt.now-600,self.mt.now))
        self.assertEqual(self.row('select count(*) from bars')[0],0)
    def test_history_windows(self):
        self.start(2);self.wait_two();self.one()
        now=self.mt.now
        start=now-7200
        from unittest.mock import patch
        with patch('recorder.time.time',return_value=now):
            self.io.backfill(('XAUUSD','M1',start,now))
            self.assertEqual(self.mt.offsets[-1],(start+7200,now+7200))
            self.assertEqual(self.row("select min(t) from bars where frame='M1'")[0],start)
            old=now-7*86400
            self.io.backfill(('XAUUSD','M1',old,old+600))
            self.assertEqual(self.row("select min(t) from bars where frame='M1'")[0],start)
            self.assertEqual(self.row("select min(t) from held_bars where frame='M1'")[0],old+7200)
    def test_new_week_calibration(self):
        self.start(2);self.wait_two();self.one()
        self.mt.now+=7*86400
        self.mt.shift=10800
        self.wait_two();self.one()
        self.assertEqual(self.row('select count(*) from clock_log')[0],2)
    def test_reject_jump_within_week(self):
        self.start(2);self.wait_two();self.one()
        self.mt.shift=10800
        self.wait_two()
        with self.assertRaisesRegex(r.Fault,'haftada'):self.one()
        self.assertEqual(self.row('select shift from clock_log')[0],7200)


class TestDemoLog(unittest.TestCase):
    def setUp(self):
        import pa8
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=pathlib.Path(self.tmp.name)
        self.mt=Mock()
        self.mt.a.currency='USD'
        self.mt.terminal_info=lambda:Obj(connected=True,data_path=str(self.base))
        self.app=s.Lab(self.base)
        self.reader=r.Reader(self.mt,self.app.path)
        self.reader.connect()
        self.path=self.base/'MQL5'/'Files'/pa8.name_for('TestDemo',7)
        self.path.parent.mkdir(parents=True)
        self.data=(root/'V8/Kanit/akis_ornek.csv').read_text().replace('ARCHIVE8,','PA8,')
        self.path.write_text(self.data)
        self.app.update(clock={'active':True})
    def test_known_id(self):
        self.assertEqual(self.path.name,'AltinPA8_1427763554.csv')
    def test_opt_in(self):
        self.app.demo_read(self.reader)
        self.assertIsNone(self.app.journal(True)['csv'])
        self.app.demo_read(self.reader)
        self.assertEqual(self.app.journal(True)['csv'],self.data)
        self.app.journal(False)
        self.assertIsNone(self.app.v8log)
    def test_other_account(self):
        self.path.rename(self.path.with_name('AltinPA8_99.csv'))
        self.assertIsNone(s.read_demo(self.reader)[0])
    def test_non_usd(self):
        self.mt.a.currency='TRY'
        self.assertIsNone(s.read_demo(self.reader)[0])
    def test_live_gate(self):
        self.mt.a.trade_mode=2
        with self.assertRaises(r.Fault):s.read_demo(self.reader)
    def test_file_busy(self):
        self.path.write_text(self.data.rstrip())
        self.assertIsNone(s.read_demo(self.reader)[0])
    def test_archive_blocked(self):
        self.path.write_text(self.data.replace('PA8,','ARCHIVE8,'))
        self.assertIsNone(s.read_demo(self.reader)[0])
    def test_connection_expiry(self):
        self.app.journal(True)
        self.app.demo_read(self.reader)
        self.app.update(ok=time.time()-60)
        self.assertIsNone(self.app.journal(True)['csv'])
    def test_freeze(self):
        self.app.journal(True);self.app.demo_read(self.reader)
        self.app.freeze.set()
        self.assertIsNone(self.app.journal(True)['csv'])


class Recovery(unittest.TestCase):
    def test_primary(self):
        self.assertEqual(s.dashboard.load(root),(root/'BASLA.html').read_bytes())
    def test_corrupted_primary(self):
        with tempfile.TemporaryDirectory() as temp:
            path=pathlib.Path(temp)
            (path/'bridge').mkdir()
            (path/'BASLA.html').write_bytes(b'<!doctype html>wrong</html>')
            (path/'bridge/panel.gz').write_bytes((root/'bridge/panel.gz').read_bytes())
            self.assertEqual(s.dashboard.load(path),(root/'BASLA.html').read_bytes())
    def test_help_page_when_both_unavailable(self):
        with tempfile.TemporaryDirectory() as temp:
            path=pathlib.Path(temp)
            with s.server(s.Lab(path/'data'),path) as srv:
                th=threading.Thread(target=srv.handle_request,daemon=True);th.start()
                with self.assertRaises(http.HTTPError) as err:http.urlopen('http://'+srv.host+srv.prefix)
                self.assertEqual(err.exception.code,503)
                self.assertEqual(err.exception.headers.get_content_type(),'text/html')
                self.assertIn('Tümünü ayıkla',err.exception.read().decode())
                th.join()

from test_wallet import PaperStream, PaperMath
if __name__=='__main__':unittest.main(verbosity=2)

