import unittest, os, time
from unittest.mock import patch
import winstats
class V9(unittest.TestCase):
    def test_buy_sell_and_both(self):
        b=[dict(ts=0,close=100),dict(ts=300000,high=102,low=99.5)]
        self.assertEqual(winstats.outcome(b,0,1,1),'win'); self.assertEqual(winstats.outcome(b,0,-1,1),'loss')
        b[1]['low']=98;self.assertEqual(winstats.outcome(b,0,1,1),'loss')
        b[1]['high']=100.5;self.assertEqual(winstats.outcome(b,0,-1,1),'win')
    def test_gap_and_pending(self):
        b=[dict(ts=0,close=100),dict(ts=600000,high=102,low=99.5)]
        self.assertEqual(winstats.outcome(b,0,1,1),'excluded');self.assertEqual(winstats.outcome(b[:1],0,1,1),'pending')
    def test_high_requires_sample(self):
        rows=[]
        for i in range(13*51):
            p=dict(ts=i*300000,close=100,high=102,low=99.8,atr=1,symbol='EUR/USD')
            rows.append((p,{'signal':{'votes':{'A':1,'B':0}}}))
        s=winstats.summarize(rows)['methods'];self.assertGreaterEqual(s['A']['n'],50);self.assertTrue(s['A']['high']);self.assertNotIn('B',s)
        self.assertFalse(winstats.summarize(rows[:20])['methods']['A']['high'])
    def test_timeout(self):
        b=[dict(ts=i*300000,close=100,high=100.2,low=99.8) for i in range(13)]
        self.assertEqual(winstats.outcome(b,0,1,1),'timeout')
