import sys, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0,'/home/user/mwc-notes/backtest'); import mwc_wedge_bt as M, load, w6
picks=[('BTCUSDT','15m'),('ETHUSDT','15m'),('BTCUSDT','5m'),('ETHUSDT','5m')]
rng=np.random.default_rng(7); sel=[]
for s,tf in picks:
    D=load.load(s,tf); rr,_=M.backtest(s,tf); R=pd.DataFrame(rr); L=R[R.exit=='stop']
    for e,n in (('CLOSE',1),('RSI',1),('AGG',1)) if tf=='15m' else (('CLOSE',1),('RSI',1)):
        g=L[L.entry==e]
        if len(g): sel.append((D,g.iloc[rng.integers(len(g))]))
fig=plt.figure(figsize=(22,6.2*((len(sel)+1)//2)))
gs=fig.add_gridspec(((len(sel)+1)//2)*2,2,height_ratios=[3,1]*((len(sel)+1)//2),hspace=0.35,wspace=0.12)
for k,(D,r) in enumerate(sel):
    o,h,l,c,t=D['o'],D['h'],D['l'],D['c'],D['t']; w=r.w; j,jx=int(r.j),int(r.jx)
    rs=M.rsi(c); ema=pd.Series(c).ewm(span=200,adjust=False).mean().values
    a=max(0,w['x1']-15); b=min(len(c),jx+15)
    ax=fig.add_subplot(gs[(k//2)*2,k%2]); axr=fig.add_subplot(gs[(k//2)*2+1,k%2],sharex=ax)
    for i in range(a,b):
        up=c[i]>=o[i]; ax.plot([i,i],[l[i],h[i]],color='k',lw=.6)
        ax.add_patch(plt.Rectangle((i-.35,min(o[i],c[i])),.7,max(abs(c[i]-o[i]),1e-9),fc='#26a69a' if up else '#ef5350',ec='none'))
    A=lambda x:w['y1']+w['sA']*(x-w['x1']); B=lambda x:w['y2']+w['sB']*(x-w['x2']); xe=max(w['end'],j)
    ax.plot([w['x1'],xe],[A(w['x1']),A(xe)],color='#7b1fa2',lw=1.8); ax.plot([w['x2'],xe],[B(w['x2']),B(xe)],color='#7b1fa2',lw=1.8)
    yr=h[a:b].max()-l[a:b].min()
    for q,tt in enumerate(w['tests']):
        hi=(tt[2]==1)==(w['u']==1)
        ax.text(tt[0],tt[1]+(yr*.03 if hi else -yr*.03),str(q+1),ha='center',va='center',color='white',fontsize=9,weight='bold',bbox=dict(boxstyle='circle,pad=.15',fc='#7b1fa2',ec='none'))
    ax.plot(range(a,b),ema[a:b],color='#ff9800',lw=1,alpha=.8,label='200 EMA')
    sh=r.side=='short'
    ax.plot(j,r.en,'v' if sh else '^',color='blue',ms=13,zorder=5)
    for y,lab,cl in ((r.sl,'stop','red'),(r.tp1,'TP1','green'),(r.tp2,'TP2','green'),(r.tp3,'TP3 (measured move)','darkgreen')):
        ax.hlines(y,j,b-1,colors=cl,linestyles='--',lw=1); ax.text(b-1,y,' '+lab,va='center',fontsize=8,color=cl)
    ax.hlines(r.en,j,jx,colors='blue',lw=1); ax.plot(jx,r.sl,'x',color='red',ms=11,mew=3)
    lo=min(l[a:b].min(),r.tp3); hi_=max(h[a:b].max(),r.sl); ax.set_ylim(lo-(hi_-lo)*.05,hi_+(hi_-lo)*.08)
    ttl=pd.to_datetime(t[j],unit='ms').strftime('%Y-%m-%d %H:%M')
    kind='rising wedge -> SHORT' if sh else 'falling wedge -> LONG'
    ax.set_title(f"#{k+1}  {r.sym} {r.tf}  {kind}  |  entry: {r.entry}  {ttl} UTC  |  stop {r.risk_pct:.2f}% away  |  result {r.Rnet:+.2f}R",fontsize=10.5)
    ax.grid(alpha=.15); ax.tick_params(labelbottom=False)
    axr.plot(range(a,b),rs[a:b],color='#7e57c2',lw=1); axr.axhline(70,ls=':',c='gray'); axr.axhline(30,ls=':',c='gray'); axr.set_ylim(10,90)
    bs=[q for q in w['tests'] if q[2]==w['brk']]; x0=bs[0][0]; r0=rs[x0]
    sl_=[(rs[q[0]]-r0)/(q[0]-x0) for q in bs[1:]]
    if sl_:
        m=min(sl_) if sh else max(sl_); axr.plot([x0,j],[r0,r0+m*(j-x0)],color='blue',lw=1.2)
    axr.axvline(j,color='blue',lw=.8,ls=':')
    tk=np.linspace(a,b-1,6).astype(int); axr.set_xticks(tk); axr.set_xticklabels([pd.to_datetime(t[x],unit='ms').strftime('%m-%d %H:%M') for x in tk],fontsize=8); axr.set_ylabel('RSI',fontsize=8)
fig.suptitle('Losing MWC wedge trades (random sample, full stop-outs). Blue triangle = entry, red X = stopped out. Purple numbers = wedge touches.',fontsize=13,y=.995)
plt.savefig('/home/user/mwc-notes/wedge_losing_trades.png',dpi=80,bbox_inches='tight')
print(len(sel))
