import sys, json, numpy as np, pandas as pd
sys.path.insert(0, '/home/user/mwc-notes/backtest'); sys.path.insert(0, '/home/user/mwc-notes/backtest/full'); sys.path.insert(0, '/home/user/mwc-notes/backtest/full/v5'); sys.path.insert(0, '/tmp/claude-0/s/348816040280/scratchpad/wfix')
import mwc_full_bt as V1, zones as Zm, w6, w7
def load(tf):
    a = np.array([[float(x) for x in r[:6]] for r in json.load(open(f'/tmp/claude-0/s/348816040280/scratchpad/t3/BTC_{tf}.json'))]); return {k: a[:, i] for i, k in enumerate('tohlcv')}
D = load('1m'); o, h, l, c, t = D['o'], D['h'], D['l'], D['c'], D['t']
TH = lambda ms: (pd.to_datetime(ms, unit='ms') + pd.Timedelta(hours=7)).strftime('%H:%M')
k_of = lambda s: int(np.searchsorted(t, pd.Timestamp('2026-12-28 ' + s).value // 10**6 - 7 * 3600000))
kE = k_of('17:09')
# pixel -> candle index / price (fits from the swing points)
X0, XS = 950 - 3.463 * kE, 3.463
px2k = lambda x: (x - X0) / XS
ys = np.array([245, 406, 230, 648]); ps = np.array([48430.75, 48146.37, 48454.92, 47676.34]); m = np.polyfit(ys, ps, 1); y2p = lambda y: np.polyval(m, y)
print('15:45 Binance O/H:', o[k_of('15:45')], h[k_of('15:45')], '(your header bar: O 48,279.8 H 48,294.6 on Bitunix)')
def line(p1, p2):
    k1, k2 = px2k(p1[0]), px2k(p2[0]); v1, v2 = y2p(p1[1]), y2p(p2[1]); s = (v2 - v1) / (k2 - k1); return lambda k: v1 + s * (k - k1), s
up, su = line((405, 420), (958, 177)); lo, sl = line((485, 648), (1010, 152))
print(f'upper line {su:.2f} $/min, lower line {sl:.2f} $/min; upper starts {TH(t[int(px2k(405))])}, lower starts {TH(t[int(px2k(485))])}')
a, b = k_of('14:10'), k_of('16:50')
ph, pl = V1.pivots(h, l, 2)
print('upper-line tests (high within 25):', [(TH(t[i]), h[i], round(h[i] - up(i))) for i in ph if a <= i <= b and abs(h[i] - up(i)) <= 25])
print('lower-line tests (low within 25):', [(TH(t[i]), l[i], round(l[i] - lo(i))) for i in pl if a <= i <= b and abs(l[i] - lo(i)) <= 25])
brk = next(i for i in range(k_of('16:30'), kE + 5) if c[i] < lo(i)); print('first 1m close below the lower line:', TH(t[brk]), c[brk], 'line', round(lo(brk)))
apex = (lambda: next((i for i in range(a, a + 1000) if up(i) - lo(i) <= 0), None))(); print('lines meet at', TH(t[apex]) if apex and apex < len(t) else apex)
print('user vertical line x880 ->', TH(t[int(round(px2k(880)))]), 'top', round(y2p(290)), 'bottom', round(y2p(585)), 'length', round(y2p(290) - y2p(585)))
# RSI and the user's RSI lines (RSI panel: 70 at y=913, 30 at y=1052)
r = V1.rsi(c); ry = lambda y: 70 - (y - 913) / 3.475
def rline(p1, p2):
    k1, k2 = px2k(p1[0]), px2k(p2[0]); v1, v2 = ry(p1[1]), ry(p2[1]); s = (v2 - v1) / (k2 - k1); return lambda k: v1 + s * (k - k1)
rup = rline((350, 1075), (965, 912))
print('RSI rising line from', TH(t[int(px2k(350))]), round(ry(1075), 1), '| RSI vs it:', [(TH(t[i]), round(r[i], 1), round(rup(i), 1)) for i in range(k_of('16:40'), kE + 2) if (r[i] < rup(i)) != (r[i - 1] < rup(i - 1))])
red, green = V1.cipher_b(h, l, c)
ap = (h + l + c) / 3; esa = V1.ema(ap, 9); de = V1.ema(np.abs(ap - esa), 9); ci = (ap - esa) / (0.015 * de); w1 = V1.ema(ci, 12); w2 = pd.Series(w1).rolling(4).mean().values
cross = [(TH(t[i]), 'down' if w1[i] < w2[i] else 'up', round(w2[i])) for i in range(k_of('16:20'), k_of('18:20')) if (w1[i] < w2[i]) != (w1[i - 1] < w2[i - 1])]
print('all wave crosses 16:20-18:20:', cross)
# after the entry
EN = 48293.0; SL = y2p(244); TP = y2p(581); BE = y2p(408)
lowk = kE + int(np.argmin(l[kE:k_of('18:03')])); print(f'entry {EN} stop {SL:.0f} TP {TP:.0f} BE line {BE:.0f}; stop {SL-EN:.0f} pts = {(SL-EN)/EN:.2%}; TP {EN-TP:.0f} = {(EN-TP)/EN:.2%}; RR {(EN-TP)/(SL-EN):.2f}; BE line at +{(EN-BE)/EN:.2%}')
print('best after entry:', TH(t[lowk]), l[lowk], f'+{EN - l[lowk]:.0f} = {(EN - l[lowk]) / EN:.2%} = {(EN - l[lowk]) / (SL - EN):.2f}R')
back = next(i for i in range(lowk, len(t)) if h[i] >= EN); print('price back at the entry:', TH(t[back]), h[back])
stp = next((i for i in range(kE, len(t)) if h[i] >= SL), None); print('original stop level traded:', TH(t[stp]) if stp else None, h[stp] if stp else None)
print('lowest after 18:12:', l[k_of('18:12'):].min(), 'last', TH(t[-1]), c[-1])
# Wedge Finder on 1m
P = dict(w6.P0); P['maxSeg'] = 0.6; P['p1'] = 'entered'; out, found = w7.run2(o, h, l, c, P)
for w in found:
    if t[w['found']] >= t[k_of('13:30')]:
        print('Wedge Finder:', 'rising' if w['fam'] == -1 else 'falling', 'shown', TH(t[w['found']] + 60000), 'touches', [(TH(t[q[0]]), round(q[1])) for q in w['tests']], 'signal' if 'sig' in w else '')
# zones (my rule)
D15 = load('15m'); D1z, Z = Zm.build(D15, pd.Timestamp('2026-12-27').value // 10**6); C = dict(zt1c=D1z['t'] + 3600000, zones=Z)
ET = t[kE]
for px in (48293, 48350, 48431, 48146): print('zone at', px, Zm.zone_at(C, ET, px))
g = int(np.searchsorted(C['zt1c'], ET, 'right')) - 1; print('zones 47,600-48,900:', [(round(z[0]), round(z[1]), z[3]) for z in Z[g] if z[1] > 47600 and z[0] < 48900])
