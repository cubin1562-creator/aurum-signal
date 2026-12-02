"""Twelve Data candle adapter. No order execution, no API key in browser."""
import os, time, json, math, statistics
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import urlopen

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
        raise ValueError('API chưa cấp dữ liệu; kiểm tra key, quyền XAU/USD hoặc hạn mức.')
    result={}
    for row in raw['values']:
        t=int(datetime.strptime(row['datetime'],'%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc).timestamp())+PERIODS[interval]
        if t>now: continue
        o,h,l,c=(float(row[k]) for k in ('open','high','low','close'))
        if not all(map(math.isfinite,(o,h,l,c))) or not 0<l<=min(o,c)<=max(o,c)<=h: raise ValueError('OHLC không hợp lệ')
        result[t]=dict(ts=t*1000,open=o,high=h,low=l,close=c)
    return [result[t] for t in sorted(result)]

def fetch(interval,now):
    params=urlencode({'symbol':'XAU/USD','interval':interval,'outputsize':300,'timezone':'UTC','apikey':os.environ['TWELVEDATA_API_KEY']})
    with urlopen('https://api.twelvedata.com/time_series?'+params,timeout=15) as r:
        return parse(json.load(r),interval,now)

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

def run(bot):
    cache={}; slots={}
    while True:
        now=int(time.time()); slot=(now-25)//300
        try:
            if slots.get('5min')!=slot:
                slots['5min']=slot # do not hammer API on error
                m=fetch('5min',now)
                if not m or now*1000-m[-1]['ts']>600000: raise ValueError('Chưa có nến M5 mới; thị trường có thể đóng hoặc dữ liệu trễ.')
                for iv in ('1h','4h'):
                    s=(now-25)//PERIODS[iv]
                    if slots.get(iv)!=s or iv not in cache:
                        cache[iv]=fetch(iv,now); slots[iv]=s
                p,hist=make_payload(m,cache['1h'],cache['4h'],bot.SYMBOL)
                bot.record(p); bot.feed_history=hist; bot.feed_status='Đã đọc Twelve Data; nến M5 xác nhận.'
        except Exception as exc:
            bot.feed_status=str(exc) if isinstance(exc,ValueError) else 'Lỗi kết nối Twelve Data; kiểm tra mạng hoặc quyền API.'
        time.sleep(5)
