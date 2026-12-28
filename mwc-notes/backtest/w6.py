# Wedge engine v6 - strict rules from MWC's wedge video + his Telegram ETH walkthrough + user's rules.
# u = side of touch 1 (+1 upper line, -1 lower line). Family from slopes: rising (both up, lower steeper) breaks DOWN,
# falling (both down, upper steeper) breaks UP. 5 alternating touches; clusters count once.
import numpy as np, pandas as pd
def atr14(h,l,c):
    tr=np.maximum(h,np.r_[c[0],c[:-1]])-np.minimum(l,np.r_[c[0],c[:-1]])
    return pd.Series(tr).ewm(alpha=1/14,adjust=False).mean().values
P0=dict(tol=0.3,ratio=0.65,maxSp=150,look=20,flat=0.3,minGap=3,maxSeg=0.5,minLen=15,minW1=3.0,crowd=4.0,maxPierce=2,maxDev=1.5,fresh=2,pv=2,waitMul=1.5,waitMin=5)
def tangent(xa,ya,xb,o,c,tops):
    j=np.arange(xa+1,xb+1); v=np.maximum(o[j],c[j]) if tops else np.minimum(o[j],c[j]); sl=(v-ya)/(j-xa)
    return sl.max() if tops else sl.min()
def touch(u_line_is_upper,hj,lj,Lv,tol): return (hj>=Lv-tol) if u_line_is_upper else (lj<=Lv+tol)
def evaluate(u,i,t,o,h,l,c,atr,P):
    a=atr[t]; tol=P['tol']*a
    y1=h[i] if u==1 else l[i]; sA=tangent(i,y1,t,o,c,u==1); A=lambda x:y1+sA*(x-i)
    left=False; k=None
    for j in range(i+1,t+1):
        Av=A(j)
        away=(h[j]<Av-2*tol) if u==1 else (l[j]>Av+2*tol)
        if away: left=True
        elif left and touch(u==1,h[j],l[j],Av,tol): k=j; break
    if k is None or k-i<2: return None
    seg=np.arange(i+1,k); x2=seg[np.argmin(l[seg])] if u==1 else seg[np.argmax(h[seg])]; y2=l[x2] if u==1 else h[x2]
    if x2>=t: return None
    sB=tangent(x2,y2,t,o,c,u!=1); B=lambda x:y2+sB*(x-x2)
    sU,sL=(sA,sB) if u==1 else (sB,sA)
    if sU>0 and sL>0 and sL>sU: fam=-1          # rising wedge -> short
    elif sU<0 and sL<0 and sU<sL: fam=1         # falling wedge -> long
    else: return None
    if min(abs(sU),abs(sL))<P['flat']*max(abs(sU),abs(sL)): return None
    tests=[[i,y1,1,i]]
    for j in range(i+1,t+1):
        tA=touch(u==1,h[j],l[j],A(j),tol); tB=j>=x2 and touch(u!=1,h[j],l[j],B(j),tol)
        if tA==tB: continue
        ln=1 if tA else 2; up=(ln==1)==(u==1); ext=h[j] if up else l[j]
        if tests[-1][2]==ln:
            if (ext>tests[-1][1]) if up else (ext<tests[-1][1]): tests[-1][0]=j; tests[-1][1]=ext
        else: tests.append([j,ext,ln,j])
    if len(tests)!=5 or t-tests[-1][3]>P['fresh']: return None
    x5=tests[-1][3]
    W=lambda x:((A(x)-B(x)) if u==1 else (B(x)-A(x)))
    w1=W(i)
    if w1<P['minW1']*a or not (W(x5)>0 and W(x5)<P['ratio']*w1) or x5-i<P['minLen']: return None
    xs=[q[0] for q in tests]; d=np.diff(xs)
    if d.min()<P['minGap'] or d.max()>P['maxSeg']*(x5-i): return None
    if any(W(x)<P['crowd']*tol for x in xs): return None
    for (L0,F,isUp) in ((i,A,u==1),(x2,B,u!=1)):
        jj=np.arange(L0+1,x5+1); dev=(h[jj]-F(jj)) if isUp else (F(jj)-l[jj])
        if (dev>tol).sum()>P['maxPierce'] or dev.max()>P['maxDev']*a: return None
    # which line breaks: rising -> lower, falling -> upper
    brk=1 if ((fam==1)==(u==1)) else 2     # 1 = A-line, 2 = B-line
    return dict(fam=fam,u=u,x1=i,y1=y1,sA=sA,x2=x2,y2=y2,sB=sB,tests=tests,brk=brk,found=t,w1=w1,maxGap=int(d.max()))
def run(o,h,l,c,P=P0):
    N=len(c); atr=atr14(h,l,c); act=None; lastEnd=-1; out=dict(shown=0,signals=0,failed=0); found=[]; pv=P['pv']
    for t in range(P['look']+5,N):
        if act:
            w=act; tol=P['tol']*atr[t]
            A=w['y1']+w['sA']*(t-w['x1']); B=w['y2']+w['sB']*(t-w['x2'])
            U,L=(A,B) if w['u']==1 else (B,A)
            Bk=L if w['fam']==-1 else U; Op=U if w['fam']==-1 else L
            brk=(c[t]<Bk) if w['fam']==-1 else (c[t]>Bk)
            inv=(c[t]>Op) if w['fam']==-1 else (c[t]<Op)
            if brk: out['signals']+=1; w['sig']=t; w['end']=t; lastEnd=t; found.append(w); act=None; continue
            tOp=(h[t]>=Op-tol) if w['fam']==-1 else (l[t]<=Op+tol)
            tBk=(l[t]<=Bk+tol) if w['fam']==-1 else (h[t]>=Bk-tol)
            opLine=3-w['brk']
            if 'cur' not in w: w['cur']=w['tests'][-1][2]
            if tOp!=tBk:
                w['lastT']=t; ln=opLine if tOp else w['brk']
                if ln!=w['cur']:
                    w['cur']=ln
                    if ln==opLine: inv=True
            wait=max(P['waitMin'],P['waitMul']*w['maxGap'])
            if inv or t-w.get('lastT',w['tests'][-1][3])>wait or (U-L)<=0:
                out['failed']+=1; w['end']=t; w['fail']=True; found.append(w); act=None
            continue
        best=None
        for k in range(8,P['maxSp']+1):
            i=t-k
            if i<P['look']+pv or i<lastEnd: break
            if i+pv>t: continue
            for u in (1,-1):
                if u==1: ok=h[i]>=h[i-P['look']:i].max() and h[i]>=h[i+1:i+pv+1].max()
                else: ok=l[i]<=l[i-P['look']:i].min() and l[i]<=l[i+1:i+pv+1].min()
                if not ok: continue
                r=evaluate(u,i,t,o,h,l,c,atr,P)
                if r: best=r
        if best: act=best; out['shown']+=1
    return out,found
