from contextlib import closing
from pathlib import Path
import ast
import json
import sqlite3
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'bridge'))
import recorder as r
import paper as p
import strategy as st
import server

def embedded():
    text=(ROOT/'BASLA.html').read_text('utf8')
    return json.loads(text.split('id="sample8">',1)[1].split('</script>',1)[0])

def market_state():
    return dict(p.initial(p.DEFAULT.copy()),run=True)

def hit(d=1):
    return dict(d=d,k=1,amp=5,edge=100-d,pivot=100-d*4,close=100)

T=1768398300
MS=T*1000
def quote(ms,bid=4637.19,ask=None):
    return dict(ms=ms,bid=bid,ask=ask if ask is not None else bid+.2)

def seed(path,bars):
    with closing(r.db(path)) as c,c:
        c.executemany("insert into bars values('XAUUSD','M5',?,?,?,?,?,1,0,.2)",(b[:5] for b in bars if T-6*86400<=b[0]<T+3600))

class PaperMath(unittest.TestCase):
    def test_config_boundary(self):
        for bad in [(99,7,0),(100,-1,0),(100,7,8),(100,'nan',0),('inf',1,2),(100,1,.001)]:
            with self.assertRaises(r.Fault):p.config(*bad)
        self.assertEqual(p.config('100','0','0')['initial'],100)
    def test_long_flat_price_cost(self):
        s=market_state()
        p.enter(s,T,hit(),MS,100,100.2)
        self.assertEqual(s['pos']['oz'],5)
        self.assertEqual(s['pos']['sl'],95.5)
        self.assertAlmostEqual(s['pos']['entry'],100.25)
        x=p.settle(s['pos'],s['cfg'],100,100.2)
        self.assertEqual((x['slippage'],x['commission'],x['spread_cost'],x['net']),(.5,.35,1.,-1.85))
    def test_short_ask_triggers_and_gap(self):
        s=market_state()
        p.enter(s,T,hit(-1),MS,100,100.2)
        self.assertAlmostEqual(s['pos']['entry'],99.95)
        x=p.exit_tick(s,MS+1,104,105)
        self.assertEqual(x['reason'],'Stop')
        self.assertAlmostEqual(x['exit'],105.05)
        self.assertLess(x['r'],-1)
    def test_two_hour_time_exit(self):
        s=market_state()
        p.enter(s,T,hit(),MS,100,100.2)
        self.assertIsNone(p.exit_tick(s,MS+7199999,100,100.2))
        self.assertEqual(p.exit_tick(s,MS+7200000,100,100.2)['reason'],'Süre sonu')
    def test_risk_limited_and_wide_spread(self):
        for capital,b,a in [(100,100,100.2),(10000,100,101),(10000,100,100),(10000,98,98.2)]:
            s=market_state()
            s['balance']=capital
            p.enter(s,T,hit(),MS,b,a)
            self.assertIsNone(s['pos'])
    def test_daily_loss_not_entry_count(self):
        s=market_state()
        for i in range(6):
            t=MS+900000*i
            p.enter(s,t//1000,hit(),t,100,100.2)
            self.assertTrue(s['pos'])
            p.exit_tick(s,t+10,111,111.2)
        self.assertEqual(s['n'],6)
        s['balance']=9950.
        p.enter(s,T,hit(),MS+6000000,100,100.2)
        self.assertIsNone(s['pos'])
    def test_loss_pause(self):
        s=market_state()
        p.enter(s,T,hit(),MS,100,100.2)
        p.exit_tick(s,MS+100,95.5,95.7)
        p.enter(s,T,hit(),MS+1800000,100,100.2)
        self.assertIsNone(s['pos'])
        p.enter(s,T,hit(),MS+1800100,100,100.2)
        self.assertIsNotNone(s['pos'])
    def test_learn_only_prior_family_and_recover(self):
        s=market_state()
        s['history']['1']=[-1]*11
        p.enter(s,T,hit(),MS,100,100.2)
        self.assertEqual(s['pos']['learn'],1)
        p.exit_tick(s,MS+100,95.5,95.7)
        self.assertEqual(p.model(s,1)['factor'],.5)
        self.assertEqual(p.model(s,2)['factor'],1)
        p.enter(s,T,hit(),MS+1800200,100,100.2)
        self.assertEqual(s['pos']['oz'],2)
        self.assertEqual(s['pos']['samples'],12)
        for i in range(31):
            t=MS+1800200+86400000*i
            if not s['pos']:p.enter(s,t//1000,hit(),t,100,100.2)
            p.exit_tick(s,t+1,111,111.2)
        self.assertEqual(p.model(s,1)['factor'],1)
        self.assertEqual(len(s['history']['1']),30)
    def test_no_execution_interface(self):
        self.assertFalse(any(ROOT.rglob('*.mq5')))
        self.assertFalse(any(ROOT.rglob('*.ex5')))
        for file in (ROOT/'bridge').glob('*.py'):
            tree=ast.parse(file.read_text('utf8'))
            attrs={a.attr for a in ast.walk(tree) if isinstance(a,ast.Attribute)}
            self.assertFalse(attrs & {'order_send','order_check','positions_get','orders_get','account_balance','balance','equity','login_api','history_deals_get'})
            if file.name in ('paper.py','strategy.py'):
                self.assertNotIn('MetaTrader5',file.read_text('utf8'))

class PaperStream(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sample=embedded()
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.app=server.Lab(Path(self.temp.name))
        self.w=self.app.wallet
        seed(self.app.path,self.sample['bars'])
        self.w.command('start',now=MS-1000)
    def push(self,ms,bid=4637.19):
        return self.w.step(quote(ms,bid),ms,0)
    def test_v8_fixture_parity(self):
        for hour,count in [(0,30),(2,24),(3,25)]:
            ref=json.loads((Path(__file__).parent/f'v8_utc{hour}.json').read_text())
            got=list(st.scans(self.sample['bars'],hour*3600))
            self.assertEqual(len(got),ref['valid'])
            hits=[dict(t=t,**h) for t,h in got if h]
            self.assertEqual(len(hits),count)
            self.assertEqual(len(ref['hits']),count)
            for a,b in zip(hits,ref['hits']):
                for k in b:self.assertAlmostEqual(a[k],b[k],places=9)
    def test_no_leak_from_archive(self):
        for case,final in zip(self.sample['paper'],[9953.94,9962.96]):
            self.assertEqual(case['balance'],final)
            self.assertEqual(case['n'],23)
            self.assertEqual(case['wins'],9)
            self.assertAlmostEqual(sum(x['net'] for x in case['rows']),final-10000)
        self.assertEqual(self.w.read()['n'],0)
        self.assertEqual(self.w.read()['balance'],10000)
    def test_new_decision_and_no_repeat(self):
        self.assertIn('açıldı',self.push(MS))
        self.assertAlmostEqual(self.w.read()['pos']['entry'],4637.44)
        self.assertEqual(self.w.read()['pos']['oz'],1)
        self.push(MS,4600)
        self.assertIsNotNone(self.w.read()['pos'])
        self.push(MS+10,4622.79)
        self.push(MS+11)
        self.assertEqual(self.w.read()['balance'],9985.23)
        self.assertEqual(self.w.read()['rows'][0]['r'],-1)
        self.assertEqual(self.w.read()['n'],1)
        self.assertIsNone(self.w.read()['pos'])
    def test_intra_poll_stop_first(self):
        self.push(MS)
        with closing(r.db(self.app.path)) as c,c:
            for b in (4700,4621):
                c.execute("insert into quotes values('XAUUSD',?,?,?,0,0,1,1)",(MS+500,b,b+.2))
        self.push(MS+2000,4700)
        self.assertEqual(self.w.read()['rows'][0]['reason'],'Stop')
    def test_tick_gap_excluded(self):
        self.push(MS)
        self.push(MS+16000,4668)
        s=self.w.read()
        self.assertFalse(s['run'])
        self.assertEqual((s['excluded'],s['interruptions'],s['models'][1]['n']),(1,1,0))
    def test_stale_future_and_late(self):
        for diff in (-1,12001):
            self.w.step(quote(MS),MS+diff,0)
            self.assertFalse(self.w.read()['pos'])
        self.push(MS+45001)
        self.assertIsNone(self.w.read()['pos'])
    def test_no_past_entries(self):
        self.w.command('pause')
        self.w.command('start',now=MS+1000)
        self.push(MS+1100)
        self.assertIsNone(self.w.read()['pos'])
    def test_pause_and_next_tick_flat(self):
        self.push(MS)
        self.w.command('pause')
        self.w.command('flat',now=MS+2000)
        self.push(MS+1000)
        self.assertTrue(self.w.read()['pos'])
        self.push(MS+2100)
        self.assertEqual(self.w.read()['excluded'],1)
        self.assertEqual(self.w.read()['rows'][0]['reason'],'Elle kapatıldı')
        self.assertFalse(self.w.active())
    def test_restart_during_trade(self):
        self.push(MS)
        self.w=p.Wallet(self.app.path)
        self.assertFalse(self.w.read()['run'])
        self.assertTrue(self.w.read()['pos']['gap'])
        self.push(MS+500,4670)
        self.assertEqual(self.w.read()['n'],1)
        self.assertEqual(self.w.read()['excluded'],1)
        self.assertEqual(p.Wallet(self.app.path).read()['balance'],self.w.read()['balance'])
    def test_atomic_rollback(self):
        self.push(MS)
        with closing(r.db(self.app.path)) as c,c:
            c.execute("CREATE TRIGGER stopwrite BEFORE INSERT ON ledger BEGIN SELECT RAISE(ABORT,'test'); END")
        with self.assertRaises(sqlite3.IntegrityError):self.push(MS+2000,4700)
        self.assertTrue(self.w.read()['pos'])
        self.assertEqual(self.w.read()['balance'],10000)
        self.assertEqual(self.w.read()['n'],0)
    def test_isolation_and_double_start(self):
        with self.assertRaises(r.Fault):self.w.command('start')
        with self.assertRaises(r.Fault):self.app.journal(True)
        for cmd in ('demo','live','fund','order','reset'):
            with self.assertRaises(r.Fault):self.w.command(cmd)
    def test_mark_to_bid_ask(self):
        self.push(MS)
        self.app.update(quotes={'XAUUSD':quote(int(p.time.time()*1000))},clock={'active':True})
        self.assertAlmostEqual(self.app.paper_view()['mark'],-.37)
        self.app.update(error='offline')
        self.assertIsNone(self.app.paper_view()['mark'])

