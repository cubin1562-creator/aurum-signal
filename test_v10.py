import unittest,tempfile
from pathlib import Path
from datetime import datetime,timezone
import paper
class V10(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/'paper.db';self.t=int(datetime(2026,12,2,3,tzinfo=timezone.utc).timestamp()*1000)
 def tearDown(self):self.tmp.cleanup()
 def b(self,i=0,**kw):return dict(dict(ts=self.t+i*300000,symbol='BTC/USD',open=100,high=100.5,low=99.5,close=100),**kw)
 def p(self,side='BUY'):
  sg=1 if side=='BUY' else -1;return dict(plan=dict(side=side,entry=100,sl=100-sg,tp1=100+sg,tp2=100+2*sg,tp3=100+3*sg))
 def runbar(self,i=0,scan=None,**kw):paper.process(self.db,self.b(i,**kw),scan or {},self.t+i*300000)
 def snap(self,i=0):return paper.snapshot(self.db,self.t+i*300000)
 def test_initial(self):self.assertEqual(self.snap()['balance'],10000)
 def test_tp(self):
  self.runbar(scan=self.p());self.runbar(1,high=101.5,close=101);self.assertEqual(self.snap(1)['position']['hit'],1);self.runbar(2,high=103.5,close=103);a=self.snap(2);self.assertIsNone(a['position']);self.assertEqual(a['wins'],1);self.assertGreater(a['realized'],0)
 def test_sl_first(self):
  self.runbar(scan=self.p());self.runbar(1,high=104,low=98);a=self.snap(1);self.assertEqual(a['losses'],1);self.assertLess(a['realized'],0)
 def test_sell(self):
  self.runbar(scan=self.p('SELL'));self.runbar(1,low=96,close=97);self.assertEqual(self.snap(1)['wins'],1)
 def test_duplicate(self):
  self.runbar(scan=self.p());self.runbar(scan=self.p());self.assertEqual(self.snap()['opened'],1)
 def test_rollover(self):
  self.runbar(scan=self.p());a=paper.snapshot(self.db,self.t+86400000);self.assertEqual(a['balance'],10000);self.assertIsNone(a['position']);self.assertEqual(a['last_report']['opened'],1)
 def test_stale(self):
  self.runbar(scan=self.p());self.assertIsNone(self.snap(3)['equity']);self.assertTrue(self.snap(3)['stale'])
 def test_gap(self):
  self.runbar(scan=self.p());self.runbar(2,open=99,low=98,high=100,close=99);self.assertIsNone(self.snap(2)['position']);self.assertIn('GAP',self.snap(2)['events'][0]['text'])
 def test_no_leverage(self):
  self.runbar(scan=self.p());p=self.snap()['position'];self.assertLessEqual(p['quantity']*p['entry'],10000)
 def test_unsupported(self):
  self.runbar(scan=self.p(),symbol='EUR/JPY');self.assertEqual(self.snap()['opened'],0)
 def test_daily_limit(self):
  with paper.transaction(self.db,self.t) as s:s['balance']=9799
  self.runbar(scan=self.p());self.assertEqual(self.snap()['opened'],0)
