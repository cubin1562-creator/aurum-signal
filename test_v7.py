import unittest,tempfile,time
from pathlib import Path
import bot,feed
from test_bot import sample
from markets import CATALOG
class V7Tests(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(len(CATALOG),30)
        self.assertTrue({'BTC/USD','WTI/USD','HG1','EUR/USD'}.issubset(CATALOG))
    def test_isolated_symbols(self):
        with tempfile.TemporaryDirectory() as d:
            t=int(time.time()*1000)-1000
            a=Path(d)/'a.db';b=Path(d)/'b.db';bot.init(a);bot.init(b)
            bot.record(dict(sample(t),symbol='XAU/USD'),symbol='XAU/USD',db=a)
            bot.record(dict(sample(t),symbol='BTC/USD'),symbol='BTC/USD',db=b)
            self.assertEqual(bot.state(a)['bars'][0]['symbol'],'XAU/USD')
            self.assertEqual(bot.state(b)['bars'][0]['symbol'],'BTC/USD')
            self.assertRaises(ValueError,bot.record,dict(sample(t),symbol='BTC/USD'),None,'XAU/USD',a)
    def test_fx_atr(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'fx.db';bot.init(db)
            p=sample(int(time.time()*1000)-1000);p['symbol']='EUR/USD'
            for k in bot.KEYS:
                if k not in ('rsi','fvg'):p[k]/=3000
            r=bot.record(p,symbol='EUR/USD',db=db);self.assertAlmostEqual(r['plan']['risk_distance'],1.5*p['atr']);self.assertLess(r['plan']['risk_distance'],.01)
    def test_budget(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'quota.json';b=feed.Budget(p,limit=2);b.take(1800000000);b.take(1800000001)
            self.assertRaises(ValueError,b.take,1800000062)
            self.assertRaises(ValueError,feed.Budget(p,limit=2).take,1800000062)
    def test_snapshot_not_mixed(self):
        old=feed.active_symbol
        try:
            self.assertEqual(feed.market_state('BTC/USD')['symbol'],'BTC/USD');self.assertEqual(feed.market_state('HG1')['symbol'],'HG1');self.assertEqual(feed.active_symbol,'HG1')
        finally: feed.active_symbol=old
