import unittest,tempfile,time,sqlite3
from pathlib import Path
import bot

def sample(ts):
    return dict(symbol=bot.SYMBOL,tf='5',ts=ts,open=3583.8,high=3584.3,low=3583.5,close=3584,ema20=3580,ema50=3575,rsi=61,macd=1.2,macd_signal=.8,atr=2,bb_upper=3590,bb_lower=3570,fib=3578,h1_close=3580,h1_ema=3570,h4_close=3580,h4_ema=3560,break_high=3583,break_low=3570,fvg=1)
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();bot.DB=Path(self.tmp.name)/'test.db';bot.init();self.ts=int(time.time()*1000)-1000
    def tearDown(self): self.tmp.cleanup()
    def test_buy(self):
        r=bot.record(sample(self.ts));self.assertEqual(r['plan']['side'],'BUY');self.assertEqual(r['plan']['sl'],3581);self.assertEqual(r['plan']['tp'],3590)
    def test_sell(self):
        p=sample(self.ts);p.update(ema20=3580,ema50=3590,rsi=39,macd=-2,macd_signal=-1,h1_close=3580,h1_ema=3590,h4_close=3580,h4_ema=3590,fvg=-1,fib=3590,break_high=3600,break_low=3585,bb_upper=3600,bb_lower=3580);r=bot.record(p);self.assertEqual(r['plan']['side'],'SELL');self.assertEqual(r['plan']['sl'],3587)
    def test_wait(self):
        p=sample(self.ts);p['h4_close']=3500;self.assertIsNone(bot.record(p)['plan'])
    def test_duplicate(self):
        p=sample(self.ts);bot.record(p);self.assertEqual(bot.record(p)['status'],'ignored_duplicate_or_old');self.assertEqual(len(bot.state()['scans']),1)
    def test_gap(self):
        bot.record(sample(self.ts-500000));self.assertIsNone(bot.record(sample(self.ts))['plan'])
    def test_invalid(self):
        p=sample(self.ts);p['rsi']=float('nan');self.assertRaises(ValueError,bot.record,p);self.assertRaises(ValueError,bot.record,sample(self.ts-700000))
    def test_signal_only(self):
        bot.record(sample(self.ts));s=bot.state();self.assertEqual(s['mode'],'SIGNALS_ONLY');self.assertNotIn('trades',s);self.assertEqual(len(s['scans'][0]['values']),8)
        with sqlite3.connect(bot.DB) as c:self.assertEqual({r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")},{'bars','scans'})
if __name__=='__main__': unittest.main()
