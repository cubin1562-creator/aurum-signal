import unittest, math
from datetime import datetime,timezone
import feed,bot
class FeedTests(unittest.TestCase):
    def test_closed_only(self):
        now=int(datetime(2026,1,1,0,5,tzinfo=timezone.utc).timestamp()); row={'open':'10','high':'12','low':'9','close':'11'}
        raw={'values':[dict(row,datetime='2026-01-01 00:05:00'),dict(row,datetime='2026-01-01 00:00:00')]}
        self.assertEqual(len(feed.parse(raw,'5min',now)),1)
    def test_api_error(self):
        with self.assertRaises(ValueError): feed.parse({'status':'error'},'5min',0)
    def test_calculate(self):
        t=1800000000000
        def bars(step):
            return [dict(ts=t-(299-i)*step,open=3000+i*.1,high=3001+i*.1,low=2999+i*.1,close=3000.3+i*.1+math.sin(i)*.2) for i in range(300)]
        p,h=feed.make_payload(bars(300000),bars(3600000),bars(14400000),bot.SYMBOL)
        bot.validate(p,now=t); self.assertEqual(len(h),100);self.assertEqual(len(bot.evaluate(p)['votes']),8)
    def test_missing_htf(self):
        with self.assertRaises(ValueError): feed.make_payload([],[],[],bot.SYMBOL)
