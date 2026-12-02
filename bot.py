import os, json, time, math, sqlite3, hmac, threading, secrets, base64
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parent
DB=Path(os.getenv('BOT_DB',str(ROOT/('bot_'+os.getenv('DATA_SOURCE','tradingview')+'.sqlite3'))))
TOKEN=os.getenv('TV_WEBHOOK_TOKEN','')
SYMBOL=os.getenv('BOT_SYMBOL','OANDA:XAUUSD')
TF='5'
SOURCE=os.getenv('DATA_SOURCE','tradingview').lower()
feed_status='Đang chờ dữ liệu'
feed_history=[]
if SOURCE=='twelvedata': SYMBOL='XAU/USD'
BIND=os.getenv('BOT_BIND','127.0.0.1')
ORIGIN=os.getenv('DASHBOARD_ORIGIN','')
STARTED=int(time.time()*1000)
LOCK=threading.Lock()
KEYS=['open','high','low','close','ema20','ema50','rsi','macd','macd_signal','atr','bb_upper','bb_lower','fib','h1_close','h1_ema','h4_close','h4_ema','break_high','break_low','fvg']
def init():
    with sqlite3.connect(DB) as c:
        c.executescript("""CREATE TABLE IF NOT EXISTS bars (ts INTEGER PRIMARY KEY, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS scans (ts INTEGER PRIMARY KEY, details TEXT NOT NULL);""")

def validate(p, now=None):
    if not isinstance(p,dict) or p.get('symbol')!=SYMBOL or str(p.get('tf'))!=TF: raise ValueError('Sai mã giao dịch hoặc khung M5')
    ts=p.get('ts'); now=int(time.time()*1000) if now is None else now
    if type(ts) is not int or ts>now+30000 or ts<now-600000: raise ValueError('Nến quá hạn hoặc thời gian không hợp lệ')
    for k in KEYS:
        v=p.get(k)
        if type(v) not in (int,float) or not math.isfinite(v) or abs(v)>1e9: raise ValueError('Dữ liệu lỗi: '+k)
    if not 0<p['low']<=min(p['open'],p['close'])<=max(p['open'],p['close'])<=p['high'] or p['atr']<=0 or not 0<=p['rsi']<=100 or p['bb_lower']>=p['bb_upper'] or p['break_low']>p['break_high'] or p['fvg'] not in (-1,0,1): raise ValueError('OHLC/chỉ báo không hợp lệ')
    return {k:p[k] for k in ['symbol','tf','ts']+KEYS}

def evaluate(p):
    def sign(a,b): return int(a>b)-int(a<b)
    trend1=sign(p['h1_close'],p['h1_ema']); trend4=sign(p['h4_close'],p['h4_ema'])
    votes={
        'EMA 20/50':sign(p['ema20'],p['ema50']),
        'RSI 14':1 if 52<=p['rsi']<=72 else -1 if 28<=p['rsi']<=48 else 0,
        'MACD':sign(p['macd'],p['macd_signal']),
        'Xu hướng H1/H4':trend1 if trend1==trend4 else 0,
        'Phá vùng 20 nến':1 if p['close']>p['break_high'] else -1 if p['close']<p['break_low'] else 0,
        'FVG 3 nến':int(p['fvg']),
        'Fibonacci 38.2%':sign(p['close'],p['fib']),
        'Bollinger (vị trí)':1 if (p['bb_upper']+p['bb_lower'])/2<p['close']<p['bb_upper'] else -1 if p['bb_lower']<p['close']<(p['bb_upper']+p['bb_lower'])/2 else 0,
    }
    buy=sum(v==1 for v in votes.values()); sell=sum(v==-1 for v in votes.values())
    side='BUY' if buy>=5 and buy-sell>=3 and trend1==trend4==1 else 'SELL' if sell>=5 and sell-buy>=3 and trend1==trend4==-1 else 'WAIT'
    return {'votes':votes,'buy':buy,'sell':sell,'side':side}

def analysis(p, signal):
    return {
        'EMA 20/50': f"EMA20 {p['ema20']:.2f} / EMA50 {p['ema50']:.2f}",
        'RSI 14': f"RSI {p['rsi']:.1f}; BUY 52–72, SELL 28–48",
        'MACD': f"MACD {p['macd']:.3f} / Signal {p['macd_signal']:.3f}",
        'Xu hướng H1/H4': f"H1 {p['h1_close']:.2f} / EMA50 {p['h1_ema']:.2f}; H4 {p['h4_close']:.2f} / EMA50 {p['h4_ema']:.2f}",
        'Phá vùng 20 nến': f"Đỉnh {p['break_high']:.2f}; đáy {p['break_low']:.2f}",
        'FVG 3 nến': {1:'FVG tăng mới',-1:'FVG giảm mới',0:'Không có FVG mới'}[p['fvg']],
        'Fibonacci 38.2%': f"Giá {p['close']:.2f} so với Fib {p['fib']:.2f}",
        'Bollinger (vị trí)': f"Dải dưới {p['bb_lower']:.2f}; dải trên {p['bb_upper']:.2f}",
    }

def record(p):
    p=validate(p); ts=p['ts']; signal=evaluate(p)
    with LOCK,sqlite3.connect(DB) as c:
        last=c.execute('SELECT MAX(ts) FROM bars').fetchone()[0]
        if last is not None and ts<=last: return {'status':'ignored_duplicate_or_old'}
        gap=last is not None and ts-last>300000
        plan=None; side=signal['side']
        why='Chưa đủ đồng thuận hoặc xu hướng H1/H4 không phù hợp.'
        if gap: why='Gián đoạn dữ liệu: không phát tín hiệu ở nến đầu sau khoảng trống.'
        elif side!='WAIT':
            d=max(1.5*p['atr'],0.5); entry=p['close']; sign=1 if side=='BUY' else -1
            sl=entry-sign*d; tp=entry+sign*2*d
            if min(sl,tp)>0:
                plan={'side':side,'ts':ts,'entry':entry,'sl':sl,'tp':tp,'atr':p['atr']}
                why=f"{side}: {max(signal['buy'],signal['sell'])}/8 nhóm đồng thuận, H1/H4 cùng hướng. Mức giá tham chiếu, không đặt lệnh."
        details={'signal':signal,'values':analysis(p,signal),'why':why,'gap':gap,'plan':plan,'ts':ts}
        c.execute('INSERT INTO bars VALUES (?,?)',(ts,json.dumps(p)))
        c.execute('INSERT INTO scans VALUES (?,?)',(ts,json.dumps(details,ensure_ascii=False)))
        return {'status':'signal' if plan else 'watch',**details}

def state():
    with LOCK,sqlite3.connect(DB) as c:
        bars=[json.loads(r[0]) for r in c.execute('SELECT payload FROM bars ORDER BY ts DESC LIMIT 100')][::-1]
        scans=[json.loads(r[0]) for r in c.execute('SELECT details FROM scans ORDER BY ts DESC LIMIT 100')]
    if SOURCE=='twelvedata' and feed_history: bars=feed_history
    return {'source':SOURCE,'feed_status':feed_status,'symbol':SYMBOL,'bars':bars,'scans':scans,'server_time':int(time.time()*1000),'mode':'SIGNALS_ONLY'}

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass # avoid logging webhook token
    def reply(self,code,obj,typ='application/json; charset=utf-8'):
        data=(json.dumps(obj,ensure_ascii=False) if not isinstance(obj,bytes) else obj)
        if isinstance(data,str): data=data.encode()
        self.send_response(code); self.send_header('Content-Type',typ); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        path=urlsplit(self.path).path
        if self.server.server_port!=int(os.getenv('PORT','8000')): return self.reply(404,{'error':'not found'})
        if os.getenv('SINGLE_PORT')=='1' and path!='/health':
            expected='Basic '+base64.b64encode((os.getenv('DASHBOARD_USER','aurum')+':'+os.getenv('DASHBOARD_PASSWORD','')).encode()).decode()
            if not hmac.compare_digest(self.headers.get('Authorization',''),expected):
                self.send_response(401); self.send_header('WWW-Authenticate','Basic realm="AURUM"'); self.end_headers(); return
        if path=='/': return self.reply(200,(ROOT/'dashboard.html').read_bytes(),'text/html; charset=utf-8')
        assets={'/manifest.webmanifest':'application/manifest+json','/icon-192.png':'image/png','/icon-512.png':'image/png','/sw.js':'application/javascript','/offline.html':'text/html; charset=utf-8'}
        if path in assets: return self.reply(200,(ROOT/path[1:]).read_bytes(),assets[path])
        if path=='/health': return self.reply(200,{'status':'ok','mode':'SIGNALS_ONLY'})
        if path=='/api/state': return self.reply(200,state())
        return self.reply(404,{'error':'not found'})
    def do_POST(self):
        path=urlsplit(self.path).path
        if SOURCE!='tradingview': return self.reply(405,{'error':'webhook disabled in Twelve Data mode'})
        if self.server.server_port==int(os.getenv('PORT','8000')) and os.getenv('SINGLE_PORT')!='1': return self.reply(405,{'error':'read only'})
        if len(TOKEN)<32 or not hmac.compare_digest(path.encode(),('/webhook/'+TOKEN).encode()): return self.reply(404,{'error':'not found'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=12000: raise ValueError('Kích thước yêu cầu không hợp lệ')
            p=json.loads(self.rfile.read(n)); out=record(p); self.reply(200,out)
        except (ValueError,TypeError,OverflowError) as e: self.reply(400,{'error':str(e)})
        except sqlite3.Error: self.reply(503,{'error':'database unavailable'})

if __name__=='__main__':
    if SOURCE not in ('tradingview','twelvedata'): raise SystemExit('DATA_SOURCE không hợp lệ')
    if SOURCE=='tradingview' and len(TOKEN)<32: raise SystemExit('Đặt TV_WEBHOOK_TOKEN ít nhất 32 ký tự ngẫu nhiên.')
    if SOURCE=='twelvedata' and not os.getenv('TWELVEDATA_API_KEY'): raise SystemExit('Thiếu TWELVEDATA_API_KEY')
    if os.getenv('SINGLE_PORT')=='1' and len(os.getenv('DASHBOARD_PASSWORD',''))<16: raise SystemExit('DASHBOARD_PASSWORD phải ít nhất 16 ký tự')
    init()
    if SOURCE=='twelvedata':
        import feed, sys
        threading.Thread(target=feed.run,args=(sys.modules[__name__],),daemon=True).start()
    elif os.getenv('SINGLE_PORT')!='1':
        hook=ThreadingHTTPServer((BIND,8001),Handler)
        threading.Thread(target=hook.serve_forever,daemon=True).start()
    ThreadingHTTPServer((BIND,int(os.getenv('PORT','8000'))),Handler).serve_forever()
