# Independent audit of every v2 portfolio trade against PLAYBOOK_RULES.md.
# Recomputes every indicator from raw candles with its own loop code; uses the backtest only for
# entry bar, side, level, stop, targets and fills. Any failed check is printed with the trade.
import sys, pickle, math, numpy as np, pandas as pd
sys.path.insert(0, '/home/user/mwc-notes/backtest'); import load
OUT = '/home/user/mwc-notes/backtest/full/v5/'
M5, M15, H1, DAY = 300_000, 900_000, 3_600_000, 86_400_000

def ema_loop(x, n):
    a = 2 / (n + 1); y = np.empty(len(x)); y[0] = x[0]
    for i in range(1, len(x)): y[i] = a * x[i] + (1 - a) * y[i-1]
    return y
def wilder(x, n):
    a = 1 / n; y = np.empty(len(x)); y[0] = x[0]
    for i in range(1, len(x)): y[i] = a * x[i] + (1 - a) * y[i-1]
    return y
def rsi_loop(c, n=14):
    up = np.zeros(len(c)); dn = np.zeros(len(c))
    for i in range(1, len(c)):
        ch = c[i] - c[i-1]; up[i] = max(ch, 0); dn[i] = max(-ch, 0)
    U, Dn = wilder(up, n), wilder(dn, n)
    return np.array([100 - 100 / (1 + U[i] / (Dn[i] if Dn[i] != 0 else 1e-12)) for i in range(len(c))])
def atr_loop(h, l, c):
    tr = np.empty(len(c))
    for i in range(len(c)):
        pc = c[i-1] if i else c[0]; tr[i] = max(h[i], pc) - min(l[i], pc)
    return wilder(tr, 14)
def cipher_loop(h, l, c):
    ap = (h + l + c) / 3; esa = ema_loop(ap, 9); de = ema_loop(np.abs(ap - esa), 9)
    ci = (ap - esa) / (0.015 * np.where(de == 0, 1e-12, de)); wt1 = ema_loop(ci, 12)
    wt2 = np.full(len(c), np.nan)
    for i in range(3, len(c)): wt2[i] = wt1[i-3:i+1].mean()
    red = np.zeros(len(c), bool); green = np.zeros(len(c), bool)
    for i in range(4, len(c)):
        if wt1[i-1] > wt2[i-1] and wt1[i] < wt2[i] and wt2[i] >= 53: red[i] = True
        if wt1[i-1] < wt2[i-1] and wt1[i] > wt2[i] and wt2[i] <= -53: green[i] = True
    return red, green
def piv_loop(x, k, hi):
    out = []
    for p in range(k, len(x) - k):
        w = x[p-k:p+k+1]
        if (x[p] == w.max()) if hi else (x[p] == w.min()): out.append(p)
    return np.array(out, int)

class Coin:
    def __init__(s, sym):
        s.sym = sym
        s.d5 = load.load(sym, '5m'); s.d15 = load.load(sym, '15m')
        t = s.d15['t']; g = t // H1; rows = {}
        for i in range(len(t)):
            rows.setdefault(g[i], []).append(i)
        keys = sorted(k for k, v in rows.items() if len(v) == 4)
        s.d1 = {'t': np.array([k * H1 for k in keys], float),
                'h': np.array([s.d15['h'][rows[k]].max() for k in keys]), 'l': np.array([s.d15['l'][rows[k]].min() for k in keys])}
        for D in (s.d5, s.d15):
            D['r'] = rsi_loop(D['c']); D['atr'] = atr_loop(D['h'], D['l'], D['c'])
            D['e50'] = ema_loop(D['c'], 50); D['e200'] = ema_loop(D['c'], 200)
            D['red'], D['green'] = cipher_loop(D['h'], D['l'], D['c'])
            D['pl2'] = piv_loop(D['l'], 2, False); D['ph2'] = piv_loop(D['h'], 2, True)
            D['rpl'] = piv_loop(D['r'], 2, False); D['rph'] = piv_loop(D['r'], 2, True)
        s.lv = []   # (avail, price, side, pivot_open)
        for X, k, bar in ((s.d15, 4, M15), (s.d1, 3, H1)):
            for p in piv_loop(X['h'], k, True): s.lv.append((X['t'][p+k] + bar, X['h'][p], 'H', X['t'][p]))
            for p in piv_loop(X['l'], k, False): s.lv.append((X['t'][p+k] + bar, X['l'][p], 'L', X['t'][p]))

def rsi_line_at(D, j, d):
    r = D['r']; P = D['rpl'] if d == -1 else D['rph']
    cand = [p for p in P if j - 40 <= p <= j - 2]
    if len(cand) < 2: return None
    p2 = cand[-1]
    for p1 in reversed(cand[:-1]):
        if (r[p1] < r[p2]) if d == -1 else (r[p1] > r[p2]): return p2, r[p2], (r[p2] - r[p1]) / (p2 - p1)
    return None
def line_broken_at(D, k, d):
    ln = rsi_line_at(D, k, d)
    if ln is None: return None
    r = D['r']; p2, r2, m = ln; v = lambda x: r2 + m * (x - p2)
    below = (r[k] < v(k)) if d == -1 else (r[k] > v(k))
    was = any(((r[x] >= v(x)) if d == -1 else (r[x] <= v(x))) for x in range(p2 + 1, k))
    return ln if (below and was) else None
def shift_at(D, j, d):
    P = D['pl2'] if d == -1 else D['ph2']; x = D['l'] if d == -1 else D['h']; c = D['c']
    cand = [p for p in P if p + 2 <= j - 1]
    if len(cand) < 2: return False
    pa, pb = cand[-2], cand[-1]
    return (x[pb] > x[pa] and c[j] < x[pb] <= c[j-1]) if d == -1 else (x[pb] < x[pa] and c[j] > x[pb] >= c[j-1])


# ---- independent 4h/1h zone rebuild (loops; same rule as PLAYBOOK_RULES R-Z) ----
ZK = dict(k=3, sw=120, rng=120, vp_s=480, vp_l=1920, bins=80, mtn=0.5, cliff_hi=0.4, cliff_lo=0.15, eq_n=120, eq_tol=0.001, tol=0.2, maxw=0.6, pad=0.1)
def bars(d15, ms, n):
    rows = {}
    for i in range(len(d15['t'])): rows.setdefault(int(d15['t'][i] // ms), []).append(i)
    ks = sorted(k for k, v in rows.items() if len(v) == n); I = [rows[k] for k in ks]
    return dict(t=np.array([k * ms for k in ks], float), h=np.array([d15['h'][r].max() for r in I]), l=np.array([d15['l'][r].min() for r in I]),
                c=np.array([d15['c'][r[-1]] for r in I]))
def profile(h, l, c, v, tag):
    n = ZK['bins']; lo = min(l); hi = max(h); w = (hi - lo) / n; vol = [0.0] * n
    for i in range(len(h)):
        b = int((((h[i] + l[i] + c[i]) / 3) - lo) / w); vol[min(b, n - 1)] += v[i]
    sm = [((vol[i-1] if i > 0 else 0) + vol[i] + (vol[i+1] if i < n - 1 else 0)) / 3 for i in range(n)]
    ctr = lambda i: lo + (i + 0.5) * w; out = [(ctr(max(range(n), key=lambda i: vol[i])), 'vrvp', tag)]
    for i in range(1, n - 1):
        if sm[i] >= sm[i-1] and sm[i] > sm[i+1] and sm[i] >= ZK['mtn'] * max(sm): out.append((ctr(i), 'vrvp', tag))
    mx = max(vol)
    for i in range(n - 2):
        if vol[i] >= ZK['cliff_hi'] * mx and max(vol[i+1], vol[i+2]) <= ZK['cliff_lo'] * mx: out.append((lo + (i + 1) * w, 'vrvp', tag))
        if vol[i+2] >= ZK['cliff_hi'] * mx and max(vol[i], vol[i+1]) <= ZK['cliff_lo'] * mx: out.append((lo + (i + 2) * w, 'vrvp', tag))
    return out
def zones_at(X, dt):
    if not hasattr(X, 'z1'):
        X.z1 = bars(X.d15, H1, 4); X.z4 = bars(X.d15, 4 * H1, 16)
        X.z1['atr'] = atr_loop(X.z1['h'], X.z1['l'], X.z1['c'])
        for B in (X.z1, X.z4):
            B['ph'] = piv_loop(B['h'], ZK['k'], True); B['pl'] = piv_loop(B['l'], ZK['k'], False)
    A1, A4, k = X.z1, X.z4, ZK['k']
    g = max(i for i in range(len(A1['t'])) if A1['t'][i] + H1 <= dt); T = A1['t'][g] + H1
    q = max(i for i in range(len(A4['t'])) if A4['t'][i] + 4 * H1 <= T)
    e = max(i for i in range(len(X.d15['t'])) if X.d15['t'][i] + M15 <= T)
    f = []
    for B, last in ((A1, g), (A4, q)):
        f += [(B['h'][p], 'swing', '') for p in B['ph'] if p + k <= last and p >= last - ZK['sw']]
        f += [(B['l'][p], 'swing', '') for p in B['pl'] if p + k <= last and p >= last - ZK['sw']]
        hi = max(B['h'][last - ZK['rng'] + 1:last + 1]); lo = min(B['l'][last - ZK['rng'] + 1:last + 1])
        f += [(hi, 'range', ''), (lo, 'range', ''), ((hi + lo) / 2, 'range', '')]
    d = X.d15
    for n in (ZK['vp_s'], ZK['vp_l']):
        f += profile(d['h'][e-n+1:e+1], d['l'][e-n+1:e+1], d['c'][e-n+1:e+1], d['v'][e-n+1:e+1], '')
    for P, arr, hi_side in ((A1['ph'], A1['h'], True), (A1['pl'], A1['l'], False)):
        ps = [p for p in P if p + k <= g and p >= g - ZK['eq_n']]
        for i in range(len(ps)):
            for j2 in range(i + 1, len(ps)):
                a_, b_ = arr[ps[i]], arr[ps[j2]]
                if abs(a_ - b_) <= ZK['eq_tol'] * a_: f.append((max(a_, b_) if hi_side else min(a_, b_), 'liquidity', ''))
    atr = A1['atr'][g]; f.sort(key=lambda x: (x[0], x[1])); groups = []; cur = []
    for x in f:
        if cur and (x[0] - cur[-1][0] > ZK['tol'] * atr or x[0] - cur[0][0] > ZK['maxw'] * atr): groups.append(cur); cur = []
        cur.append(x)
    groups.append(cur)
    return [(gr[0][0] - ZK['pad'] * atr, gr[-1][0] + ZK['pad'] * atr) for gr in groups
            if len(set(x[1] for x in gr)) >= 2 and len(set(round(x[0], 8) for x in gr)) >= 2]

def audit():
    T = pickle.load(open(OUT + 'portfolio.pkl', 'rb'))
    coins = {s: Coin(s) for s in ('BTCUSDT', 'ETHUSDT')}
    fails = []; passed = {}
    def ok(tr, rule, cond):
        passed.setdefault(rule, [0, 0]); passed[rule][0] += 1
        if cond: passed[rule][1] += 1
        else: fails.append((rule, tr['setup'], tr['sym'], pd.to_datetime(tr['t_dec'], unit='ms')))
    # ---- Part 2 daily rules, from the final trade list
    df = pd.DataFrame(T).sort_values('t_dec')
    for i, tr in df.iterrows():
        day = tr.t_dec // DAY
        same = df[(df.t_dec // DAY == day) & (df.t_dec < tr.t_dec)]
        ok(tr, 'R-P2.1 max 3 trades a day', len(same) < 3)
        lost = df[(df.t_exit // DAY == day) & (df.t_exit <= tr.t_dec) & (df.R < -0.05)]
        ok(tr, 'R-P2.2 stop after 2 losses', len(lost) < 2)
        open_same = df[(df.sym == tr.sym) & (df.t_dec < tr.t_dec) & (df.t_exit > tr.t_dec)]
        ok(tr, 'one position per coin', len(open_same) == 0)
        ok(tr, 'R-P2.3 risk 1% of equity', abs(tr.risk_usd - 0.01 * tr.eq_before) < 1e-6 * tr.eq_before or tr.notional >= 9.999 * tr.eq_before)
    for tr in T:
        X = coins[tr['sym']]; D = X.d5 if tr['tf'] == '5m' else X.d15; bar = M5 if tr['tf'] == '5m' else M15
        o, h, l, c, t = D['o'], D['h'], D['l'], D['c'], D['t']; j = tr['j']; d = -1 if tr['side'] == 'short' else 1
        dt = t[j] + bar; en, sl = tr['en'], tr['sl']; risk = abs(en - sl); a = D['atr'][j]
        ok(tr, 'decision time = entry candle close', dt == tr['t_dec'])
        ok(tr, 'R-P9.1 no weekends', pd.to_datetime(dt, unit='ms').weekday() < 5)
        ok(tr, 'entry = close of the signal candle', abs(en - c[j]) < 1e-9)
        # 1h range (independent)
        g = [i for i in range(len(X.d1['t'])) if X.d1['t'][i] + H1 <= dt][-120:]
        rhi, rlo = X.d1['h'][g].max(), X.d1['l'][g].min(); R = rhi - rlo; mid = (rhi + rlo) / 2
        def edge(p): return abs(p - mid) <= R / 12 or ((p >= rlo + 2 * R / 3) if d == -1 else (p <= rlo + R / 3))
        fin = tr['targets'][-1]; dist = d * (fin - en)
        ok(tr, 'R-K final target >= 0.5%', dist >= 0.005 * en - 1e-9)
        ok(tr, 'R-K final target >= 1.5x stop', dist >= 1.5 * risk - 1e-9)
        ok(tr, 'R-K stop >= 0.4%', risk / en >= 0.004 - 1e-12)
        ok(tr, 'R-T targets in order toward profit', all(d * (tr['targets'][i+1] - tr['targets'][i]) > 0 for i in range(len(tr['targets']) - 1)) and d * (tr['targets'][0] - en) > 0)
        # fills
        ex = [f for f in tr['fills'] if f[3] != 'entry']
        ok(tr, 'fills: parts sum to 1', abs(sum(f[2] for f in ex) - 1) < 1e-6)
        ok(tr, 'fills: every price inside its candle', all(l[f[0]] - 1e-9 <= f[1] <= h[f[0]] + 1e-9 for f in ex))
        Rre = sum(f[2] * d * (f[1] - en) / risk for f in ex)
        ok(tr, 'fills: R recomputes', abs(Rre - tr['R']) < 1e-6)
        if tr['setup'] in ('A deviation', 'C mean reversion'):
            L = tr['level']
            # level = a 15m/1h swing point known before entry, younger than its age limit
            age = 3 * DAY if tr['setup'] == 'A deviation' else 7 * DAY
            side = 'H' if d == -1 else 'L'
            ok(tr, 'R-L1 level is a 15m/1h swing point known before entry',
               any(abs(v[1] - L) < 1e-9 and v[2] == side and v[0] <= dt and v[3] >= dt - age for v in X.lv))
            ok(tr, 'R-L3 not in the middle of the 1h range', edge(L))
            ok(tr, 'R-L1b setup level is a 15m swing', tr['level_tf'] == '15m')
            ok(tr, 'R-Z level inside a 4h/1h zone (rebuilt independently)', any(lo - 1e-9 <= L <= hi + 1e-9 for lo, hi in zones_at(X, dt)))
            s0 = tr['s0']
            # 5m candle of the level's swing point (for divergence)
            a5 = np.searchsorted(t, tr['level_t']); b5 = np.searchsorted(t, tr['level_t'] + (M15 if tr['level_tf'] == '15m' else H1))
            seg = np.arange(a5, b5); p5 = seg[np.argmax(h[seg])] if d == -1 else seg[np.argmin(l[seg])]
            w0 = max(0, s0 - 3); r = D['r']
            div = (r[s0:j+1].max() < r[p5-1:p5+2].max()) if d == -1 else (r[s0:j+1].min() > r[p5-1:p5+2].min())
            dot = (D['red'] if d == -1 else D['green'])[w0:j+1].any()
            opp = (D['green'] if d == -1 else D['red'])[w0:j+1].any()
            brk = False
            for k in range(j, w0 - 1, -1):
                ln = line_broken_at(D, k, d)
                if ln:
                    p2, r2, m = ln; brk = (r[j] < r2 + m * (j - p2)) if d == -1 else (r[j] > r2 + m * (j - p2)); break
            sh = any(shift_at(D, k, d) for k in range(w0, j + 1))
            n = int(div) + int(dot) + int(brk) + int(sh)
            ok(tr, 'R-S 2+ Part-5 signals (recomputed)', n >= 2)
            ok(tr, 'R-S1 RSI line break (recomputed)', brk)
            ok(tr, 'R-S2 Cipher B dot at the band (recomputed)', bool(dot))
            ok(tr, 'R-P9.3 no opposite Cipher B dot', not opp)
            sweep = h[s0:j+1].max() if d == -1 else l[s0:j+1].min()
            ok(tr, 'R-A6/C4 stop beyond the sweep', (sl > sweep) if d == -1 else (sl < sweep))
            ok(tr, 'R-P9.4 not chasing', abs(en - L) <= 0.5 * abs(tr['targets'][0] - L) + 1e-9)
            ok(tr, 'R-T first target = a level in the way or the 50 EMA',
               tr['tg_kind'][0] == 'e50' or tr['tg_kind'][0] == 'p')
            if tr['setup'] == 'A deviation':
                ok(tr, 'R-A2 price swept the level', (sweep > L) if d == -1 else (sweep < L))
                ok(tr, 'R-A3 candle closed back inside', (c[j] < L) if d == -1 else (c[j] > L))
            else:
                ok(tr, 'R-C1 RSI >= 75 / <= 25 at the extreme', (r[s0] >= 75) if d == -1 else (r[s0] <= 25))
                ok(tr, 'R-C1 run >= 4 ATR from the 50 EMA', d * (D['e50'][s0] - (h[s0] if d == -1 else l[s0])) >= 4 * D['atr'][s0] - 1e-9)
                ok(tr, 'R-C3 entry at the level (within 0.5 ATR)', abs(en - L) <= 0.5 * a + 1e-9)
        else:   # wedge
            w = tr['wedge']; A_ = lambda x: w['y1'] + w['sA'] * (x - w['x1']); B_ = lambda x: w['y2'] + w['sB'] * (x - w['x2'])
            Bk = A_ if w['brk'] == 1 else B_; Op = B_ if w['brk'] == 1 else A_
            tests = w['tests']
            ok(tr, 'R-B1 exactly 5 touches, alternating lines', len(tests) == 5 and all(tests[i][2] != tests[i+1][2] for i in range(4)))
            x5 = tests[-1][3]; u_is_A_upper = A_(x5) > B_(x5)
            cut = False
            for x in range(w['x1'] + 1, x5 + 1):
                top, bot = max(o[x], c[x]), min(o[x], c[x]); U = A_(x) if u_is_A_upper else B_(x); Lw = B_(x) if u_is_A_upper else A_(x)
                if x > w['x2'] and (top > U + 1e-9 * U or bot < Lw - 1e-9 * Lw): cut = True; break
            ok(tr, 'R-B1 lines never cut a candle body', not cut)
            sU = w['sA'] if u_is_A_upper else w['sB']; sL = w['sB'] if u_is_A_upper else w['sA']
            ok(tr, 'R-B1 both lines slope the same way and converge',
               (sU > 0 and sL > 0 and sL > sU and d == -1) or (sU < 0 and sL < 0 and sU < sL and d == 1))
            x0, r0, m = w['rline']; r = D['r']
            ok(tr, 'R-B2 RSI closed beyond its line (entry)', (r[j] < r0 + m * (j - x0)) if d == -1 else (r[j] > r0 + m * (j - x0)))
            w0 = max(0, x5 - 3)
            dot = (D['red'] if d == -1 else D['green'])[w0:j+1].any(); opp = (D['green'] if d == -1 else D['red'])[w0:j+1].any()
            os_ = [q for q in tests if q[2] != w['brk']]
            div = len(os_) >= 2 and ((r[os_[-1][0]] < r[os_[-2][0]]) if d == -1 else (r[os_[-1][0]] > r[os_[-2][0]]))
            sh = any(shift_at(D, k, d) for k in range(w0, j + 1))
            ok(tr, 'R-S 2+ Part-5 signals (recomputed)', 1 + int(dot) + int(div) + int(sh) >= 2)
            ok(tr, 'R-S2 Cipher B dot at the band (recomputed)', bool(dot))
            ok(tr, 'R-P9.3 no opposite Cipher B dot', not opp)
            ok(tr, 'R-B4 not at the tip', abs(A_(j) - B_(j)) >= 0.2 * w['w1'] - 1e-9)
            ok(tr, 'R-B5 stop beyond the opposite line', (sl > Op(j)) if d == -1 else (sl < Op(j)))
            base = Bk(w['sig']) if (w['sig'] is not None and j >= w['sig']) else Bk(j)
            ok(tr, 'R-B6 max target = measured move from the break', abs(tr['targets'][-1] - (base + d * w['w1'])) < 1e-6 * en)
            top = h[w['x1']:j+1].max() if d == -1 else l[w['x1']:j+1].min()
            ok(tr, 'R-L3 not in the middle of the 1h range', edge(top))
            ok(tr, 'R-Z wedge extreme inside a 4h/1h zone (rebuilt independently)', any(lo - 1e-9 <= top <= hi + 1e-9 for lo, hi in zones_at(X, dt)))
            ok(tr, 'R-P9.4 not chasing', abs(en - Op(j)) <= 0.5 * abs(tr['targets'][0] - Op(j)) + 1e-9)
    print(f'{len(T)} trades audited\n')
    print(f"{'rule':58s} pass / checked")
    for k, (n, p) in passed.items(): print(f'{k:58s} {p:4d} / {n:<4d}{"" if p == n else "  <-- FAIL"}')
    print('\nfailures:', len(fails))
    for f in fails[:40]: print(' ', f)
    return fails, passed

if __name__ == '__main__':
    audit()
