"""Rule-based OHLC research signals; no broker integration."""
import statistics as st
from feed import ema,wilder

def sign(x): return (x>0)-(x<0)
def extras(m,p):
    c=[x['close'] for x in m]; h=[x['high'] for x in m]; l=[x['low'] for x in m]; b=m[-1]; a=m[-2]; atr=p['atr']; price=c[-1]; mid=st.mean(c[-20:]); trend=sign(p['ema20']-p['ema50']); e9=ema(c,9)[-1]; e200=ema(c,200)[-1]; v={}; d={}
    def add(k,s,detail): v[k]=int(s);d[k]=detail
    add('EMA 9/20',sign(e9-p['ema20']),f'EMA9 {e9:.2f} / EMA20 {p["ema20"]:.2f}')
    add('EMA 200',sign(price-e200),f'EMA200 {e200:.2f}')
    add('EMA pullback',1 if trend==1 and b['low']<=p['ema20'] and price>p['ema20'] else -1 if trend==-1 and b['high']>=p['ema20'] and price<p['ema20'] else 0,'Chạm EMA20 và đóng lại theo xu hướng')
    tr=[max(y['high']-y['low'],abs(y['high']-x['close']),abs(y['low']-x['close'])) for x,y in zip(m,m[1:])]; plus=[];minus=[]
    for x,y in zip(m,m[1:]):
        u=y['high']-x['high']; down=x['low']-y['low'];plus.append(u if u>max(down,0) else 0);minus.append(down if down>max(u,0) else 0)
    def di(i):
        t=wilder(tr[:i],14); return (100*wilder(plus[:i],14)/t,100*wilder(minus[:i],14)/t) if t else (0,0)
    ds=[di(i) for i in range(14,len(tr)+1)]; dx=[100*abs(a-b)/(a+b) if a+b else 0 for a,b in ds]; adx=wilder(dx,14); up,dn=ds[-1]
    add('ADX / DMI',sign(up-dn) if adx>=20 else 0,f'ADX {adx:.1f}; +DI {up:.1f}; -DI {dn:.1f}')
    ks=[]
    for i in range(len(c)-3,len(c)):
        lo=min(l[i-13:i+1]);hi=max(h[i-13:i+1]);ks.append(100*(c[i]-lo)/(hi-lo) if hi>lo else 50)
    k=ks[-1]; kd=st.mean(ks);add('Stochastic 14/3',1 if 20<k<80 and k>kd else -1 if 20<k<80 and k<kd else 0,f'%K {k:.1f} / %D {kd:.1f}')
    typical=[(a+b+c)/3 for a,b,c in zip(h[-20:],l[-20:],c[-20:])]; tm=st.mean(typical);md=st.mean(abs(x-tm) for x in typical);cci=(typical[-1]-tm)/(.015*md) if md else 0
    add('CCI 20',1 if 0<cci<200 else -1 if -200<cci<0 else 0,f'CCI {cci:.1f}')
    roc=(price/c[-11]-1)*100;add('ROC 10',sign(roc),f'ROC {roc:.3f}%')
    hi=max(h[-21:-1]);lo=min(l[-21:-1]);
    add('Liquidity Sweep',1 if b['low']<lo and price>lo else -1 if b['high']>hi and price<hi else 0,f'Đỉnh/đáy 20 nến {hi:.2f} / {lo:.2f}')
    body=abs(price-b['open']);rng=b['high']-b['low'];
    engulf=1 if price>b['open'] and a['close']<a['open'] and b['open']<=a['close'] and price>=a['open'] else -1 if price<b['open'] and a['close']>a['open'] and b['open']>=a['close'] and price<=a['open'] else 0
    add('Nến Engulfing',engulf,'Mô hình bao phủ thân nến trước')
    lower=min(price,b['open'])-b['low'];upper=b['high']-max(price,b['open']);add('Pin bar',1 if rng>0 and lower>=.6*rng and price>b['low']+.65*rng else -1 if rng>0 and upper>=.6*rng and price<b['high']-.65*rng else 0,'Râu nến ≥60% biên độ, đóng về đầu đối diện')
    prev_hi=max(h[-22:-2]);prev_lo=min(l[-22:-2]);add('Breakout Retest',1 if a['close']>prev_hi and b['low']<=prev_hi+.15*atr and price>prev_hi else -1 if a['close']<prev_lo and b['high']>=prev_lo-.15*atr and price<prev_lo else 0,'Phá vùng ở nến trước, kiểm tra lại ở nến cuối')
    add('Bollinger hồi trung bình',1 if adx<20 and a['close']<p['bb_lower'] and price>p['bb_lower'] else -1 if adx<20 and a['close']>p['bb_upper'] and price<p['bb_upper'] else 0,'Chỉ khi ADX thấp; quay lại trong dải hiện tại')
    kel=p['ema20'];add('Keltner 20 / ATR',1 if price>kel+1.5*atr else -1 if price<kel-1.5*atr else 0,f'Kênh {kel-1.5*atr:.2f} – {kel+1.5*atr:.2f}')
    # confirmed M15 bars only, grouped by candle close timestamp; no extra API call
    buckets={}
    for x in m: buckets.setdefault(((x['ts']-1)//900000+1)*900000,[]).append(x)
    m15=[xs[-1]['close'] for end,xs in sorted(buckets.items()) if end<=b['ts'] and len(xs)==3 and all(y['ts']-x['ts']==300000 for x,y in zip(xs,xs[1:]))]
    add('Xu hướng M15',sign(ema(m15,9)[-1]-ema(m15,20)[-1]) if len(m15)>=20 else 0,'EMA9/20 từ nến M15 đã đóng, tổng hợp M5' if len(m15)>=20 else 'Thiếu nến M15')
    # prior 20 bars extremes are an OHLC proxy, not actual institutional orders
    add('Cung cầu (ước tính)',1 if b['low']<=lo+.3*atr and price>lo+.3*atr and price>b['open'] else -1 if b['high']>=hi-.3*atr and price<hi-.3*atr and price<b['open'] else 0,'Phản ứng tại vùng cực trị 20 nến (OHLC)')
    add('FVG retest',1 if m[-3]['low']>m[-5]['high'] and b['low']<=m[-3]['low'] and price>m[-3]['low'] else -1 if m[-3]['high']<m[-5]['low'] and b['high']>=m[-3]['high'] and price<m[-3]['high'] else 0,'Kiểm tra lại FVG 3 nến hình thành trước đó')
    return v,d,adx

GROUPS={'Xu hướng':['EMA 20/50','EMA 9/20','EMA 200','EMA pullback','ADX / DMI','Xu hướng H1/H4','Xu hướng M15'], 'Động lượng':['RSI 14','MACD','Stochastic 14/3','CCI 20','ROC 10'], 'Cấu trúc':['Phá vùng 20 nến','FVG 3 nến','Fibonacci 38.2%','Liquidity Sweep','Breakout Retest','Cung cầu (ước tính)','FVG retest'], 'Hành động giá':['Nến Engulfing','Pin bar'], 'Biến động':['Bollinger (vị trí)','Bollinger hồi trung bình','Keltner 20 / ATR']}

def aggregate(v):
    g={k:sign(sum(v[x] for x in keys if x in v)) for k,keys in GROUPS.items() if any(x in v for x in keys)}
    return g,sum(x==1 for x in g.values()),sum(x==-1 for x in g.values())

# V6: additional independent OHLC pattern detectors. Volume is optional.
def supertrend(m,n=10,mult=3):
    tr=[]; upper=lower=atr=None; direction=1
    for i,b in enumerate(m):
        prev=m[i-1]['close'] if i else b['open']
        r=max(b['high']-b['low'],abs(b['high']-prev),abs(b['low']-prev)); tr.append(r)
        if i<n-1: continue
        atr=sum(tr)/n if atr is None else (atr*(n-1)+r)/n
        mid=(b['high']+b['low'])/2; u=mid+mult*atr; l=mid-mult*atr
        if upper is not None:
            u=u if u<upper or prev>upper else upper
            l=l if l>lower or prev<lower else lower
            if direction==1 and b['close']<l: direction=-1
            elif direction==-1 and b['close']>u: direction=1
        upper,lower=u,l
    return direction,lower if direction==1 else upper

def expanded(m,p):
    from datetime import datetime,timezone
    v,d,adx=extras(m,p); b=m[-1]; a=m[-2]; price=b['close']; atr=p['atr']; zones=[]
    def add(k,s,detail): v[k]=s; d[k]=detail
    def zone(k,lo,hi,side):
        zones.append(dict(label=k,low=round(lo,8),high=round(hi,8),side=side))
    side,level=supertrend(m); add('Supertrend 10/3',side,f'Đường Supertrend {level:.2f}'); zone('Supertrend',level,level,side)
    prior=m[-51:-1]; hi=max(x['high'] for x in prior);lo=min(x['low'] for x in prior); trend=sign(p['ema20']-p['ema50']); levels=[hi-(hi-lo)*r if trend>=0 else lo+(hi-lo)*r for r in (.382,.5,.618)]
    near=min(levels,key=lambda x:abs(price-x)); hit=b['low']<=near<=b['high']; add('Fibonacci 38.2 / 50 / 61.8',trend if hit and sign(price-near)==trend else 0,' / '.join(f'{x:.2f}' for x in levels));zone('Fibonacci',min(levels),max(levels),trend)
    pa=sign(v['Nến Engulfing']+v['Pin bar']);add('Price Action',pa,'Tổng hợp Engulfing và Pin bar')
    zone('Cầu (ước tính)',p['break_low'],p['break_low']+.3*atr,1);zone('Cung (ước tính)',p['break_high']-.3*atr,p['break_high'],-1)
    # Confirmed 2-left/2-right pivots, excluding the current candle from confirmation.
    swings_h=[]; swings_l=[]
    for i in range(max(2,len(m)-80),len(m)-3):
        x=m[i]; neighbors=m[i-2:i]+m[i+1:i+3]
        if all(x['high']>y['high'] for y in neighbors): swings_h.append(x['high'])
        if all(x['low']<y['low'] for y in neighbors): swings_l.append(x['low'])
    sh=swings_h[-1] if swings_h else p['break_high']; sl=swings_l[-1] if swings_l else p['break_low']; bos=1 if a['close']<=sh<price else -1 if a['close']>=sl>price else 0
    structure=sign((swings_h[-1]-swings_h[-2])+(swings_l[-1]-swings_l[-2])) if len(swings_h)>1 and len(swings_l)>1 else 0
    add('SMC / BOS / CHoCH',bos,('CHoCH' if structure and bos==-structure else 'BOS') if bos else f'Canh swing {sl:.2f} / {sh:.2f}')
    ob=None
    if bos:
        ob=next((x for x in reversed(m[-16:-1]) if sign(x['close']-x['open'])==-bos),None)
    if ob: zone('Order Block (ước tính)',ob['low'],ob['high'],bos)
    fvg=None
    for i in range(len(m)-1,max(1,len(m)-35),-1):
        x,y=m[i-2],m[i]
        if y['low']>x['high'] and all(z['low']>x['high'] for z in m[i+1:]): fvg=(x['high'],y['low'],1);break
        if y['high']<x['low'] and all(z['high']<x['low'] for z in m[i+1:]): fvg=(y['high'],x['low'],-1);break
    if fvg: zone('FVG chưa lấp hết',*fvg)
    hour=datetime.fromtimestamp((b['ts']-1)/1000,timezone.utc).hour; kz=7<=hour<10 or 13<=hour<16
    ict=bos if bos and kz and fvg and fvg[2]==bos else 0
    add('ICT / OB / Kill Zone',ict,('Khung giờ UTC cố định 07–10 / 13–16' if kz else 'Ngoài khung giờ UTC thử nghiệm')+('; có FVG' if fvg else '; không có FVG')+('; OB ước tính' if ob else ''))
    # Opening range of first 30 minutes in fixed UTC sessions (not DST adjusted).
    day=(b['ts']-1)//86400000*86400000; start=max(s for s in (0,7,13) if s<=hour); base=day+start*3600000; opening=[x for x in m if base<x['ts']<=base+1800000]
    if len(opening)==6 and all(x['ts']==base+(i+1)*300000 for i,x in enumerate(opening)) and b['ts']>base+1800000:
        oh=max(x['high'] for x in opening);ol=min(x['low'] for x in opening); s=1 if a['close']<=oh<price else -1 if a['close']>=ol>price else 0
        add('Session Breakout',s,f'Opening range {start:02d}:00 UTC: {ol:.2f}–{oh:.2f}');zone('Đỉnh phiên',oh,oh,-1);zone('Đáy phiên',ol,ol,1)
    else: add('Session Breakout',0,'Chưa đủ 6 nến mở phiên UTC')
    # Only provider-supplied volume; never synthesize volume or order flow.
    daybars=[x for x in m if day<x['ts']<=b['ts']]
    if daybars and daybars[0]['ts']==day+300000 and all(y['ts']-x['ts']==300000 for x,y in zip(daybars,daybars[1:])) and all(x.get('volume',0)>0 for x in daybars):
        tot=sum(x['volume'] for x in daybars); vw=sum((x['high']+x['low']+x['close'])/3*x['volume'] for x in daybars)/tot
        prior_total=tot-daybars[-1]['volume']; prev_vw=(tot*vw-(b['high']+b['low']+price)/3*b['volume'])/prior_total if prior_total else vw
        vs=1 if prior_total and ((a['close']<=prev_vw<price and price>vw) or (trend==1 and b['low']<=vw<price)) else -1 if prior_total and ((a['close']>=prev_vw>price and price<vw) or (trend==-1 and b['high']>=vw>price)) else 0
        add('VWAP Scalping',vs,f'VWAP phiên UTC {vw:.2f} (volume nguồn cấp, không đại diện toàn thị trường)');zone('VWAP',vw,vw,vs)
        low=min(x['low'] for x in daybars); high=max(x['high'] for x in daybars); step=max((high-low)/24,.00001); bins=[0.]*24
        for x in daybars: bins[min(23,int(((x['high']+x['low']+x['close'])/3-low)/step))]+=x['volume']
        idx=max(range(24),key=bins.__getitem__); left=right=idx; acc=bins[idx]
        while acc<.7*tot and (left>0 or right<23):
            if right<23 and (left==0 or bins[right+1]>=bins[left-1]): right+=1;acc+=bins[right]
            else: left-=1;acc+=bins[left]
        add('Volume Profile (ước tính)',0,f'POC {low+(idx+.5)*step:.2f}; VAL {low+left*step:.2f}; VAH {low+(right+1)*step:.2f}; phân bổ theo giá điển hình, không phải volume-at-price thật')
    else:
        add('VWAP Scalping',None,'Thiếu volume / nến phiên đầy đủ — không chấm điểm');add('Volume Profile (ước tính)',None,'Thiếu volume nguồn cấp — không chấm điểm')
    add('Order Flow / Delta / CVD',None,'Cần dữ liệu giao dịch bid/ask hoặc aggressor; OHLC không đủ')
    return v,d,adx,zones
# New correlated rules stay in their existing groups. Missing/diagnostic-only volume never votes.
GROUPS['Xu hướng']+=['Supertrend 10/3']
GROUPS['Cấu trúc']+=['Fibonacci 38.2 / 50 / 61.8','SMC / BOS / CHoCH','ICT / OB / Kill Zone','Session Breakout']
# Price Action is a summary of existing candles; avoid counting twice.
def aggregate(v):
    g={k:sign(sum(v[x] for x in keys if v.get(x) is not None)) for k,keys in GROUPS.items() if any(v.get(x) is not None for x in keys)}
    return g,sum(x==1 for x in g.values()),sum(x==-1 for x in g.values())
