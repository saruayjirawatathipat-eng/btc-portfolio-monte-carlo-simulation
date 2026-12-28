import sys, json, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, '/home/user/mwc-notes/backtest'); sys.path.insert(0, '/home/user/mwc-notes/backtest/full')
import mwc_full_bt as V1
OUT = '/home/user/mwc-notes/journal'
G, R, BL, GR, PU, DG = '#26a69a', '#ef5350', '#2962ff', '#787b86', '#7b1fa2', '#1b5e20'
d = json.load(open('/tmp/claude-0/s/348816040280/scratchpad/t2/BTC_1m.json'))[:-1]
t = np.array([r[0] for r in d]); o, h, l, c = (np.array([float(r[i]) for r in d]) for i in (1, 2, 3, 4))
loc = lambda x: pd.to_datetime(x + 7 * 3600000, unit='ms'); K = {loc(t[i]).strftime('%H:%M'): i for i in range(len(t)) if loc(t[i]).day == 27}
r = V1.rsi(c); e50, e200 = V1.ema(c, 50), V1.ema(c, 200); red, green = V1.cipher_b(h, l, c)
ap = (h + l + c) / 3; esa = V1.ema(ap, 9); de = V1.ema(np.abs(ap - esa), 9); ci = (ap - esa) / (0.015 * de)
wt1 = V1.ema(ci, 12); wt2 = pd.Series(wt1).rolling(4).mean().values
OFF = 26; EN, SL, TP = 49800 + OFF, 49730 + OFF, 49953 + OFF          # your Bitunix prices, drawn at Binance level
a, b = K['21:30'], K['22:37']; s = slice(a, b + 1); x = np.arange(b - a + 1); q = lambda k: K[k] - a
def candles(ax):
    for i in x:
        j = a + i; col = G if c[j] >= o[j] else R
        ax.vlines(i, l[j], h[j], color=col, lw=0.8, zorder=2)
        ax.add_patch(plt.Rectangle((i - 0.3, min(o[j], c[j])), 0.6, max(abs(c[j] - o[j]), 0.5), color=col, zorder=3))
def note(ax, xx, yy, txt, dx, dy, col='black'):
    ax.annotate(txt, (xx, yy), xytext=(dx, dy), textcoords='offset points', fontsize=8.5, color=col, ha='center', va='center',
                arrowprops=dict(arrowstyle='->', color=col, lw=0.8), bbox=dict(boxstyle='round,pad=0.25', fc='white', ec=col, lw=0.6, alpha=0.95), zorder=6)
fig, (ax, ar, aw) = plt.subplots(3, 1, figsize=(11, 9), sharex=True, gridspec_kw=dict(height_ratios=[3.2, 1.3, 1.3]))
candles(ax); ax.plot(x, e50[s], color='#ff9800', lw=1, label='1m 50 EMA'); ax.plot(x, e200[s], color='#7e57c2', lw=1, label='1m 200 EMA')
uA, uB = (q('21:40'), 50145.0), (q('22:10'), 49833.49); lA, lB = (q('21:43'), 49861.38), (q('22:12'), 49761.21)
mu = (uB[1] - uA[1]) / (uB[0] - uA[0]); ml = (lB[1] - lA[1]) / (lB[0] - lA[0])
xe = q('22:17'); ax.plot([uA[0], xe], [uA[1], uA[1] + mu * (xe - uA[0])], color='black', lw=1.5, label='Wedge lines (falling, converging): 4 tests')
ax.plot([lA[0], xe], [lA[1], lA[1] + ml * (xe - lA[0])], color='black', lw=1.5)
for n, (xx, yy, side) in enumerate(((uA[0], uA[1], 1), (lA[0], lA[1], -1), (uB[0], uB[1], 1), (lB[0], lB[1], -1)), 1):
    ax.annotate(str(n), (xx, yy), xytext=(0, 13 * side), textcoords='offset points', ha='center', va='center', fontsize=9.5, fontweight='bold',
                color='white', bbox=dict(boxstyle='circle,pad=0.25', fc=PU, ec='none'), zorder=7)
ie = q('22:14')
for y, txt, col, ls in ((EN, 'Entry ~49,800 Bitunix', DG, '-'), (SL, 'Stop ~49,730 Bitunix', R, '--'), (TP, 'TP ~49,953 Bitunix', G, '--')):
    ax.hlines(y, ie, x[-1], color=col, lw=1.1, ls=ls); ax.text(x[-1] + 0.8, y, txt, color=col, fontsize=8, va='center')
mm = c[K['22:13']] + (uA[1] - (lA[1] + ml * (uA[0] - lA[0])))
ax.hlines(mm, ie, x[-1], color=PU, lw=1, ls=':'); ax.text(ie, mm - 6, f'Measured move from the break {mm:,.0f} (not reached by 22:37)', color=PU, fontsize=8, ha='left', va='top')
note(ax, q('22:12'), 49761.2, 'Sweep under the 22:06 low and\nthe 200 EMA: 49,761, close 49,794', -10, -38, 'black')
note(ax, q('22:13'), 49825.8, 'Break: 22:13 closes above\nthe upper line + RSI break', -120, 45, DG)
ax.scatter([ie], [EN], marker='^', s=100, color=DG, zorder=8)
note(ax, q('22:28'), 49993.4, 'TP hit 22:28\n(14 minutes in)', 20, 30, DG)
note(ax, q('21:40'), 50145, 'High 50,145 at 21:40\n(after the 20:33 crash to 49,258)', 95, -8, 'black')
ax.set_ylim(49700, 50240); ax.set_xlim(-1, x[-1] + 13); ax.grid(alpha=0.25); ax.legend(loc='upper right', fontsize=8); ax.set_ylabel('USDT')
ax.set_title(f'Trade #2, BTCUSDT 1m (Binance). Your Bitunix prices drawn {OFF} higher, where Binance traded. Times UTC+7', fontsize=11)
ar.plot(x, r[s], color='#7e57c2', lw=1.3, label='RSI 14')
r1, r2 = (q('21:39'), r[K['21:39']]), (q('22:05'), r[K['22:05']]); mr = (r2[1] - r1[1]) / (r2[0] - r1[0]); xr = q('22:20')
ar.plot([r1[0], xr], [r1[1], r1[1] + mr * (xr - r1[0])], color='black', lw=1.2, label='Your falling RSI line (21:39 high through 22:05)')
ar.scatter([q('22:13')], [r[K['22:13']]], color=G, s=32, zorder=5); note(ar, q('22:13'), r[K['22:13']], f"22:13 close {r[K['22:13']]:.0f} vs line {r1[1] + mr * (q('22:13') - r1[0]):.0f}: the break", -95, -24, DG)
ar.axhline(50, color=GR, lw=0.6, ls=':'); ar.set_ylim(30, 82); ar.legend(loc='upper right', fontsize=7.5); ar.grid(alpha=0.25); ar.set_ylabel('RSI')
aw.plot(x, wt1[s], color=BL, lw=1.2, label='wt1'); aw.plot(x, wt2[s], color='#90caf9', lw=1.2, label='wt2')
for yb in (-53, 53): aw.axhline(yb, color=G if yb < 0 else R, lw=0.8, ls='--')
gi = [i for i in range(a, b + 1) if green[i]]; ri = [i for i in range(a, b + 1) if red[i]]
aw.scatter([i - a for i in gi], wt2[gi], color=G, s=55, zorder=5, label='Green dot'); aw.scatter([i - a for i in ri], wt2[ri], color=R, s=55, zorder=5, label='Red dot')
aw.set_ylim(-80, 105); aw.legend(loc='upper right', fontsize=7.5, ncol=4); aw.grid(alpha=0.25); aw.set_ylabel('Cipher B wave')
idx = [i for i in x if loc(t[a + i]).minute % 10 == 0]; aw.set_xticks(idx); aw.set_xticklabels([loc(t[a + i]).strftime('%H:%M') for i in idx], fontsize=8)
fig.tight_layout(); fig.savefig(f'{OUT}/t2_fig1_1m_trade.png', dpi=150); plt.close(fig); print('saved', mm)
