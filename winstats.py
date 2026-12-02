"""Evaluation of previously recorded directional votes, no future inputs in votes.
One non-overlapping 12-bar window per method. Gross 1R/1R, conservative same-bar rule.
"""
import math, json
STEP=300000; HORIZON=12; MIN_SAMPLE=50

def outcome(bars,i,direction,risk):
    b=bars[i]; entry=b['close']; stop=entry-direction*risk; target=entry+direction*risk
    if min(stop,target)<=0: return 'excluded'
    for j in range(1,HORIZON+1):
        if i+j>=len(bars): return 'pending'
        x=bars[i+j]
        if x['ts']!=b['ts']+j*STEP: return 'excluded'
        sl=x['low']<=stop if direction==1 else x['high']>=stop
        tp=x['high']>=target if direction==1 else x['low']<=target
        if sl: return 'loss'  # conservative even if both hit
        if tp: return 'win'
    return 'timeout'

def summarize(rows):
    # rows ordered ASC, each pair of payload and recorded scan.
    bars=[]; scans=[]
    for p,s in rows:
        bars.append(json.loads(p) if isinstance(p,str) else p); scans.append(json.loads(s) if isinstance(s,str) else s)
    stats={}; next_index={}
    for i,(b,s) in enumerate(zip(bars,scans)):
        if s.get('gap'): continue
        try:
            risk=1.5*float(b['atr']); risk=max(risk,.5) if b['symbol'] in ('XAU/USD','OANDA:XAUUSD') else risk
            if not math.isfinite(risk) or risk<=0: continue
        except (KeyError,TypeError,ValueError): continue
        votes=dict(s.get('signal',{}).get('votes',{}))
        plan=s.get('plan'); votes['__BOT__']=1 if plan and plan.get('side')=='BUY' else -1 if plan and plan.get('side')=='SELL' else 0
        for name,d in votes.items():
            if d not in (-1,1) or i<next_index.get(name,0): continue
            result=outcome(bars,i,d,risk)
            counts=stats.setdefault(name,dict(win=0,loss=0,timeout=0,pending=0,excluded=0))
            counts[result]+=1; next_index[name]=i+HORIZON+1
    for s in stats.values():
        # Timeouts are not wins and are included in denominator, conservative.
        n=s['win']+s['loss']+s['timeout']; p=s['win']/n if n else 0; z=1.96
        lower=((p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)) if n else 0
        s.update(n=n,rate=round(p*100,1) if n else None,lower95=round(max(0,lower)*100,1) if n else None,high=n>=MIN_SAMPLE and p>=.65 and lower>.5)
    return {'methods':stats,'bars':len(bars),'min_sample':MIN_SAMPLE,'horizon':HORIZON,'basis':'TP1 trước SL trong 12 nến M5, trước phí; timeout tính không thắng; bỏ cửa sổ gián đoạn.'}
