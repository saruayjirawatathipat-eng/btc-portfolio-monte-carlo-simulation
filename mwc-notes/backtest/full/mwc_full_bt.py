# MWC short-term playbook, full backtest: $100,000 portfolio, BTC + ETH USDT perps, 23 Dec 2025 - 22 Dec 2026.
# Setup A: deviation of a prior high/low -> 50 EMA (5m).  Setup B: wedge, RSI-break entry (15m).
# Setup C: mean reversion after a fast run into a level (5m).
# Portfolio rules (his hard rules): risk 1% of equity per trade, max 3 trades a day, stop after 2 losses a day,
# one position per coin, leverage cap 10x. Fees 0.05% per side on every fill.
import sys, json, pickle, numpy as np, pandas as pd
sys.path.insert(0, '/home/user/mwc-notes/backtest')
import w6, load

START = pd.Timestamp('2025-12-23').value // 10**6
FEE = 0.0005
BE_PCT = 0.003          # stop to entry after +0.3%
VIOLENT_ATR = 6.0       # run of >= 6 ATR in the last hour = violent -> 200 EMA target
OUT = '/home/user/mwc-notes/backtest/full/'

# ---------------- indicators ----------------
def ema(x, n): return pd.Series(x).ewm(span=n, adjust=False).mean().values
def rsi(c, n=14):
    d = np.diff(c, prepend=c[0])
    up = pd.Series(np.maximum(d, 0)).ewm(alpha=1/n, adjust=False).mean()
    dn = pd.Series(np.maximum(-d, 0)).ewm(alpha=1/n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, 1e-12))).values
def cipher_b(h, l, c):
    """VuManChu Cipher B WaveTrend: red dot = wt1 crosses under wt2 with wt2 >= 53; green = cross up with wt2 <= -53."""
    ap = (h + l + c) / 3; esa = ema(ap, 9); de = ema(np.abs(ap - esa), 9)
    ci = (ap - esa) / (0.015 * np.where(de == 0, 1e-12, de))
    wt1 = ema(ci, 12); wt2 = pd.Series(wt1).rolling(4).mean().values
    prev_above = np.r_[False, wt1[:-1] > wt2[:-1]]; prev_below = np.r_[False, wt1[:-1] < wt2[:-1]]
    red = (wt1 < wt2) & prev_above & (wt2 >= 53)
    green = (wt1 > wt2) & prev_below & (wt2 <= -53)
    return red, green
def pivots(h, l, k):
    H = pd.Series(h).rolling(2*k+1, center=True).max().values
    L = pd.Series(l).rolling(2*k+1, center=True).min().values
    return np.where(h == H)[0], np.where(l == L)[0]

def prep(sym, tf):
    D = load.load(sym, tf); o, h, l, c = D['o'], D['h'], D['l'], D['c']
    D['atr'] = w6.atr14(h, l, c); D['e50'] = ema(c, 50); D['e200'] = ema(c, 200); D['r'] = rsi(c)
    D['red'], D['green'] = cipher_b(h, l, c)
    ph2, pl2 = pivots(h, l, 2); D['ph2'] = np.zeros(len(c), bool); D['ph2'][ph2] = True
    D['pl2'] = np.zeros(len(c), bool); D['pl2'][pl2] = True
    D['ph6'], D['pl6'] = pivots(h, l, 6)
    rh, rl = pivots(D['r'], D['r'], 2); D['rph'], D['rpl'] = rh, rl
    D['sym'], D['tf'] = sym, tf
    return D

# ---------------- RSI trendline ----------------
def rsi_line(D, j, d):
    """d=-1 (short): rising line under the last two rising RSI lows. d=+1 (long): falling line over RSI highs."""
    r = D['r']; idx = D['rpl'] if d == -1 else D['rph']
    a = np.searchsorted(idx, j - 40); b = np.searchsorted(idx, j - 1)
    cand = idx[a:b]
    if len(cand) < 2: return None
    p2 = cand[-1]
    for p1 in cand[-2::-1]:
        if (r[p1] < r[p2]) if d == -1 else (r[p1] > r[p2]):
            return p2, r[p2], (r[p2] - r[p1]) / (p2 - p1)
    return None
def rsi_break(D, j, d):
    ln = rsi_line(D, j, d)
    if ln is None: return False
    r = D['r']; p2, r2, m = ln; v = lambda x: r2 + m * (x - p2)
    if d == -1: return r[j] < v(j) and any(r[k] >= v(k) for k in range(p2 + 1, j))
    return r[j] > v(j) and any(r[k] <= v(k) for k in range(p2 + 1, j))

# ---------------- levels for targets ----------------
def levels_between(D, j, d, near, far, age=288):
    """Pivot highs/lows (k=6, confirmed) from the last `age` bars, strictly between near and far in the trade direction."""
    out = []
    for idx, arr in ((D['ph6'], D['h']), (D['pl6'], D['l'])):
        a = np.searchsorted(idx, j - age); b = np.searchsorted(idx, j - 6)
        for p in idx[a:b]:
            x = arr[p]
            if (far < x < near) if d == -1 else (near < x < far): out.append(x)
    return sorted(set(out), key=lambda x: abs(x - near))

def build_targets(D, j, d, en, risk, ext_hi_lo):
    """His target rules: a level in the way first, then the 50 EMA; 200 EMA if the run in was violent
    (50 EMA = derisk); otherwise the next level beyond the 50 EMA."""
    e50, e200, atr, l, h = D['e50'][j], D['e200'][j], D['atr'][j], D['l'], D['h']
    if d * (e50 - en) <= 0: return None, False                      # 50 EMA must be on the target side
    run = (ext_hi_lo - l[max(0, j-12):j+1].min()) if d == -1 else (h[max(0, j-12):j+1].max() - ext_hi_lo)
    violent = run >= VIOLENT_ATR * atr
    t = []
    lv = levels_between(D, j, d, en + d*0.5*risk, e50 * (1 - d*0.0005))  # level between entry and EMA
    if lv: t.append(('p', lv[0]))
    t.append(('e50',))
    if violent and d * (e200 - e50) > 0: t.append(('e200',))
    else:
        beyond = levels_between(D, j, d, e50 * (1 + d*0.001), e50 * (1 + d*0.05))
        if beyond: t.append(('p', beyond[0]))
    return t, violent

def tprice(D, tg, j):
    return tg[1] if tg[0] == 'p' else D[tg[0]][j]

# ---------------- trade management ----------------
def manage(D, d, j0, en, sl, tgts, level=None, maxhold=288, wedge_fail_bar=None, opline=None):
    o, h, l, c, atr = D['o'], D['h'], D['l'], D['c'], D['atr']
    N = len(c); risk = abs(en - sl); left = 1.0; R = 0.0; fee = FEE * en / risk
    st = sl; hit = 0; n = len(tgts); fills = []
    for j in range(j0 + 1, min(N, j0 + 1 + maxhold)):
        # 1) stop first (conservative)
        if (h[j] >= st) if d == -1 else (l[j] <= st):
            px = st if not ((o[j] > st) if d == -1 else (o[j] < st)) else o[j]
            R += left * d * (px - en) / risk; fee += left * FEE * px / risk; fills.append((j, px, left, 'stop'))
            return dict(R=R, Rnet=R - fee, jx=j, exit='stop' if hit == 0 else f'stop after TP{hit}', fills=fills)
        # 2) targets in order
        for q in range(hit, n):
            tp = tprice(D, tgts[q], j)
            if d * (tp - en) <= 0: tp = en + d * 0.5 * risk         # dynamic EMA crossed entry: never fill on the wrong side
            if not ((l[j] <= tp) if d == -1 else (h[j] >= tp)): break
            px = tp if not ((o[j] < tp) if d == -1 else (o[j] > tp)) else o[j]
            part = left if q == n - 1 else 1.0 / n
            R += part * d * (px - en) / risk; fee += part * FEE * px / risk; left -= part; hit = q + 1
            fills.append((j, px, part, f'TP{hit}'))
        if left <= 1e-9:
            return dict(R=R, Rnet=R - fee, jx=j, exit=f'TP{hit} (all)', fills=fills)
        # 3) invalidation before the first target: price reclaims the level and holds (2 closes)
        if hit == 0 and level is not None and j >= j0 + 1:
            if (c[j] > level and c[j-1] > level) if d == -1 else (c[j] < level and c[j-1] < level):
                R += left * d * (c[j] - en) / risk; fee += left * FEE * c[j] / risk; fills.append((j, c[j], left, 'inval'))
                return dict(R=R, Rnet=R - fee, jx=j, exit='invalidated', fills=fills)
        if hit == 0 and opline is not None:                          # wedge: close back beyond the opposite line
            if (c[j] > opline(j)) if d == -1 else (c[j] < opline(j)):
                R += left * d * (c[j] - en) / risk; fee += left * FEE * c[j] / risk; fills.append((j, c[j], left, 'inval'))
                return dict(R=R, Rnet=R - fee, jx=j, exit='invalidated', fills=fills)
        if hit == 0 and wedge_fail_bar is not None and j == wedge_fail_bar:
            R += left * d * (c[j] - en) / risk; fee += left * FEE * c[j] / risk; fills.append((j, c[j], left, 'inval'))
            return dict(R=R, Rnet=R - fee, jx=j, exit='wedge failed', fills=fills)
        # 4) stop to entry after +0.3% or after TP1; trail behind the last lower high / higher low after TP1
        fav = (en - l[j]) / en if d == -1 else (h[j] - en) / en
        if hit >= 1 or fav >= BE_PCT:
            st = min(st, en) if d == -1 else max(st, en)
        if hit >= 1:
            p = j - 2
            if p > j0:
                if d == -1 and D['ph2'][p]: st = min(st, h[p] + 0.1 * atr[j])
                if d == 1 and D['pl2'][p]: st = max(st, l[p] - 0.1 * atr[j])
    j = min(N - 1, j0 + maxhold)
    R += left * d * (c[j] - en) / risk; fee += left * FEE * c[j] / risk; fills.append((j, c[j], left, 'time'))
    return dict(R=R, Rnet=R - fee, jx=j, exit='time', fills=fills)

def passes_checklist(D, j, d, en, risk, tgts):
    fin = tprice(D, tgts[-1], j)
    dist = d * (fin - en)
    return dist >= 0.005 * en and dist >= 1.5 * risk

def mk(D, setup, d, j, en, sl, tgts, res, extra):
    t = D['t']
    return dict(sym=D['sym'], tf=D['tf'], setup=setup, side='short' if d == -1 else 'long',
                t_in=int(t[j]), t_out=int(t[res['jx']]), j=j, jx=res['jx'], en=en, sl=sl,
                stop_pct=abs(en - sl) / en * 100, targets=[round(tprice(D, g, j), 6) for g in tgts],
                tg_kind=[g[0] for g in tgts], R=res['R'], Rnet=res['Rnet'], exit=res['exit'],
                fills=[(int(a), float(b), float(cc), s) for a, b, cc, s in res['fills']], **extra)

# ---------------- Setup A: deviation -> 50 EMA (5m) ----------------
def setup_A(D, K=12, AGE=288):
    o, h, l, c, t, atr, r = D['o'], D['h'], D['l'], D['c'], D['t'], D['atr'], D['r']
    N = len(c); PH, PL = pivots(h, l, K); PH = set(PH.tolist()); PL = set(PL.tolist())
    act = {-1: [], 1: []}; rows = []
    for tt in range(K + 20, N - 1):
        p = tt - K
        if p in PH: act[-1].append(dict(L=h[p], p=p, st=0, s0=None, sh=None, ca=0))
        if p in PL: act[1].append(dict(L=l[p], p=p, st=0, s0=None, sh=None, ca=0))
        for d in (-1, 1):
            trig = []; keep = []
            for lv in act[d]:
                if tt - lv['p'] > AGE: continue
                L = lv['L']
                beyond = (h[tt] > L) if d == -1 else (l[tt] < L)
                back = (c[tt] < L) if d == -1 else (c[tt] > L)
                if lv['st'] == 0:
                    if beyond:
                        lv['s0'] = tt; lv['sh'] = h[tt] if d == -1 else l[tt]
                        if back: trig.append((L, lv['p'], lv['s0'], lv['sh']))
                        else: lv['st'] = 1; lv['ca'] = 1
                else:
                    lv['sh'] = max(lv['sh'], h[tt]) if d == -1 else min(lv['sh'], l[tt])
                    if back: trig.append((L, lv['p'], lv['s0'], lv['sh'])); lv['st'] = 0
                    else:
                        lv['ca'] += 1
                        if lv['ca'] >= 2: continue          # two closes beyond = real breakout, level gone
                keep.append(lv)
            act[d] = keep
            if not trig or t[tt] < START: continue
            # most significant level: the highest high (short) / lowest low (long) that was swept
            L, p, s0, sh = max(trig) if d == -1 else min(trig)
            j = tt
            if s0 - p < 3: continue
            pull = l[p+1:s0].min() if d == -1 else h[p+1:s0].max()   # price must have left the level first
            if (L - pull if d == -1 else pull - L) < 1.5 * atr[j]: continue
            w0 = max(0, s0 - 3)
            div = (r[s0:j+1].max() < r[p-1:p+2].max()) if d == -1 else (r[s0:j+1].min() > r[p-1:p+2].min())
            dot = (D['red'] if d == -1 else D['green'])[w0:j+1].any()
            brk = any(rsi_break(D, k, d) for k in range(s0, j + 1))
            nsig = int(div) + int(dot) + int(brk)
            if nsig < 2: continue
            en = c[j]; sl = sh + d * -1 * 0.1 * atr[j]
            risk = abs(en - sl)
            if risk <= 0: continue
            tg, violent = build_targets(D, j, d, en, risk, sh)
            if tg is None or not passes_checklist(D, j, d, en, risk, tg): continue
            res = manage(D, d, j, en, sl, tg, level=L)
            rows.append(mk(D, 'A deviation', d, j, en, sl, tg, res,
                           dict(level=L, piv=int(p), s0=int(s0), sweep=sh, div=bool(div), dot=bool(dot), rsibrk=bool(brk), violent=bool(violent))))
    return rows

# ---------------- Setup C: mean reversion after a fast run (5m) ----------------
def setup_C(D, K=12, AGE=2016):
    o, h, l, c, t, atr, r, e50 = D['o'], D['h'], D['l'], D['c'], D['t'], D['atr'], D['r'], D['e50']
    N = len(c); PH, PL = pivots(h, l, K); PH = set(PH.tolist()); PL = set(PL.tolist())
    act = {-1: [], 1: []}; rows = []; last_s = {-1: -99, 1: -99}
    for tt in range(K + 20, N - 4):
        p = tt - K
        if p in PH: act[-1].append([h[p], p, 0])
        if p in PL: act[1].append([l[p], p, 0])
        for d in (-1, 1):
            keep = []
            for lv in act[d]:
                if tt - lv[1] > AGE: continue
                closed_beyond = (c[tt] > lv[0]) if d == -1 else (c[tt] < lv[0])
                lv[2] = lv[2] + 1 if closed_beyond else 0
                if lv[2] >= 2: continue
                keep.append(lv)
            act[d] = keep
            if t[tt] < START or tt - last_s[d] < 6: continue
            s = tt; a = atr[s]
            ext = h[s] if d == -1 else l[s]
            ob = (r[s] >= 75) if d == -1 else (r[s] <= 25)
            if not ob: continue
            stretch = (ext - e50[s]) * -d
            fast = (h[s] - l[s-12:s+1].min()) if d == -1 else (h[s-12:s+1].max() - l[s])
            if stretch < 4 * a or fast < 4 * a: continue
            lvls = [lv for lv in act[d] if ((lv[0] - 0.3*a <= h[s] <= lv[0] + 1.0*a) if d == -1 else (lv[0] - 1.0*a <= l[s] <= lv[0] + 0.3*a))]
            if not lvls: continue
            L = min(lvls, key=lambda lv: abs(lv[0] - ext))[0]; p = min(lvls, key=lambda lv: abs(lv[0] - ext))[1]
            last_s[d] = s
            for j in range(s, s + 4):
                dot = (D['red'] if d == -1 else D['green'])[j]
                cross = (r[j-1] >= 70 and r[j] < 70) if d == -1 else (r[j-1] <= 30 and r[j] > 30)
                brk = rsi_break(D, j, d)
                if not (dot or cross or brk): continue
                sw = h[s:j+1].max() if d == -1 else l[s:j+1].min()
                en = c[j]; sl = sw - d * 0.1 * atr[j]; risk = abs(en - sl)
                if risk <= 0 or d * (en - L) > 0.5 * a: break       # must still be at the level
                div = (r[s:j+1].max() < r[p-1:p+2].max()) if d == -1 else (r[s:j+1].min() > r[p-1:p+2].min())
                tg, violent = build_targets(D, j, d, en, risk, sw)
                if tg is None or not passes_checklist(D, j, d, en, risk, tg): break
                res = manage(D, d, j, en, sl, tg, level=L)
                rows.append(mk(D, 'C mean reversion', d, j, en, sl, tg, res,
                               dict(level=L, piv=int(p), s0=int(s), sweep=sw, div=bool(div), dot=bool(dot), rsibrk=bool(brk or cross), violent=bool(violent))))
                break
    return rows

# ---------------- Setup B: wedge, RSI-break entry (15m) ----------------
def setup_B(D):
    o, h, l, c, t, atr, r = D['o'], D['h'], D['l'], D['c'], D['t'], D['atr'], D['r']
    _, found = w6.run(o, h, l, c); rows = []
    for w in found:
        if t[w['found']] < START: continue
        d = w['fam']
        A = lambda x, w=w: w['y1'] + w['sA'] * (x - w['x1']); B = lambda x, w=w: w['y2'] + w['sB'] * (x - w['x2'])
        Bk = A if w['brk'] == 1 else B; Op = B if w['brk'] == 1 else A
        tests = w['tests']; x5 = tests[-1][3]; tdet = w['found']; end = w['end']; fail = bool(w.get('fail')); sig = w.get('sig')
        bs = [q for q in tests if q[2] == w['brk']]; os_ = [q for q in tests if q[2] != w['brk']]
        x0 = bs[0][0]; r0 = r[x0]
        sl_ = [(r[q[0]] - r0) / (q[0] - x0) for q in bs[1:] if q[0] > x0]
        if not sl_: continue
        m = min(sl_) if d == -1 else max(sl_)
        lim = (sig + 6) if sig is not None else end; j = None
        for k in range(tdet, min(len(c) - 1, lim) + 1):
            if (r[k] < r0 + m * (k - x0)) if d == -1 else (r[k] > r0 + m * (k - x0)):
                if k > end and sig is None: break
                j = k; break
        if j is None: continue
        # momentum confirmation: RSI break (entry) + Cipher B dot near point 5 or divergence on the opposite line
        dot = (D['red'] if d == -1 else D['green'])[max(0, x5 - 3):j + 1].any()
        div = len(os_) >= 2 and ((r[os_[-1][0]] < r[os_[-2][0]]) if d == -1 else (r[os_[-1][0]] > r[os_[-2][0]]))
        if not (dot or div): continue
        W = abs(A(j) - B(j))
        if W < 0.2 * w['w1']: continue                           # not at the very tip
        en = c[j]; tol = w6.P0['tol']
        sl = (max(Op(j), h[x5:j+1].max()) + tol * atr[j]) if d == -1 else (min(Op(j), l[x5:j+1].min()) - tol * atr[j])
        risk = abs(en - sl)
        if risk <= 0 or d * (sl - en) > 0: continue
        base = Bk(sig) if (sig is not None and j >= sig) else Bk(j)
        tp3 = base + d * w['w1']
        if d * (tp3 - en) <= 0: continue
        lv = [q[1] for q in bs] + [D['e200'][j]]
        lv = sorted([x for x in lv if d * (x - en) >= 0.5 * risk and d * (tp3 - x) > 0], key=lambda x: abs(x - en))
        tp1 = lv[0] if lv else (en + tp3) / 2; tp2 = (tp1 + tp3) / 2
        tg = [('p', tp1), ('p', tp2), ('p', tp3)]
        if not passes_checklist(D, j, d, en, risk, tg): continue
        res = manage(D, d, j, en, sl, tg, maxhold=200, wedge_fail_bar=end if fail else None,
                     opline=lambda x, Op=Op: Op(x))
        rows.append(mk(D, 'B wedge', d, j, en, sl, tg, res,
                       dict(level=None, piv=int(tests[0][3]), s0=int(x5), sweep=None, div=bool(div), dot=bool(dot), rsibrk=True, violent=False,
                            wedge=dict(x1=w['x1'], y1=w['y1'], sA=w['sA'], x2=w['x2'], y2=w['y2'], sB=w['sB'],
                                       tests=[[int(q[0]), float(q[1]), int(q[2])] for q in tests], sig=(int(sig) if sig is not None else None), w1=float(w['w1'])))))
    return rows

# ---------------- portfolio ----------------
def portfolio(trades, start=100_000.0, risk_pct=0.01, max_trades=3, max_losses=2, lev_cap=10.0, fee=FEE):
    pr = {'A deviation': 0, 'B wedge': 1, 'C mean reversion': 2}
    trades = sorted(trades, key=lambda x: (x['t_in'], pr[x['setup']]))
    eq = start; open_ = []; taken = []; day_n = {}; closed = []
    for tr in trades:
        ti = tr['t_in']
        # settle positions closed before this entry
        still = []
        for p in open_:
            if p['t_out'] <= ti: eq += p['pnl']; closed.append(p)
            else: still.append(p)
        open_ = still
        if any(p['sym'] == tr['sym'] for p in open_): continue
        day = ti // 86_400_000
        if day_n.get(day, 0) >= max_trades: continue
        losses_today = sum(1 for p in closed if p['t_out'] // 86_400_000 == day and p['R'] < -0.05)
        if losses_today >= max_losses: continue
        risk_usd = eq * risk_pct
        notional = risk_usd / (tr['stop_pct'] / 100)
        scale = min(1.0, lev_cap * eq / notional)
        # fees re-priced at this run's fee level
        fee_R = (tr['R'] - tr['Rnet']) * fee / FEE
        pnl = risk_usd * scale * (tr['R'] - fee_R)
        p = dict(tr, risk_usd=risk_usd * scale, notional=notional * scale, pnl=pnl,
                 fees_usd=risk_usd * scale * fee_R, eq_before=eq)
        open_.append(p); taken.append(p); day_n[day] = day_n.get(day, 0) + 1
    for p in open_: eq += p['pnl']; closed.append(p)
    return eq, taken

def stats(taken, start=100_000.0):
    df = pd.DataFrame(taken).sort_values('t_out')
    eqc = start + df['pnl'].cumsum()
    peak = np.maximum.accumulate(np.r_[start, eqc.values])[1:]
    dd = ((eqc.values - peak) / peak).min() * 100
    wins = df[df['pnl'] > 0]; loss = df[df['pnl'] <= 0]
    return dict(final=round(eqc.iloc[-1], 2), ret_pct=round((eqc.iloc[-1] / start - 1) * 100, 2), trades=len(df),
                win_rate=round(len(wins) / len(df) * 100, 1), avg_R_net=round((df['pnl'] / df['risk_usd']).mean(), 3),
                pf=round(wins['pnl'].sum() / -loss['pnl'].sum(), 2) if len(loss) else None,
                max_dd_pct=round(dd, 2), fees_usd=round(df['fees_usd'].sum(), 2))

if __name__ == '__main__':
    cands = []
    for s in ('BTCUSDT', 'ETHUSDT'):
        D5 = prep(s, '5m'); D15 = prep(s, '15m')
        a = setup_A(D5); cc = setup_C(D5); b = setup_B(D15)
        print(s, 'A', len(a), 'B', len(b), 'C', len(cc), flush=True)
        cands += a + b + cc
    pickle.dump(cands, open(OUT + 'candidates.pkl', 'wb'))
    res = {}
    for f in (0.0005, 0.0002, 0.0):
        eq, taken = portfolio(cands, fee=f)
        res[str(f)] = stats(taken)
        if f == FEE: pickle.dump(taken, open(OUT + 'portfolio_trades.pkl', 'wb'))
    print(json.dumps(res, indent=1))
    json.dump(res, open(OUT + 'summary.json', 'w'), indent=1)
