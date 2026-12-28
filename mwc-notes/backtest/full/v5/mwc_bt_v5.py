# MWC playbook backtest v5 = v3 + top-down map: setup level = 15m swing inside a 4h/1h zone (zones.py), entry 5m; wedges 15m with their extreme inside a zone. every rule tied to the playbook (see PLAYBOOK_RULES.md for the rule IDs).
# $100,000, BTC + ETH USDT perps, 23 Dec 2025 - 22 Dec 2026.
import sys, json, pickle, numpy as np, pandas as pd
sys.path.insert(0, '/home/user/mwc-notes/backtest'); sys.path.insert(0, '/home/user/mwc-notes/backtest/full')
import w6, load, mwc_full_bt as V1
sys.path.insert(0, '/home/user/mwc-notes/backtest/full/v5'); import zones as Zm

OUT = '/home/user/mwc-notes/backtest/full/v5/'
START = V1.START
TAKER, MAKER = 0.0005, 0.0002          # R-P10.2: limit orders (maker) for targets, market (taker) for entry/stop/exits
BE_PCT = 0.003                          # R-M3
VIOLENT_ATR = 6.0                       # R-T3 (my encoding of "violent move")
M5, M15, H1, DAY = 300_000, 900_000, 3_600_000, 86_400_000
LEVEL_AGE = {'A': 3 * DAY, 'C': 7 * DAY}

# ---------------- data / context ----------------
def resample_1h(D15):
    t = D15['t']; g = (t // H1).astype(np.int64)
    df = pd.DataFrame(dict(g=g, o=D15['o'], h=D15['h'], l=D15['l'], c=D15['c'], v=D15['v']))
    a = df.groupby('g').agg(o=('o', 'first'), h=('h', 'max'), l=('l', 'min'), c=('c', 'last'), v=('v', 'sum'), n=('o', 'size'))
    a = a[a.n == 4]
    return dict(t=(a.index.values * H1).astype(float), o=a.o.values, h=a.h.values, l=a.l.values, c=a.c.values, v=a.v.values)

def htf_levels(D15, D1):
    """R-L1: swing highs/lows on 15m (k=4) and 1h (k=3). (avail_ms, price, side, pivot_open_ms, pivot_close_ms, tf)"""
    out = []
    for X, k, bar, tf in ((D15, 4, M15, '15m'), (D1, 3, H1, '1h')):
        ph, pl = V1.pivots(X['h'], X['l'], k)
        for idx, arr, side in ((ph, X['h'], 'H'), (pl, X['l'], 'L')):
            for p in idx:
                if p + k >= len(X['t']): continue
                out.append((X['t'][p + k] + bar, float(arr[p]), side, X['t'][p], X['t'][p] + bar, tf))
    out.sort(key=lambda x: x[0])
    return out

def poc_series(D15, n=192, bins=60):
    """R-L4: VRVP point of control over the last 2 days of 15m candles."""
    h, l, c, v = D15['h'], D15['l'], D15['c'], D15['v']; tp = (h + l + c) / 3; N = len(c); poc = np.full(N, np.nan)
    for q in range(n - 1, N):
        lo = l[q-n+1:q+1].min(); hi = h[q-n+1:q+1].max()
        if hi <= lo: continue
        idx = np.minimum(((tp[q-n+1:q+1] - lo) / (hi - lo) * bins).astype(int), bins - 1)
        vol = np.bincount(idx, weights=v[q-n+1:q+1], minlength=bins)
        poc[q] = lo + (vol.argmax() + 0.5) * (hi - lo) / bins
    return poc

def context(sym):
    D5 = V1.prep(sym, '5m'); D15 = V1.prep(sym, '15m'); D1 = resample_1h(D15)
    for D in (D5, D15):
        D['pl2i'] = np.where(D['pl2'])[0]; D['ph2i'] = np.where(D['ph2'])[0]
    C = dict(sym=sym, D5=D5, D15=D15, D1=D1, levels=htf_levels(D15, D1), poc15=poc_series(D15))
    C['t15c'] = D15['t'] + M15; C['t1c'] = D1['t'] + H1
    C['rhi'] = pd.Series(D1['h']).rolling(120, min_periods=120).max().values   # R-L3: 1h range, last 5 days
    C['rlo'] = pd.Series(D1['l']).rolling(120, min_periods=120).min().values
    D1z, C['zones'] = Zm.build(D15, START); C['zt1c'] = D1z['t'] + H1                        # R-Z 4h/1h zones
    return C

def at_time(C, dt):
    """Values known at decision time dt (only closed candles)."""
    q = np.searchsorted(C['t15c'], dt, 'right') - 1; g = np.searchsorted(C['t1c'], dt, 'right') - 1
    return C['poc15'][q], C['rlo'][g], C['rhi'][g]

def level_prices(C, dt, age):
    return [lv[1] for lv in C['levels'] if lv[0] <= dt and lv[3] >= dt - age]

# ---------------- Part 5 signals ----------------
def struct_shift(D, j, d):
    """R-S4: negative shift = close breaks the last higher low (short); positive shift = close breaks the last lower high (long)."""
    idx = D['pl2i'] if d == -1 else D['ph2i']; arr = D['l'] if d == -1 else D['h']; c = D['c']
    b = np.searchsorted(idx, j - 2)            # pivots confirmed before bar j (p + 2 <= j - 1)
    if b < 2: return False
    pa, pb = idx[b - 2], idx[b - 1]
    if d == -1:
        return arr[pb] > arr[pa] and c[j] < arr[pb] and c[j-1] >= arr[pb]
    return arr[pb] < arr[pa] and c[j] > arr[pb] and c[j-1] <= arr[pb]

def signals(D, w0, s0, j, d, piv5):
    """Part 5 signals in the window w0..j. Returns dict + the RSI line still broken at j (for R-M2c)."""
    r = D['r']
    div = (r[s0:j+1].max() < r[piv5-1:piv5+2].max()) if d == -1 else (r[s0:j+1].min() > r[piv5-1:piv5+2].min())
    dot = bool((D['red'] if d == -1 else D['green'])[w0:j+1].any())
    opp = bool((D['green'] if d == -1 else D['red'])[w0:j+1].any())
    line = None
    for k in range(j, w0 - 1, -1):
        if V1.rsi_break(D, k, d):
            ln = V1.rsi_line(D, k, d); p2, r2, m = ln
            still = (r[j] < r2 + m * (j - p2)) if d == -1 else (r[j] > r2 + m * (j - p2))
            if still: line = ln
            break
    shift = any(struct_shift(D, k, d) for k in range(w0, j + 1))
    return dict(div=bool(div), dot=dot, rsibrk=line is not None, shift=bool(shift), opp=opp), line

def nsig(s): return int(s['div']) + int(s['dot']) + int(s['rsibrk']) + int(s['shift'])

def range_ok(price, d, rlo, rhi):
    """R-L3: never the middle third of the 1h range; shorts at the top third or the midline, longs at the bottom third or the midline."""
    if not np.isfinite(rlo) or rhi <= rlo: return False
    R = rhi - rlo; mid = (rhi + rlo) / 2
    if abs(price - mid) <= R / 12: return True
    return price >= rlo + 2 * R / 3 if d == -1 else price <= rlo + R / 3

def weekday_ok(dt): return pd.to_datetime(dt, unit='ms').weekday() < 5          # R-P9.1

# ---------------- targets (Part 7) ----------------
def tprice(D, tg, j): return tg[1] if tg[0] == 'p' else D[tg[0]][j]

def targets_mr(D, j, d, en, risk, ext, lv, poc):
    """R-T1..T4: level in the way first, then the 50 EMA; 200 EMA after a violent run (50 EMA = derisk), else the next level."""
    e50, e200, atr, l, h = D['e50'][j], D['e200'][j], D['atr'][j], D['l'], D['h']
    if d * (e50 - en) <= 0: return None
    allv = list(lv) + ([poc] if np.isfinite(poc) else [])
    near, far = en + d * 0.5 * risk, e50 * (1 - d * 0.0005)
    inway = sorted([x for x in allv if ((far < x < near) if d == -1 else (near < x < far))], key=lambda x: abs(x - en))
    run = (ext - l[max(0, j-12):j+1].min()) if d == -1 else (h[max(0, j-12):j+1].max() - ext)
    violent = run >= VIOLENT_ATR * atr
    t = ([('p', inway[0])] if inway else []) + [('e50',)]
    if violent and d * (e200 - e50) > 0: t.append(('e200',))
    else:
        a, b = e50 * (1 + d * 0.001), e50 * (1 + d * 0.05)
        beyond = sorted([x for x in allv if ((b < x < a) if d == -1 else (a < x < b))], key=lambda x: abs(x - e50))
        if beyond: t.append(('p', beyond[0]))
    return t

def checklist_ok(D, j, d, en, sl, tg):
    """R-K: final target >= 0.5% and >= 1.5x stop; stop >= 0.4%."""
    risk = abs(en - sl); fin = tprice(D, tg[-1], j); dist = d * (fin - en)
    return dist >= 0.005 * en and dist >= 1.5 * risk and risk / en >= 0.004

def chase_ok(D, j, ref, en, tg):
    """R-P9.4: don't chase - entry no more than halfway from the level to the first target."""
    return abs(en - ref) <= 0.5 * abs(tprice(D, tg[0], j) - ref)

# ---------------- management (Part 8) ----------------
def manage(D, d, j0, en, sl, tgts, level=None, maxhold=288, wedge_fail_bar=None, opline=None, rline=None):
    o, h, l, c, atr, r = D['o'], D['h'], D['l'], D['c'], D['atr'], D['r']
    N = len(c); risk = abs(en - sl); left = 1.0; R = 0.0; st = sl; hit = 0; n = len(tgts)
    fills = [(j0, en, 1.0, 'entry')]
    def out(j, px, why):
        nonlocal R
        R += left * d * (px - en) / risk; fills.append((j, px, left, why))
        return dict(R=R, jx=j, exit=why, fills=fills)
    for j in range(j0 + 1, min(N, j0 + 1 + maxhold)):
        if (h[j] >= st) if d == -1 else (l[j] <= st):                                   # R-M1 stop first
            px = st if not ((o[j] > st) if d == -1 else (o[j] < st)) else o[j]
            return out(j, px, 'stop' if hit == 0 else f'stop after TP{hit}')
        for q in range(hit, n):                                                          # R-M4 scale out at the targets
            tp = tprice(D, tgts[q], j)
            if d * (tp - en) <= 0: break                                                 # moving EMA now behind entry: no fill
            if not ((l[j] <= tp) if d == -1 else (h[j] >= tp)): break
            px = tp if not ((o[j] < tp) if d == -1 else (o[j] > tp)) else o[j]
            part = left if q == n - 1 else 1.0 / n
            R += part * d * (px - en) / risk; left -= part; hit = q + 1
            fills.append((j, px, part, f'TP{hit}'))
        if left <= 1e-9:
            return dict(R=R, jx=j, exit=f'TP{hit} (all)', fills=fills)
        # R-M2 invalidation: close the trade the moment the reason is gone
        if hit == 0 and level is not None and ((c[j] > level and c[j-1] > level) if d == -1 else (c[j] < level and c[j-1] < level)):
            return out(j, c[j], 'invalidated: level reclaimed')
        if hit == 0 and opline is not None and ((c[j] > opline(j)) if d == -1 else (c[j] < opline(j))):
            return out(j, c[j], 'invalidated: wedge line')
        if hit == 0 and wedge_fail_bar is not None and j == wedge_fail_bar:
            return out(j, c[j], 'invalidated: wedge failed')
        if rline is not None:
            p2, r2, m = rline; v = r2 + m * (j - p2)
            if (r[j] > v) if d == -1 else (r[j] < v):
                return out(j, c[j], 'invalidated: RSI back through its line')
        fav = (en - l[j]) / en if d == -1 else (h[j] - en) / en                          # R-M3 stop to entry
        if hit >= 1 or fav >= BE_PCT: st = min(st, en) if d == -1 else max(st, en)
        if hit >= 1:                                                                     # R-M5 trail behind structure
            p = j - 2
            if p > j0:
                if d == -1 and D['ph2'][p]: st = min(st, h[p] + 0.1 * atr[j])
                if d == 1 and D['pl2'][p]: st = max(st, l[p] - 0.1 * atr[j])
    j = min(N - 1, j0 + maxhold)
    return out(j, c[j], 'time')

def record(C, D, setup, d, j, en, sl, tg, res, bar, extra):
    t = D['t']
    return dict(sym=C['sym'], tf='15m' if bar == M15 else '5m', setup=setup, side='short' if d == -1 else 'long',
                t_dec=int(t[j] + bar), t_exit=int(t[res['jx']] + bar), j=int(j), jx=int(res['jx']), en=float(en), sl=float(sl),
                stop_pct=abs(en - sl) / en * 100, targets=[float(tprice(D, g, j)) for g in tg], tg_kind=[g[0] for g in tg],
                R=res['R'], exit=res['exit'], fills=[(int(a), float(b), float(cc), s) for a, b, cc, s in res['fills']], **extra)

# ---------------- Setup A: deviation -> 50 EMA (levels 15m/1h, entry 5m) ----------------
def setup_A(C):
    D = C['D5']; o, h, l, c, t, atr = D['o'], D['h'], D['l'], D['c'], D['t'], D['atr']
    N = len(c); act = {-1: [], 1: []}; rows = []; ptr = 0; LV = C['levels']; reject = {}
    def rej(k): reject[k] = reject.get(k, 0) + 1
    for tt in range(60, N - 1):
        dt = t[tt] + M5
        while ptr < len(LV) and LV[ptr][0] <= dt:
            av, price, side, pt, pend, tf = LV[ptr]; ptr += 1; d = -1 if side == 'H' else 1
            if tf != '15m': continue                                                # R-L1b setup level from the 15m
            if any(abs(x['L'] - price) < 1e-9 for x in act[d]): continue
            a5, b5 = np.searchsorted(t, pt), np.searchsorted(t, pend)
            if b5 <= a5: continue
            seg = np.arange(a5, b5); p5 = int(seg[np.argmax(h[seg])] if d == -1 else seg[np.argmin(l[seg])])
            act[d].append(dict(L=price, p=p5, pt=pt, tf=tf, st=0, s0=None, sh=None, ca=0))
        for d in (-1, 1):
            trig = []; keep = []
            for lv in act[d]:
                if t[tt] - lv['pt'] > LEVEL_AGE['A']: continue
                L = lv['L']; beyond = (h[tt] > L) if d == -1 else (l[tt] < L); back = (c[tt] < L) if d == -1 else (c[tt] > L)
                if lv['st'] == 0:
                    if beyond:                                                  # R-A2 sweep
                        lv['s0'] = tt; lv['sh'] = h[tt] if d == -1 else l[tt]
                        if back: trig.append(lv.copy())                         # R-A3 close back inside
                        else: lv['st'] = 1; lv['ca'] = 1
                else:
                    lv['sh'] = max(lv['sh'], h[tt]) if d == -1 else min(lv['sh'], l[tt])
                    if back: trig.append(lv.copy()); lv['st'] = 0
                    else:
                        lv['ca'] += 1
                        if lv['ca'] >= 2: continue                              # two closes beyond = real breakout
                keep.append(lv)
            act[d] = keep
            if not trig or t[tt] < START: continue
            lv = max(trig, key=lambda x: x['L']) if d == -1 else min(trig, key=lambda x: x['L'])
            L, p, s0, sh, j = lv['L'], lv['p'], lv['s0'], lv['sh'], tt
            rej('candidates')
            if not weekday_ok(dt): rej('R-P9.1 weekend'); continue
            pull = l[p+1:s0].min() if d == -1 else h[p+1:s0].max()
            if s0 - p < 3 or (L - pull if d == -1 else pull - L) < 1.5 * atr[j]: rej('R-A1 price never left the level'); continue
            poc, rlo, rhi = at_time(C, dt)
            if not range_ok(L, d, rlo, rhi): rej('R-L3 middle of the range'); continue
            z = Zm.zone_at(C, dt, L)
            if z is None: rej('R-Z level not inside a 4h/1h zone'); continue
            sg, line = signals(D, max(0, s0 - 3), s0, j, d, p)
            if sg['opp']: rej('R-P9.3 signals disagree'); continue
            if not (sg['rsibrk'] and sg['dot']): rej('R-S RSI line break + Cipher B dot'); continue          # R-S1 + R-S2 (his screenshots)
            en = c[j]; sl = sh - d * 0.1 * atr[j]; risk = abs(en - sl)                 # R-A6 stop beyond the sweep
            tg = targets_mr(D, j, d, en, risk, sh, level_prices(C, dt, LEVEL_AGE['A']), poc)
            if tg is None: rej('R-T 50 EMA not on target side'); continue
            if not checklist_ok(D, j, d, en, sl, tg): rej('R-K checklist (0.5% / 1.5x / 0.4%)'); continue
            if not chase_ok(D, j, L, en, tg): rej('R-P9.4 chasing'); continue
            res = manage(D, d, j, en, sl, tg, level=L, rline=line)
            rows.append(record(C, D, 'A deviation', d, j, en, sl, tg, res, M5,
                               dict(level=float(L), level_tf=lv['tf'], level_t=int(lv['pt']), piv5=int(p), s0=int(s0), sweep=float(sh), zone=z, **sg)))
    return rows, reject

# ---------------- Setup C: mean reversion after a fast run (levels 15m/1h, entry 5m) ----------------
def setup_C(C):
    D = C['D5']; o, h, l, c, t, atr, r, e50 = D['o'], D['h'], D['l'], D['c'], D['t'], D['atr'], D['r'], D['e50']
    N = len(c); act = {-1: [], 1: []}; rows = []; ptr = 0; LV = C['levels']; last_s = {-1: -99, 1: -99}; reject = {}
    def rej(k): reject[k] = reject.get(k, 0) + 1
    for tt in range(60, N - 4):
        dt = t[tt] + M5
        while ptr < len(LV) and LV[ptr][0] <= dt:
            av, price, side, pt, pend, tf = LV[ptr]; ptr += 1; d = -1 if side == 'H' else 1
            if tf != '15m': continue                                                # R-L1b setup level from the 15m
            if any(abs(x[0] - price) < 1e-9 for x in act[d]): continue
            a5, b5 = np.searchsorted(t, pt), np.searchsorted(t, pend)
            if b5 <= a5: continue
            seg = np.arange(a5, b5); p5 = int(seg[np.argmax(h[seg])] if d == -1 else seg[np.argmin(l[seg])])
            act[d].append([price, p5, 0, pt, tf])
        for d in (-1, 1):
            keep = []
            for lv in act[d]:
                if t[tt] - lv[3] > LEVEL_AGE['C']: continue
                lv[2] = lv[2] + 1 if ((c[tt] > lv[0]) if d == -1 else (c[tt] < lv[0])) else 0
                if lv[2] >= 2: continue
                keep.append(lv)
            act[d] = keep
            if t[tt] < START or tt - last_s[d] < 6: continue
            s = tt; a = atr[s]; ext = h[s] if d == -1 else l[s]
            if not ((r[s] >= 75) if d == -1 else (r[s] <= 25)): continue                 # R-C2 RSI ~80 (>=75)
            stretch = (ext - e50[s]) * -d
            fast = (h[s] - l[s-12:s+1].min()) if d == -1 else (h[s-12:s+1].max() - l[s])
            if stretch < 4 * a or fast < 4 * a: continue                                 # R-C1 too far, too fast
            lvls = [lv for lv in act[d] if ((lv[0] - 0.3*a <= h[s] <= lv[0] + 1.0*a) if d == -1 else (lv[0] - 1.0*a <= l[s] <= lv[0] + 0.3*a))]
            if not lvls: continue                                                        # R-C1 into a level
            lv = min(lvls, key=lambda x: abs(x[0] - ext)); L, p = lv[0], lv[1]
            last_s[d] = s; rej('candidates')
            if not weekday_ok(dt): rej('R-P9.1 weekend'); continue
            poc, rlo, rhi = at_time(C, dt)
            if not range_ok(L, d, rlo, rhi): rej('R-L3 middle of the range'); continue
            z = Zm.zone_at(C, dt, L)
            if z is None: rej('R-Z level not inside a 4h/1h zone'); continue
            why = 'R-S RSI line break + Cipher B dot'
            for j in range(s, s + 4):
                if abs(c[j] - L) > 0.5 * atr[j]: why = 'R-C3 not at the level'; break      # R-C3 entry at the level
                sg, line = signals(D, max(0, s - 3), s, j, d, p)
                if sg['opp']: why = 'R-P9.3 signals disagree'; break
                if not (sg['rsibrk'] and sg['dot']): continue
                djt = t[j] + M5
                sw = h[s:j+1].max() if d == -1 else l[s:j+1].min()
                en = c[j]; sl = sw - d * 0.1 * atr[j]
                tg = targets_mr(D, j, d, en, abs(en - sl), sw, level_prices(C, djt, LEVEL_AGE['C']), at_time(C, djt)[0])
                if tg is None: why = 'R-T 50 EMA not on target side'; break
                if not checklist_ok(D, j, d, en, sl, tg): why = 'R-K checklist (0.5% / 1.5x / 0.4%)'; break
                if not chase_ok(D, j, L, en, tg): why = 'R-P9.4 chasing'; break
                res = manage(D, d, j, en, sl, tg, level=L, rline=line)
                rows.append(record(C, D, 'C mean reversion', d, j, en, sl, tg, res, M5,
                                   dict(level=float(L), level_tf=lv[4], level_t=int(lv[3]), piv5=int(p), s0=int(s), sweep=float(sw), zone=z, **sg)))
                why = None; break
            if why: rej(why)
    return rows, reject

# ---------------- Setup B: wedge, RSI-break entry (15m) ----------------
def setup_B(C):
    D = C['D15']; o, h, l, c, t, atr, r = D['o'], D['h'], D['l'], D['c'], D['t'], D['atr'], D['r']
    _, found = w6.run(o, h, l, c); rows = []; reject = {}
    def rej(k): reject[k] = reject.get(k, 0) + 1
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
        for k in range(tdet, min(len(c) - 1, lim) + 1):                                 # R-B2 RSI-break entry
            if (r[k] < r0 + m * (k - x0)) if d == -1 else (r[k] > r0 + m * (k - x0)):
                if k > end and sig is None: break
                j = k; break
        if j is None: continue
        dt = t[j] + M15; rej('candidates')
        if not weekday_ok(dt): rej('R-P9.1 weekend'); continue
        poc, rlo, rhi = at_time(C, dt)
        top = h[w['x1']:j+1].max() if d == -1 else l[w['x1']:j+1].min()
        if not range_ok(top, d, rlo, rhi): rej('R-L3 middle of the range'); continue
        z = Zm.zone_at(C, dt, top)
        if z is None: rej('R-Z wedge extreme not inside a 4h/1h zone'); continue
        w0 = max(0, x5 - 3)
        dot = bool((D['red'] if d == -1 else D['green'])[w0:j+1].any())
        opp = bool((D['green'] if d == -1 else D['red'])[w0:j+1].any())
        div = len(os_) >= 2 and bool((r[os_[-1][0]] < r[os_[-2][0]]) if d == -1 else (r[os_[-1][0]] > r[os_[-2][0]]))
        shift = any(struct_shift(D, k, d) for k in range(w0, j + 1))
        sg = dict(div=div, dot=dot, rsibrk=True, shift=bool(shift), opp=opp)
        if opp: rej('R-P9.3 signals disagree'); continue
        if not sg['dot']: rej('R-S RSI line break + Cipher B dot'); continue                  # entry is already the RSI break
        if abs(A(j) - B(j)) < 0.2 * w['w1']: rej('R-B4 at the tip'); continue
        en = c[j]; tol = w6.P0['tol']
        sl = (max(Op(j), h[x5:j+1].max()) + tol * atr[j]) if d == -1 else (min(Op(j), l[x5:j+1].min()) - tol * atr[j])
        risk = abs(en - sl)
        if risk <= 0 or d * (sl - en) > 0: continue
        base = Bk(sig) if (sig is not None and j >= sig) else Bk(j)
        tp3 = base + d * w['w1']                                                         # R-B6 measured move from the break
        if d * (tp3 - en) <= 0: rej('R-K checklist (0.5% / 1.5x / 0.4%)'); continue
        cand = [q[1] for q in bs] + [D['e200'][j]] + ([poc] if np.isfinite(poc) else [])  # higher lows, 200 EMA, VRVP
        lv = sorted(set(x for x in cand if d * (x - en) >= 0.5 * risk and d * (tp3 - x) > 0), key=lambda x: abs(x - en))[:2]
        tg = [('p', x) for x in lv] + [('p', tp3)]
        if not checklist_ok(D, j, d, en, sl, tg): rej('R-K checklist (0.5% / 1.5x / 0.4%)'); continue
        if not chase_ok(D, j, Op(j), en, tg): rej('R-P9.4 chasing'); continue
        res = manage(D, d, j, en, sl, tg, maxhold=200, wedge_fail_bar=end if fail else None,
                     opline=lambda x, Op=Op: Op(x), rline=(x0, r0, m))
        rows.append(record(C, D, 'B wedge', d, j, en, sl, tg, res, M15,
                           dict(level=None, level_tf=None, level_t=None, piv5=None, s0=int(x5), sweep=None, zone=z, **sg,
                                wedge=dict(x1=int(w['x1']), y1=float(w['y1']), sA=float(w['sA']), x2=int(w['x2']), y2=float(w['y2']),
                                           sB=float(w['sB']), brk=int(w['brk']), tests=[[int(q[0]), float(q[1]), int(q[2]), int(q[3])] for q in tests],
                                           sig=(int(sig) if sig is not None else None), w1=float(w['w1']), rline=[int(x0), float(r0), float(m)]))))
    return rows, reject

# ---------------- portfolio (Part 2) ----------------
def fee_R(tr, taker=TAKER, maker=MAKER):
    risk = abs(tr['en'] - tr['sl']); f = 0.0
    for j, px, part, why in tr['fills']:
        f += part * px * (maker if why.startswith('TP') else taker)
    return f / risk

def portfolio(trades, start=100_000.0, risk_pct=0.01, max_trades=3, max_losses=2, lev_cap=10.0, taker=TAKER, maker=MAKER):
    pr = {'A deviation': 0, 'B wedge': 1, 'C mean reversion': 2}
    trades = sorted(trades, key=lambda x: (x['t_dec'], pr[x['setup']]))
    eq = start; open_ = []; taken = []; day_n = {}; closed = []
    for tr in trades:
        ti = tr['t_dec']; still = []
        for p in open_:
            if p['t_exit'] <= ti: eq += p['pnl']; closed.append(p)
            else: still.append(p)
        open_ = still
        if any(p['sym'] == tr['sym'] for p in open_): continue                           # one position per coin
        day = ti // DAY
        if day_n.get(day, 0) >= max_trades: continue                                       # R-P2.1
        if sum(1 for p in closed if p['t_exit'] // DAY == day and p['R'] < -0.05) >= max_losses: continue   # R-P2.2
        risk_usd = eq * risk_pct; notional = risk_usd / (tr['stop_pct'] / 100)
        scale = min(1.0, lev_cap * eq / notional); fr = fee_R(tr, taker, maker)
        p = dict(tr, risk_usd=risk_usd * scale, notional=notional * scale, fee_R=fr, Rnet=tr['R'] - fr,
                 pnl=risk_usd * scale * (tr['R'] - fr), fees_usd=risk_usd * scale * fr, eq_before=eq)
        open_.append(p); taken.append(p); day_n[day] = day_n.get(day, 0) + 1
    return taken

def stats(taken, start=100_000.0):
    df = pd.DataFrame(taken).sort_values('t_exit')
    eqc = start + df['pnl'].cumsum(); peak = np.maximum.accumulate(np.r_[start, eqc.values])[1:]
    wins = df[df.pnl > 0]; loss = df[df.pnl <= 0]
    return dict(final=round(float(eqc.iloc[-1]), 2), ret_pct=round(float(eqc.iloc[-1] / start - 1) * 100, 2), trades=len(df),
                win_rate=round(len(wins) / len(df) * 100, 1), avg_R_net=round(float((df.pnl / df.risk_usd).mean()), 3),
                pf=round(float(wins.pnl.sum() / -loss.pnl.sum()), 2) if len(loss) else None,
                max_dd_pct=round(float(((eqc.values - peak) / peak).min() * 100), 2), fees_usd=round(float(df.fees_usd.sum()), 2))

if __name__ == '__main__':
    cands = []; rejects = {}
    for s in ('BTCUSDT', 'ETHUSDT'):
        C = context(s)
        for name, fn in (('A', setup_A), ('B', setup_B), ('C', setup_C)):
            rows, rj = fn(C); cands += rows
            for k, v in rj.items(): rejects.setdefault(name, {}); rejects[name][k] = rejects[name].get(k, 0) + v
            print(s, name, len(rows), flush=True)
    pickle.dump(cands, open(OUT + 'candidates.pkl', 'wb'))
    taken = portfolio(cands); pickle.dump(taken, open(OUT + 'portfolio.pkl', 'wb'))
    res = {'playbook fees (0.05% market, 0.02% limit)': stats(taken),
           'all market orders (0.05%)': stats(portfolio(cands, maker=TAKER)),
           'no fees': stats(portfolio(cands, taker=0, maker=0))}
    print(json.dumps(res, indent=1)); print(json.dumps(rejects, indent=1))
    json.dump(dict(results=res, rejects=rejects), open(OUT + 'summary.json', 'w'), indent=1)
