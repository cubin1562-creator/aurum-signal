import unittest,time,math,tempfile,os
from pathlib import Path
import bot,feed,strategies
from test_bot import sample
class V5(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();bot.DB=Path(self.tmp.name)/'v5.db';bot.init();self.t=int(time.time()*1000)-1000
 def tearDown(self): self.tmp.cleanup()
 def test_targets_buy(self):
  p=bot.record(sample(self.t))['plan'];self.assertEqual((p['entry'],p['sl'],p['tp1'],p['tp2'],p['tp3']),(3584,3581,3587,3590,3593))
 def test_targets_sell(self):
  p=sample(self.t);p.update(ema20=3580,ema50=3590,rsi=39,macd=-2,macd_signal=-1,h1_close=3580,h1_ema=3590,h4_close=3580,h4_ema=3590,fvg=-1,fib=3590,break_high=3600,break_low=3585,bb_upper=3600,bb_lower=3580);q=bot.record(p)['plan'];self.assertEqual((q['sl'],q['tp1'],q['tp2'],q['tp3']),(3587,3581,3578,3575))
 def test_advanced(self):
  t=(self.t//300000)*300000
  def series(step):
   end=t//step*step;return [dict(ts=end-(299-i)*step,open=3000+i*.1,high=3001+i*.1,low=2999+i*.1,close=3000.3+i*.1+math.sin(i)*.2) for i in range(300)]
  m=series(300000);p,h=feed.make_payload(m,series(3600000),series(14400000),bot.SYMBOL);a=strategies.extras(m,p);r=bot.record(p,a);self.assertEqual(len(r['signal']['votes']),24);self.assertEqual(len(r['values']),24);self.assertEqual(len(r['signal']['groups']),5);self.assertTrue(all(v in [-1,0,1] for v in r['signal']['votes'].values()))
 def test_groups(self):
  v={k:1 for keys in strategies.GROUPS.values() for k in keys};g,b,s=strategies.aggregate(v);self.assertEqual((b,s),(5,0))
 def test_diagnostics(self):
  with self.assertRaisesRegex(ValueError,'hạn mức'):feed.parse({'status':'error','code':429},'5min',0)
if __name__=='__main__':unittest.main()
