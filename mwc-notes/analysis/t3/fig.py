import sys, json, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, '/home/user/mwc-notes/backtest'); sys.path.insert(0, '/home/user/mwc-notes/backtest/full'); sys.path.insert(0, '/home/user/mwc-notes/backtest/full/v5'); sys.path.insert(0, '/tmp/claude-0/s/348816040280/scratchpad/wfix')
import mwc_full_bt as V1, w6, w7
OUT = '/home/user/mwc-notes/journal'; G, R, BL, GR, PU, DG = '#26a69a', '#ef5350', '#2962ff', '#787b86', '#7b1fa2', '#1b5e20'
d = json.load(open('/tmp/claude-0/s/348816040280/scratchpad/t3/BTC_1m.json'))[:-1]
t = np.array([r[0] for r in d]); o, h, l, c = (np.array([float(r[i]) for r in d]) for i in (1, 2, 3, 4))
loc = lambda x: pd.to_datetime(x + 7 * 3600000, unit='ms'); K = {loc(t[i]).strftime('%H:%M'): i for i in range(len(t)) if loc(t[i]).day == 28}
r = V1.rsi(c); e50, e200 = V1.ema(c, 50), V1.ema(c, 200); red, green = V1.cipher_b(h, l, c)
with np.errstate(all='ignore'):
    ap = (h + l + c) / 3; esa = V1.ema(ap, 9); de = V1.ema(np.abs(ap - esa), 9); ci = (ap - esa) / (0.015 * de)
wt1 = V1.ema(ci, 12); wt2 = pd.Series(wt1).rolling(4).mean().values
P = dict(w6.P0); P['maxSeg'] = 0.6; P['p1'] = 'entered'; _, found = w7.run2(o, h, l, c, P)
W = [w for w in found if w['found'] >= K['16:00']][0]
EN, SL, TP, BE, LEV = 48293.0, 48435.0, 47807.0, 48129.0, 48433.73
a, b = K['14:00'], K['18:21']; s = slice(a, b + 1); x = np.arange(b - a + 1); q = lambda k: K[k] - a
def candles(ax):
    for i in x:
        j = a + i; col = G if c[j] >= o[j] else R
        ax.vlines(i, l[j], h[j], color=col, lw=0.6, zorder=2)
        ax.add_patch(plt.Rectangle((i - 0.35, min(o[j], c[j])), 0.7, max(abs(c[j] - o[j]), 0.5), color=col, zorder=3))
def note(ax, xx, yy, txt, dx, dy, col='black'):
    ax.annotate(txt, (xx, yy), xytext=(dx, dy), textcoords='offset points', fontsize=8.5, color=col, ha='center', va='center',
                arrowprops=dict(arrowstyle='->', color=col, lw=0.8), bbox=dict(boxstyle='round,pad=0.25', fc='white', ec=col, lw=0.6, alpha=0.95), zorder=6)
fig, (ax, ar, aw) = plt.subplots(3, 1, figsize=(12, 9.4), sharex=True, gridspec_kw=dict(height_ratios=[3.3, 1.3, 1.3]))
candles(ax); ax.plot(x, e50[s], color='#ff9800', lw=1, label='1m 50 EMA'); ax.plot(x, e200[s], color='#7e57c2', lw=1, label='1m 200 EMA')
xe = q('16:50')
for (x0, y0, sl_) in ((W['x1'], W['y1'], W['sA']), (W['x2'], W['y2'], W['sB'])):
    xs = np.array([x0 - a, xe]); ax.plot(xs, y0 + sl_ * (xs - (x0 - a)), color='black', lw=1.5)
ax.plot([], [], color='black', lw=1.5, label='Rising wedge (Wedge Finder): 5 touches')
for n, (k, y) in enumerate([(q0[0], q0[1]) for q0 in W['tests']], 1):
    up = h[k] >= y - 1 and abs(h[k] - y) < abs(l[k] - y)
    ax.annotate(str(n), (k - a, y), xytext=(0, 13 if up else -13), textcoords='offset points', ha='center', va='center', fontsize=9.5, fontweight='bold',
                color='white', bbox=dict(boxstyle='circle,pad=0.25', fc=PU, ec='none'), zorder=7)
ax.hlines(LEV, 0, x[-1], color=BL, lw=1.1, ls='-.'); ax.text(q('14:52'), LEV + 8, '15m swing low 48,434 (10:00): old support, now resistance', color=BL, fontsize=8.5)
ie = q('17:09')
for y, txt, col, ls in ((SL, 'Stop ~48,435', R, '--'), (EN, 'Entry ~48,293', DG, '-'), (BE, 'Your BE line ~48,129', GR, ':'), (TP, 'TP ~47,807 (measured move)', G, '--')):
    ax.hlines(y, ie, x[-1], color=col, lw=1.1, ls=ls); ax.text(x[-1] + 1.5, y, txt, color=col, fontsize=8, va='center')
ax.scatter([ie], [EN], marker='v', s=90, color=R, zorder=8)
note(ax, q('16:42'), c[K['16:42']], '16:42 closes under\nthe lower line', -70, -45, R)
note(ax, q('16:54'), h[K['16:54']], 'Retest 16:54\nfails under the line', 10, 42, 'black')
note(ax, ie, EN, 'Your short 17:09', 30, -42, R)
note(ax, q('17:41'), l[K['17:41']], 'Low 48,146 at 17:41:\n+0.30% = 1.0R, at the\ntouch-4 lows', 0, -45, DG)
note(ax, q('18:03'), 48320, 'Back to entry 18:03', -110, 22, 'black')
note(ax, q('18:12'), h[K['18:12']], 'High 48,455 at 18:12:\nthrough the stop', -70, 30, R)
note(ax, q('14:45'), l[K['14:45']], 'Crash low 47,676', 45, 10, 'black')
ax.set_ylim(47560, 48580); ax.set_xlim(-2, x[-1] + 34); ax.grid(alpha=0.25); ax.legend(loc='lower right', fontsize=8); ax.set_ylabel('USDT')
ax.set_title('Trade #3, BTCUSDT 1m (Binance), 28 Dec. Levels read off your chart, at Binance prices. Times UTC+7', fontsize=11)
ar.plot(x, r[s], color='#7e57c2', lw=1.2, label='RSI 14')
k1, k2 = K['14:15'], K['17:13']; r1, r2 = 23.4, 70.3; xr = np.array([k1 - a, q('16:45')]); ar.plot(xr, r1 + (r2 - r1) / (k2 - k1) * (xr - (k1 - a)), color='black', lw=1.2, label='Your rising RSI line')
ar.scatter([q('16:33')], [r[K['16:33']]], color=R, s=30, zorder=5)
note(ar, q('16:33'), r[K['16:33']], 'RSI breaks its line 16:33,\nbefore price breaks', -120, -62, R)
ar.axhline(70, color=GR, lw=0.6, ls=':'); ar.axhline(30, color=GR, lw=0.6, ls=':'); ar.set_ylim(10, 90); ar.legend(loc='upper right', fontsize=7.5); ar.grid(alpha=0.25); ar.set_ylabel('RSI')
aw.plot(x, wt1[s], color=BL, lw=1.1, label='wt1'); aw.plot(x, wt2[s], color='#90caf9', lw=1.1, label='wt2')
for yb in (-53, 53): aw.axhline(yb, color=G if yb < 0 else R, lw=0.8, ls='--')
gi = [i for i in range(a, b + 1) if green[i]]; ri = [i for i in range(a, b + 1) if red[i]]
aw.scatter([i - a for i in gi], wt2[gi], color=G, s=50, zorder=5, label='Green dot (band)'); aw.scatter([i - a for i in ri], wt2[ri], color=R, s=50, zorder=5, label='Red dot (band)')
aw.set_ylim(-100, 100); aw.legend(loc='upper right', fontsize=7.5, ncol=4); aw.grid(alpha=0.25); aw.set_ylabel('Cipher B wave')
idx = [i for i in x if loc(t[a + i]).minute % 30 == 0]; aw.set_xticks(idx); aw.set_xticklabels([loc(t[a + i]).strftime('%H:%M') for i in idx], fontsize=8)
fig.tight_layout(); fig.savefig(f'{OUT}/t3_fig1_1m_trade.png', dpi=150); plt.close(fig)
print('touches', [(loc(t[q0[0]]).strftime('%H:%M'), round(q0[1])) for q0 in W['tests']], 'lines', W['x1'], W['y1'], W['sA'], W['x2'], W['y2'], W['sB'])
