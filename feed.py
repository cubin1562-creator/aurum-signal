"""Twelve Data candle adapter. No order execution, no API key in browser."""
import os, time, json, math, statistics
from datetime import datetime, timezone, timedelta
from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.error import HTTPError

PERIODS={'5min':300,'1h':3600,'4h':14400}
def ema(xs,n):
    a=2/(n+1); out=[xs[0]]
    for x in xs[1:]: out.append(out[-1]+a*(x-out[-1]))
    return out

def wilder(xs,n):
    y=sum(xs[:n])/n
    for x in xs[n:]: y=(y*(n-1)+x)/n
    return y

def parse(raw,interval,now):
    if raw.get('status')=='error' or not isinstance(raw.get('values'),list):
        raise ValueError('Twelve Data: '+{401:'API key không hợp lệ',403:'Không có quyền truy cập mã thị trường',404:'Không tìm thấy mã',429:'Hết hạn mức API'}.get(raw.get('code'),'Không có dữ liệu mã thị trường; kiểm tra quyền và hạn mức'))
    result={}
    for row in raw['values']:
        t=int(datetime.strptime(row['datetime'],'%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc).timestamp())+PERIODS[interval]
        if t>now: continue
        o,h,l,c=(float(row[k]) for k in ('open','high','low','close'))
        if not all(map(math.isfinite,(o,h,l,c))) or not 0<l<=min(o,c)<=max(o,c)<=h: raise ValueError('OHLC không hợp lệ')
        result[t]=dict(ts=t*1000,open=o,high=h,low=l,close=c)
        try:
            vol=float(row.get('volume',0))
            if math.isfinite(vol) and vol>0: result[t]['volume']=vol
        except (TypeError,ValueError): pass
    return [result[t] for t in sorted(result)]

def fetch(interval,now,symbol='XAU/USD'):
    params=urlencode({'symbol':symbol,'interval':interval,'outputsize':300,'timezone':'UTC','apikey':os.environ['TWELVEDATA_API_KEY']})
    try:
        with urlopen('https://api.twelvedata.com/time_series?'+params,timeout=15) as r:
            return parse(json.load(r),interval,now)
    except HTTPError as e:
        raise ValueError('Twelve Data HTTP '+str(e.code)+'; '+{401:'kiểm tra API key',403:'kiểm tra quyền dữ liệu',429:'kiểm tra hạn mức'}.get(e.code,'kiểm tra dịch vụ')) from None

def make_payload(m,h1,h4,symbol):
    if min(len(m),len(h1),len(h4))<60: raise ValueError('Chưa đủ nến để tính chỉ báo')
    c=[b['close'] for b in m]; last=m[-1]; t=last['ts']; h1=[b for b in h1 if b['ts']<=t]; h4=[b for b in h4 if b['ts']<=t]
    if min(len(h1),len(h4))<50 or t-h1[-1]['ts']>3600000 or t-h4[-1]['ts']>14400000: raise ValueError('Dữ liệu H1/H4 chưa đồng bộ')
    dif=[b-a for a,b in zip(c,c[1:])]; gain=wilder([max(0,x) for x in dif],14); loss=wilder([max(0,-x) for x in dif],14)
    rsi=100-100/(1+gain/loss) if loss else 100 if gain else 50
    mac=[a-b for a,b in zip(ema(c,12),ema(c,26))]
    tr=[max(b['high']-b['low'],abs(b['high']-a['close']),abs(b['low']-a['close'])) for a,b in zip(m,m[1:])]
    mid=statistics.mean(c[-20:]); sd=statistics.pstdev(c[-20:]); prior=m[-51:-1]; hi=max(x['high'] for x in prior); lo=min(x['low'] for x in prior)
    p=dict(last,symbol=symbol,tf='5',ema20=ema(c,20)[-1],ema50=ema(c,50)[-1],rsi=rsi,macd=mac[-1],macd_signal=ema(mac,9)[-1],atr=wilder(tr,14),bb_upper=mid+2*sd,bb_lower=mid-2*sd,fib=hi-(hi-lo)*.382,h1_close=h1[-1]['close'],h1_ema=ema([x['close'] for x in h1],50)[-1],h4_close=h4[-1]['close'],h4_ema=ema([x['close'] for x in h4],50)[-1],break_high=max(x['high'] for x in m[-21:-1]),break_low=min(x['low'] for x in m[-21:-1]),fvg=1 if last['low']>m[-3]['high'] else -1 if last['high']<m[-3]['low'] else 0)
    hist=[dict(b,ema20=a,ema50=z) for b,a,z in zip(m,ema(c,20),ema(c,50))][-100:]
    return p,hist

# Only one selected market is polled at a time, to respect free-plan limits.
from markets import CATALOG
from collections import deque
import threading
from pathlib import Path
active_symbol='XAU/USD'
_snapshots={}
_guard=threading.Lock()

def market_state(symbol):
    global active_symbol
    with _guard:
        active_symbol=symbol
        result=dict(_snapshots.get(symbol,dict(symbol=symbol,bars=[],scans=[],feed_ok=False,feed_status='Đang chờ lượt lấy dữ liệu cho '+symbol)))
    if result.get('today',{}).get('date')!=datetime.now(timezone(timedelta(hours=7))).date().isoformat(): result.pop('today',None)
    result.update(source='twelvedata',server_time=int(time.time()*1000),mode='SIGNALS_ONLY')
    return result

class Budget:
    def __init__(self,path,limit=700):
        self.path=Path(path); self.limit=limit; self.minute=deque()
    def take(self,now):
        while self.minute and now-self.minute[0]>=60:self.minute.popleft()
        if len(self.minute)>=6: raise ValueError('Tạm dừng: giới hạn 6 lượt/phút của app.')
        day=datetime.fromtimestamp(now,timezone.utc).date().isoformat()
        try: previous=json.loads(self.path.read_text())
        except (OSError,ValueError): previous={}
        count=previous.get('count',0) if previous.get('day')==day else 0
        if count>=self.limit: raise ValueError('Đã đạt giới hạn API/ngày của app.')
        self.path.write_text(json.dumps({'day':day,'count':count+1})); self.minute.append(now)

def run(bot):
    cache={}; slots={}; initialized=set(); budget=Budget(bot.DB.parent/'v7_budget.json')
    while True:
        now=int(time.time()); slot=(now-25)//300
        with _guard: symbol=active_symbol
        try:
            position=bot.paper.snapshot(bot.paper_path()).get("position")
            if position: symbol=position["symbol"]
        except Exception:
            print("PAPER: không đọc được sổ mô phỏng",flush=True)
        if slots.get((symbol,'5min'))!=slot:
            slots[(symbol,'5min')]=slot
            try:
                def get(iv):
                    budget.take(time.time()); return fetch(iv,now,symbol)
                m=get('5min')
                if not m or now*1000-m[-1]['ts']>600000: raise ValueError('Chưa có nến M5 mới; thị trường có thể đóng hoặc dữ liệu trễ.')
                for iv in ('1h','4h'):
                    key=(symbol,iv); s=(now-25)//PERIODS[iv]
                    if slots.get(key)!=s or key not in cache:
                        cache[key]=get(iv); slots[key]=s
                p,hist=make_payload(m,cache[(symbol,'1h')],cache[(symbol,'4h')],symbol)
                from strategies import expanded
                db=bot.DB.parent/('v7_'+symbol.replace('/','_')+'.sqlite3')
                if symbol not in initialized: bot.init(db);initialized.add(symbol)
                out=bot.record(p,expanded(m,p),symbol=symbol,db=db)
                if out["status"]!="ignored_duplicate_or_old": bot.paper.process(bot.paper_path(),p,out)
                result=bot.state(db);result.update(symbol=symbol,bars=hist,feed_ok=True,feed_updated=int(time.time()*1000),feed_status='Đã đọc Twelve Data; nến M5 xác nhận.')
                with _guard: _snapshots[symbol]=result
            except Exception as exc:
                message=str(exc) if isinstance(exc,ValueError) else 'Lỗi kết nối hoặc dữ liệu; kiểm tra Render Logs.'
                with _guard:
                    result=dict(_snapshots.get(symbol,dict(symbol=symbol,bars=[],scans=[])))
                    result.update(feed_ok=False,feed_status=message);_snapshots[symbol]=result
                print('FEED',symbol,message,flush=True)
        time.sleep(5)
