"""Daily paper wallet. No broker connection or real orders. USD accounting."""
import sqlite3,json,time,math
from contextlib import contextmanager
from datetime import datetime,timezone,timedelta
START=10000.; RISK=.005; FEE=.0001; LIMIT=200.
VN=timezone(timedelta(hours=7))
def day(ts):return datetime.fromtimestamp(ts/1000,VN).date().isoformat()
def fresh(d):return dict(date=d,balance=START,position=None,opened=0,closed=0,wins=0,losses=0,fees=0.,events=[],last_seen={},last_report=None,note='Chờ tín hiệu mới đủ điều kiện.')
def kind(symbol):
    if symbol.endswith('/USD') or symbol in ('OANDA:XAUUSD','HG1','SPY','QQQ','DIA','AAPL','NVDA','TSLA','MSFT'):return 'quote'
    if symbol.startswith('USD/'):return 'base'
    return None
def usd(symbol,q,price):return q*price if kind(symbol)=='quote' else q

def event(s,ts,text,**extra):
    s['events']=[dict(ts=ts,text=text,**extra)]+s['events'][:99]
def fee(s,symbol,q,price):
    f=usd(symbol,q,price)*FEE;s['balance']-=f;s['fees']+=f;return f

def profit(p,q,price):
    v=p['sign']*(price-p['entry'])*q
    return v if kind(p['symbol'])=='quote' else v/price

def exit_part(s,price,q,ts,reason):
    p=s['position']; q=min(q,p['remaining']); gross=profit(p,q,price); cost=fee(s,p['symbol'],q,price); net=gross-cost
    s['balance']+=gross;p['net']+=net;p['remaining']-=q
    event(s,ts,reason,symbol=p['symbol'],side=p['side'],price=price,pnl=round(net,2))
    if p['remaining']<=p['quantity']*1e-8:
        s['closed']+=1;s['wins']+=p['net']>1e-8;s['losses']+=p['net']< -1e-8;s['position']=None;s['note']='Đã đóng lệnh mô phỏng; chờ tín hiệu mới.'

def roll(s,now):
    d=day(now)
    if s['date']==d:return s
    if s['position']:
        p=s['position'];exit_part(s,p['mark'],p['remaining'],p['last_ts'],'RESET · định giá theo nến cuối đã nhận (không phải khớp lệnh)')
    r={k:s[k] for k in ('date','balance','opened','closed','wins','losses','fees','events')};r['pnl']=r['balance']-START
    n=fresh(d);n['last_report']=r;return n

@contextmanager
def transaction(path,now):
    c=sqlite3.connect(path,timeout=20)
    try:
        c.execute('CREATE TABLE IF NOT EXISTS paper_wallet (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)');c.execute('BEGIN IMMEDIATE')
        row=c.execute('SELECT payload FROM paper_wallet WHERE id=1').fetchone();s=roll(json.loads(row[0]) if row else fresh(day(now)),now)
        yield s
        c.execute('INSERT OR REPLACE INTO paper_wallet VALUES(1,?)',(json.dumps(s,ensure_ascii=False),));c.commit()
    finally:c.close()

def process(path,b,scan,now=None):
    now=int(time.time()*1000) if now is None else now;ts=b['ts'];symbol=b['symbol']
    with transaction(path,now) as s:
        if ts>now+30000 or now-ts>600000 or day(ts)!=s['date'] or ts<=s['last_seen'].get(symbol,-1):return
        s['last_seen'][symbol]=ts;p=s['position']
        if p:
            if p['symbol']!=symbol:return
            if ts<=p['last_ts']:return
            if ts-p['last_ts']!=300000:
                exit_part(s,b['open'],p['remaining'],ts,'GAP · thoát tại giá mở nến quan sát được; kết quả không chắc chắn');s['note']='Có gián đoạn nến, đã đóng mô phỏng theo quy tắc GAP.';return
            p['mark']=b['close'];p['last_ts']=ts;sg=p['sign']
            stop=b['low']<=p['sl'] if sg==1 else b['high']>=p['sl']
            if stop:
                price=min(p['sl'],b['open']) if sg==1 else max(p['sl'],b['open']);exit_part(s,price,p['remaining'],ts,'SL · ưu tiên SL khi cùng nến chạm TP');return
            for i,target in enumerate(p['targets']):
                if i<p['hit']:continue
                if (b['high']>=target if sg==1 else b['low']<=target):
                    p['hit']=i+1;exit_part(s,target,p['quantity']/3 if i<2 else p['remaining'],ts,'TP'+str(i+1))
                else:break
            return
        plan=scan.get('plan');s['note']='Chờ tín hiệu mới đủ điều kiện.'
        if not plan or scan.get('gap'):return
        if s['balance']<=START-LIMIT:s['note']='Dừng mở lệnh: đã chạm giới hạn lỗ ngày 200 USD.';return
        if kind(symbol) is None:s['note']='Chưa hỗ trợ quy đổi P/L sang USD cho mã này.';return
        entry=float(plan['entry']);sl=float(plan['sl']);targets=[float(plan[k]) for k in ('tp1','tp2','tp3')];sg=1 if plan['side']=='BUY' else -1
        risk=abs(entry-sl);unit=entry if kind(symbol)=='quote' else 1.;usd_risk=risk if kind(symbol)=='quote' else risk/sl
        if not all(math.isfinite(x) and x>0 for x in [entry,sl,*targets,risk,usd_risk]) or not (sg*(entry-sl)>0 and all(sg*(x-entry)>0 for x in targets)):return
        # Allow fractional units and cap simulated notional to balance, no leverage.
        q=min(s['balance']*RISK/(usd_risk+2*FEE*unit),s['balance']/(unit*(1+FEE)))
        if q<=0:return
        cost=fee(s,symbol,q,entry);s['opened']+=1;s['position']=dict(symbol=symbol,side=plan['side'],sign=sg,entry=entry,sl=sl,targets=targets,quantity=q,remaining=q,hit=0,net=-cost,mark=entry,last_ts=ts,entry_ts=ts)
        s['note']='Đang quản lý lệnh mô phỏng; ưu tiên theo dõi mã này.';event(s,ts,'MỞ '+plan['side'],symbol=symbol,price=entry,pnl=round(-cost,2))

def snapshot(path,now=None):
    now=int(time.time()*1000) if now is None else now
    with transaction(path,now) as s:
        p=s['position'];floating=profit(p,p['remaining'],p['mark']) if p else 0.;equity=s['balance']+floating
        return dict(s,starting=START,realized=round(s['balance']-START,2),floating=round(floating,2) if not p or now-p['last_ts']<=600000 else None,equity=round(equity,2) if not p or now-p['last_ts']<=600000 else None,marked_pnl=round(equity-START,2) if not p or now-p['last_ts']<=600000 else None,stale=bool(p and now-p['last_ts']>600000),winrate=round(100*s['wins']/s['closed'],1) if s['closed'] else None)
