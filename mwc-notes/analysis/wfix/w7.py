# Wedge engine v7 = w6 + two fixes: (1) point 2 is chosen by trying each real swing on the other side
# (a running extreme since touch 1 that holds for pv bars), and must be the extreme of the 2nd test;
# (2) the max-gap rule is optional (maxSeg=None turns it off).
import sys; sys.path.insert(0, '/home/user/mwc-notes/backtest')
import numpy as np, w6
from w6 import atr14, tangent, touch
def checks(u, i, t, o, h, l, c, a, tol, y1, sA, x2, y2, P):
    sB = tangent(x2, y2, t, o, c, u != 1)
    A = lambda x: y1 + sA * (x - i); B = lambda x: y2 + sB * (x - x2)
    sU, sL = (sA, sB) if u == 1 else (sB, sA)
    if sU > 0 and sL > 0 and sL > sU: fam = -1
    elif sU < 0 and sL < 0 and sU < sL: fam = 1
    else: return None, 'family'
    if min(abs(sU), abs(sL)) < P['flat'] * max(abs(sU), abs(sL)): return None, 'flat'
    tests = [[i, y1, 1, i]]
    for j in range(i + 1, t + 1):
        tA = touch(u == 1, h[j], l[j], A(j), tol); tB = j >= x2 and touch(u != 1, h[j], l[j], B(j), tol)
        if tA == tB: continue
        ln = 1 if tA else 2; up = (ln == 1) == (u == 1); ext = h[j] if up else l[j]
        if tests[-1][2] == ln:
            if (ext > tests[-1][1]) if up else (ext < tests[-1][1]): tests[-1][0] = j; tests[-1][1] = ext
        else: tests.append([j, ext, ln, j])
    if len(tests) != 5 or t - tests[-1][3] > P['fresh']: return None, 'count'
    if P.get('p2own', True) and tests[1][0] != x2: return None, 'p2own'
    x5 = tests[-1][3]
    W = lambda x: ((A(x) - B(x)) if u == 1 else (B(x) - A(x)))
    w1 = W(i)
    if w1 < P['minW1'] * a or not (W(x5) > 0 and W(x5) < P['ratio'] * w1) or x5 - i < P['minLen']: return None, 'size'
    xs = [q[0] for q in tests]; d = np.diff(xs)
    if d.min() < P['minGap']: return None, 'mingap'
    if P['maxSeg'] is not None and d.max() > P['maxSeg'] * (x5 - i): return None, 'maxgap'
    if any(W(x) < P['crowd'] * tol for x in xs): return None, 'crowd'
    for (L0, F, isUp) in ((i, A, u == 1), (x2, B, u != 1)):
        jj = np.arange(L0 + 1, x5 + 1); dev = (h[jj] - F(jj)) if isUp else (F(jj) - l[jj])
        if (dev > tol).sum() > P['maxPierce'] or dev.max() > P['maxDev'] * a: return None, 'pierce'
    brk = 1 if ((fam == 1) == (u == 1)) else 2
    return dict(fam=fam, u=u, x1=i, y1=y1, sA=sA, x2=x2, y2=y2, sB=sB, tests=tests, brk=brk, found=t, w1=w1, maxGap=int(d.max())), 'ok'
def evaluate(u, i, t, o, h, l, c, atr, P, why=None, entry=None):
    a = atr[t]; tol = P['tol'] * a; pv = P['pv']
    y1 = h[i] if u == 1 else l[i]; sA = tangent(i, y1, t, o, c, u == 1)
    ext = None; ntry = 0
    for j in range(i + 1, t - pv + 1):
        v = l[j] if u == 1 else h[j]
        if ext is not None and not ((v <= ext) if u == 1 else (v >= ext)): continue
        ext = v
        if j - i < P['minGap']: continue
        nxt = l[j + 1:j + pv + 1].min() if u == 1 else h[j + 1:j + pv + 1].max()
        if (v > nxt) if u == 1 else (v < nxt): continue      # not a swing yet: a later bar goes further
        ntry += 1
        if entry is not None:
            sB0 = tangent(j, v, t, o, c, u != 1); Bs = v + sB0 * (entry - j)
            if not ((h[entry] >= Bs) if u == -1 else (l[entry] <= Bs)):
                if why is not None: why.append((j, v, 'entry'))
                continue
        r, w = checks(u, i, t, o, h, l, c, a, tol, y1, sA, j, v, P)
        if why is not None: why.append((j, v, w))
        if r: r['ntry'] = ntry; return r
    return None
def run(o, h, l, c, P, new=True, rec=None):
    ev = evaluate if new else w6.evaluate
    old = w6.evaluate
    if not new:
        P = dict(P); P['maxSeg'] = P['maxSeg'] if P['maxSeg'] is not None else 1e9
    w6.evaluate = ev
    try: return w6.run(o, h, l, c, P)
    finally: w6.evaluate = old
def run2(o, h, l, c, P):
    """Same engine loop as w6.run, with a choice of point-1 rule: P['p1']='look' (extreme of the prior N bars)
    or 'since' (extreme since the opposite extreme of the prior N bars, i.e. since price entered)."""
    N = len(c); atr = atr14(h, l, c); act = None; lastEnd = -1; out = dict(shown=0, signals=0, failed=0); found = []; pv = P['pv']; L = P['look']
    for t in range(L + 5, N):
        if act:
            w = act; tol = P['tol'] * atr[t]
            A = w['y1'] + w['sA'] * (t - w['x1']); B = w['y2'] + w['sB'] * (t - w['x2'])
            U, Lw = (A, B) if w['u'] == 1 else (B, A)
            Bk = Lw if w['fam'] == -1 else U; Op = U if w['fam'] == -1 else Lw
            brk = (c[t] < Bk) if w['fam'] == -1 else (c[t] > Bk); inv = (c[t] > Op) if w['fam'] == -1 else (c[t] < Op)
            if brk: out['signals'] += 1; w['sig'] = t; w['end'] = t; lastEnd = t; found.append(w); act = None; continue
            tOp = (h[t] >= Op - tol) if w['fam'] == -1 else (l[t] <= Op + tol); tBk = (l[t] <= Bk + tol) if w['fam'] == -1 else (h[t] >= Bk - tol)
            opLine = 3 - w['brk']
            if 'cur' not in w: w['cur'] = w['tests'][-1][2]
            if tOp != tBk:
                w['lastT'] = t; ln = opLine if tOp else w['brk']
                if ln != w['cur']:
                    w['cur'] = ln
                    if ln == opLine: inv = True
            wait = max(P['waitMin'], P['waitMul'] * w['maxGap'])
            if inv or t - w.get('lastT', w['tests'][-1][3]) > wait or (U - Lw) <= 0:
                out['failed'] += 1; w['end'] = t; w['fail'] = True; found.append(w); act = None
            continue
        best = None
        for k in range(8, P['maxSp'] + 1):
            i = t - k
            if i < L + pv or i < lastEnd: break
            for u in (1, -1):
                if u == 1:
                    s = i - L if P['p1'] == 'look' else i - L + int(np.argmin(l[i - L:i][::-1][::-1])) if False else i - L
                    if P['p1'] == 'since': s = i - L + int(np.where(l[i - L:i] == l[i - L:i].min())[0][-1])
                    ok = h[i] >= h[s:i].max() and h[i] >= h[i + 1:i + pv + 1].max()
                else:
                    s = i - L
                    if P['p1'] == 'since': s = i - L + int(np.where(h[i - L:i] == h[i - L:i].max())[0][-1])
                    ok = l[i] <= l[s:i].min() and l[i] <= l[i + 1:i + pv + 1].min()
                ent = None
                if P['p1'] == 'entered' and not ok:
                    if u == 1:
                        s2 = i - L + int(np.where(l[i - L:i] == l[i - L:i].min())[0][-1]); ok = h[i] >= h[s2:i].max() and h[i] >= h[i + 1:i + pv + 1].max()
                    else:
                        s2 = i - L + int(np.where(h[i - L:i] == h[i - L:i].max())[0][-1]); ok = l[i] <= l[s2:i].min() and l[i] <= l[i + 1:i + pv + 1].min()
                    ent = s2
                if not ok: continue
                r = evaluate(u, i, t, o, h, l, c, atr, P, entry=ent)
                if r: best = r
        if best: act = best; out['shown'] += 1
    return out, found
