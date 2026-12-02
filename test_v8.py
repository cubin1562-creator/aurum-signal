import unittest, tempfile, time, json, sqlite3
from contextlib import closing
from pathlib import Path
from datetime import datetime, timezone, timedelta
import bot, feed
class V8Tests(unittest.TestCase):
    def test_daily_counts(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'stats.db';bot.init(db)
            vn=timezone(timedelta(hours=7));start=int(datetime.now(vn).replace(hour=0,minute=0,second=0,microsecond=0).timestamp()*1000)
            with closing(sqlite3.connect(db)) as c, c:
                c.executemany('INSERT INTO scans VALUES (?,?)',[(start-1,json.dumps({'plan':{'side':'BUY'}})),(start,json.dumps({'plan':{'side':'BUY'}})),(start+1,json.dumps({'plan':None})),(start+2,json.dumps({'plan':{'side':'SELL'}}))])
            self.assertEqual(bot.state(db)['today']['signals'],2);self.assertEqual(bot.state(db)['today']['scans'],3)
    def test_expired_summary(self):
        key='XAU/USD';old=feed._snapshots.get(key);active=feed.active_symbol
        try:
            feed._snapshots[key]={'today':{'date':'2000-01-01','signals':99}}
            self.assertNotIn('today',feed.market_state(key))
        finally:
            if old is None: feed._snapshots.pop(key,None)
            else: feed._snapshots[key]=old
            feed.active_symbol=active
