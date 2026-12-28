# MWC exhaustion (wedge) backtest: BTC/ETH perp, 5m & 15m, last 12 months.
# Wedges found by w6.py (Python port of the Wedge Finder indicator engine). Rising wedge -> short, falling -> long.
# Entries: AGG (at the opposite line on touch 5), RSI (RSI trendline from first break-side touch breaks), CLOSE (close through break line).
# Exits (his scale-out): 1/3 at first level, stop -> breakeven then above each new lower high, 1/3 at midpoint, 1/3 at measured move.
import sys, numpy as np, pandas as pd
sys.path.insert(0,'/home/user/mwc-notes/backtest'); import w6, load
FEE=0.0005; START=pd.Timestamp('2025-12-23').value//10**6; MAXHOLD=200
def rsi(c,n=14):
    d=np.diff(c,prepend=c[0]); up=pd.Series(np.maximum(d,0)).ewm(alpha=1/n,adjust=False).mean(); dn=pd.Series(np.maximum(-d,0)).ewm(alpha=1/n,adjust=False).mean()
    return (100-100/(1+up/dn.replace(0,1e-12))).values
def pivots(h,l,k=2):
    N=len(h); ph=np.full(N,False); pl=np.full(N,False)
    for p in range(k,N-k):
        if h[p]==h[p-k:p+k+1].max(): ph[p]=True
        if l[p]==l[p-k:p+k+1].min(): pl[p]=True
    return ph,pl
def manage(d,j0,en,sl,levels,w,D,end_bar,fail):
    # d=+1 long / -1 short. levels=[tp1,tp2,tp3]. Returns R (gross), R after fees, exit bar, outcome text
    o,h,l,c,atr,ph,pl=D['o'],D['h'],D['l'],D['c'],D['atr'],D['ph'],D['pl']
    risk=abs(en-sl); left=1.0; R=0.0; fee=FEE*en/risk; st=sl; hit=0; out='open'
    N=len(c)
    for j in range(j0+1,min(N,j0+1+MAXHOLD)):
        adv=(l[j]<=st) if d==1 else (h[j]>=st)
        if adv:
            px=st if not ((o[j]<st) if d==1 else (o[j]>st)) else o[j]
            R+=left*d*(px-en)/risk; fee+=left*FEE*px/risk; return R,R-fee,j,('stop' if hit==0 else f'stop after TP{hit}')
        for q in range(hit,3):
            tp=levels[q]; reach=(h[j]>=tp) if d==1 else (l[j]<=tp)
            if not reach: break
            part=left if q==2 else 1/3
            R+=part*d*(tp-en)/risk; fee+=part*FEE*tp/risk; left-=part; hit=q+1
            if hit==1: st=en
        if hit==3 or left<=1e-9: return R,R-fee,j,'TP3'
        if hit>=1:   # trail above/below the latest confirmed lower high / higher low
            p=j-2
            if p>j0:
                if d==-1 and ph[p]: st=min(st,h[p]+0.1*atr[j])
                if d==1 and pl[p]: st=max(st,l[p]-0.1*atr[j])
        if fail and j==end_bar and hit==0:   # wedge invalidated before it broke -> idea dead, exit
            R+=left*d*(c[j]-en)/risk; fee+=left*FEE*c[j]/risk; return R,R-fee,j,'wedge failed'
    j=min(N-1,j0+MAXHOLD); R+=left*d*(c[j]-en)/risk; fee+=left*FEE*c[j]/risk
    return R,R-fee,j,'time'
def backtest(sym,tf):
    D=load.load(sym,tf); o,h,l,c,t=D['o'],D['h'],D['l'],D['c'],D['t']
    D['atr']=w6.atr14(h,l,c); D['ph'],D['pl']=pivots(h,l); r=rsi(c); ema=pd.Series(c).ewm(span=200,adjust=False).mean().values
    _,found=w6.run(o,h,l,c); rows=[]; wstats=[]
    for w in found:
        u,fam=w['u'],w['fam']; d=fam              # rising fam=-1 -> short
        A=lambda x,w=w:w['y1']+w['sA']*(x-w['x1']); B=lambda x,w=w:w['y2']+w['sB']*(x-w['x2'])
        Bk=A if w['brk']==1 else B; Op=B if w['brk']==1 else A
        tests=w['tests']; x5=tests[-1][3]; tdet=w['found']; end=w['end']; fail=bool(w.get('fail')); sig=w.get('sig')
        if t[tdet]<START: continue
        wstats.append(dict(sym=sym,tf=tf,fam='rising' if fam==-1 else 'falling',result='fail' if fail else 'break'))
        a=D['atr']; tol=w6.P0['tol']
        bs=[q for q in tests if q[2]==w['brk']]            # touches on the break line
        def stop_at(j):
            if d==-1: return max(Op(j),h[x5:j+1].max())+tol*a[j]
            return min(Op(j),l[x5:j+1].min())-tol*a[j]
        cands=[]
        # AGG: only when touch 5 is on the opposite line -> enter at detection close
        if tests[-1][2]!=w['brk']: cands.append(('AGG',tdet))
        # RSI: line from first break-side touch, slope so all later break-side touch RSIs sit on/beyond it
        x0=bs[0][0]; r0=r[x0]; sl_=[(r[q[0]]-r0)/(q[0]-x0) for q in bs[1:] if q[0]>x0]
        if sl_:
            m=min(sl_) if d==-1 else max(sl_)
            lim=(sig+6) if sig is not None else end
            for j in range(tdet,min(len(c)-1,lim)+1):
                if (r[j]<r0+m*(j-x0)) if d==-1 else (r[j]>r0+m*(j-x0)):
                    if j>end and sig is None: break
                    cands.append(('RSI',j)); break
        if sig is not None: cands.append(('CLOSE',sig))
        for name,j in cands:
            en=c[j]; sl=stop_at(j); risk=abs(en-sl)
            if risk<=0 or (d*(sl-en))>0: continue
            base=Bk(sig) if (sig is not None and j>=sig) else Bk(j)
            tp3=base+d*w['w1']
            if d*(tp3-en)<=0: continue
            lv=[q[1] for q in bs]+[ema[j]]
            lv=sorted([x for x in lv if d*(x-en)>=0.5*risk and d*(tp3-x)>0], key=lambda x:abs(x-en))
            tp1=lv[0] if lv else (en+tp3)/2; tp2=(tp1+tp3)/2
            R,Rn,jx,why=manage(d,j,en,sl,[tp1,tp2,tp3],w,D,end,fail)
            rows.append(dict(sym=sym,tf=tf,entry=name,side='short' if d==-1 else 'long',time=pd.to_datetime(t[j],unit='ms'),
                en=en,sl=sl,tp1=tp1,tp3=tp3,risk_pct=risk/en*100,mm_pct=abs(tp3-en)/en*100,R=R,Rnet=Rn,bars=jx-j,exit=why,tp2=tp2,j=j,jx=jx,w=w))
    return rows,wstats
if __name__=='__main__':
    allr=[];alls=[]
    for s in ('BTCUSDT','ETHUSDT'):
        for tf in ('5m','15m'):
            rr,ws=backtest(s,tf); allr+=rr; alls+=ws; print(s,tf,len(rr),'trades',flush=True)
    pd.DataFrame(allr).drop(columns=['w']).to_csv('/home/user/mwc-notes/backtest/trades.csv',index=False)
    pd.DataFrame(alls).to_csv('/home/user/mwc-notes/backtest/wedges.csv',index=False)
