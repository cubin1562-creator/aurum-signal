import unittest, time, math, tempfile
from pathlib import Path
import bot,feed,strategies
class V6(unittest.TestCase):
 def bars(self,step,t,volume=False):
  end=t//step*step
  return [dict(ts=end-(299-i)*step,open=3000+i*.1,high=3001+i*.1,low=2999+i*.1,close=3000.3+i*.1+math.sin(i)*.2,**({'volume':10+i%5} if volume else {})) for i in range(300)]
 def data(self,volume=False):
  t=int(time.time()*1000)//300000*300000;m=self.bars(300000,t,volume);p,_=feed.make_payload(m,self.bars(3600000,t),self.bars(14400000,t),bot.SYMBOL);return m,p
 def test_full_pipeline(self):
  m,p=self.data(); v,d,a,z=strategies.expanded(m,p);self.assertEqual(len(v),25);self.assertIsNone(v['Order Flow / Delta / CVD']);self.assertIsNone(v['VWAP Scalping']);self.assertTrue(all(x['low']<=x['high'] for x in z));
  old=bot.DB
  try:
   with tempfile.TemporaryDirectory() as tmp:
    bot.DB=Path(tmp)/'test.db';bot.init();r=bot.record(p,(v,d,a,z));self.assertEqual(len(r['signal']['votes']),33);self.assertEqual(r['signal']['total'],30);self.assertEqual(r['zones'],z)
  finally:bot.DB=old
 def test_real_optional_volume(self):
  m,p=self.data(True);v,d,a,z=strategies.expanded(m,p);self.assertIn(v['VWAP Scalping'],[-1,0,1]);self.assertIn('POC',d['Volume Profile (ước tính)']);self.assertIsNone(v['Order Flow / Delta / CVD'])
 def test_supertrend(self):
  m,p=self.data();self.assertEqual(strategies.supertrend(m)[0],1)
 def test_missing_votes(self):
  g,b,s=strategies.aggregate({'EMA 20/50':1,'Supertrend 10/3':None});self.assertEqual((b,s),(1,0))
