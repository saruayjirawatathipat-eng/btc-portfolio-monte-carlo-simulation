import sys, json, time, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, '/home/user/mwc-notes/backtest'); sys.path.insert(0, '/home/user/mwc-notes/backtest/full'); import mwc_full_bt as V1
G, R, BL, GR, DG = '#26a69a', '#ef5350', '#2962ff', '#787b86', '#1b5e20'
d = json.load(open('/tmp/claude-0/s/348816040280/scratchpad/zec/ZEC_5m.json'))
t = np.array([r[0] for r in d]); o, h, l, c = (np.array([r[i] for r in d]) for i in (1, 2, 3, 4))
TH = lambda x: time.strftime('%H:%M', time.gmtime(x / 1000 + 7 * 3600)); K = {TH(t[i]): i for i in range(len(t)) if t[i] > t[-1] - 20 * 3600000}
e50, e200, r = V1.ema(c, 50), V1.ema(c, 200), V1.rsi(c); red, green = V1.cipher_b(h, l, c)
with np.errstate(all='ignore'):
    ap = (h + l + c) / 3; esa = V1.ema(ap, 9); de = V1.ema(np.abs(ap - esa), 9); ci = (ap - esa) / (0.015 * de)
wt1 = V1.ema(ci, 12); wt2 = np.convolve(wt1, np.ones(4) / 4, 'full')[:len(wt1)]
a, b = K['16:00'], len(t) - 1; s = slice(a, b + 1); x = np.arange(b - a + 1); q = lambda k: K[k] - a
fig, (ax, ar, aw) = plt.subplots(3, 1, figsize=(12, 9.2), sharex=True, gridspec_kw=dict(height_ratios=[3.4, 1.2, 1.2]))
for i in x:
    j = a + i; col = G if c[j] >= o[j] else R
    ax.vlines(i, l[j], h[j], color=col, lw=0.8, zorder=2); ax.add_patch(plt.Rectangle((i - 0.35, min(o[j], c[j])), 0.7, max(abs(c[j] - o[j]), 0.05), color=col, zorder=3))
ax.plot(x, e50[s], color='#ff9800', lw=1.2, label='5m 50 EMA'); ax.plot(x, e200[s], color='#7e57c2', lw=1.2, label='5m 200 EMA')
ax.axhspan(824.4, 828.5, color='#f2c14e', alpha=0.13, lw=0); ax.text(1, 828.1, 'Next volume block 824.4-828.5 (5m/15m VRVP)', fontsize=8, color=TX if (TX := '#444') else None)
ax.axhspan(811.6, 819.6, color='#2f8fe0', alpha=0.07, lw=0); ax.text(1, 811.9, 'Main volume block 811.6-819.6', fontsize=8, color='#444')
ax.hlines(817.22, q('18:25'), q('19:45'), color=BL, ls='--', lw=1); ax.text(q('18:25'), 817.45, 'BOS 817.22 (18:25 high)', color=BL, fontsize=8)
ax.hlines(823.87, q('19:50'), x[-1], color='black', ls=':', lw=1.1); ax.text(x[-1] + 0.8, 824.05, '19:50 high 823.87', fontsize=8, va='bottom')
i4, i5 = q('19:30'), q('20:10')
xt = np.array([q('16:00'), q('19:45')]); ax.plot(xt, 833.0 - 0.03586 * (295 + (xt - q('16:00')) * 5), color='black', lw=1.3, ls='-.', label='Your falling trendline from the 11:05 high 832.50')
ax.hlines(821.64, 0, x[-1], color='black', lw=1.1); ax.text(x[-1] + 0.8, 821.64, '15:40 high 821.64 (your line)', fontsize=8, va='center')
xs = np.array([q('19:50'), q('20:45')]); ax.plot(xs, 823.87 - 0.314 * (xs - q('19:50')), color='black', lw=1.3, ls='-.')
ax.annotate('Your falling line from the 19:50 high:\n20:20 closes above it (823.06)', (q('20:20'), 823.06), xytext=(70, 82), textcoords='offset points', fontsize=8.5, ha='center', va='center', arrowprops=dict(arrowstyle='->', lw=0.8), bbox=dict(boxstyle='round,pad=0.25', fc='white', ec='black', lw=0.6), zorder=7)
for y, txt, col, ls, x0, x1 in ((832.28, 'Long TP 832.28', G, '--', i4, i5), (826.26, 'Long TP1 826.26', G, '--', i4, x[-1]), (817.29, 'Long entry 817.29 ', DG, '-', i4, i5), (811.95, 'Long stop 811.95', R, '--', i4, x[-1]),
                                (823.68, 'Short stop 823.68', R, '--', i5, x[-1]), (820.77, 'Short entry 820.77', R, '-', i5, x[-1]), (817.45, 'Short TP 817.45 (50 EMA)', G, ':', i5, x[-1])):
    ax.hlines(y, x0, x1, color=col, ls=ls, lw=1.2); ax.text(x[-1] + 0.8, y + (-0.35 if txt.startswith('Long entry') else 0.3 if txt.startswith('Short TP') else 0), txt, color=col, fontsize=8, va='center')
def note(axx, xx, yy, txt, dx, dy, col='black'):
    axx.annotate(txt, (xx, yy), xytext=(dx, dy), textcoords='offset points', fontsize=8.5, color=col, ha='center', va='center', arrowprops=dict(arrowstyle='->', color=col, lw=0.8), bbox=dict(boxstyle='round,pad=0.25', fc='white', ec=col, lw=0.6), zorder=7)
ax.scatter([i4], [817.29], marker='^', s=90, color=DG, zorder=8); ax.scatter([i5], [820.77], marker='v', s=90, color=R, zorder=8)
note(ax, i4, 817.29, '#4 long 19:30\nbreakout retest of the BOS', -60, 45, DG)
note(ax, i5, 820.77, 'Close long, #5 short 20:10\n(5m RSI broke its rising line)', -40, -62, R)
note(ax, q('20:30'), 824.67, '20:33 wick 824.67: sweeps the\n19:50 high, stops the short,\nturns at the next volume block', -120, 10, R)
note(ax, q('20:45'), 816.90, '20:45 low 816.90:\nshort TP hit after the stop', 40, -30, DG)
note(ax, q('18:20'), 810.12, '18:20 low 810.12', 30, -20)
ax.set_ylim(809, 834); ax.set_xlim(-1, x[-1] + 22); ax.grid(alpha=0.25); ax.legend(loc='upper left', fontsize=8); ax.set_ylabel('USDT')
ax.set_title('Trades #4 and #5, ZECUSDT perp 5m (Bitunix), 29 Dec. Times UTC+7', fontsize=11)
ar.plot(x, r[s], color='#7e57c2', lw=1.2, label='RSI 14'); xr = np.array([q('18:15'), q('20:30')]); ar.plot(xr, 33.5 + 1.078 * (xr - q('18:15')), color='black', lw=1.2, label='Your rising RSI line (18:15 and 19:00 lows)')
ar.scatter([q('20:10')], [r[K['20:10']]], color=R, s=30, zorder=5); note(ar, q('20:10'), r[K['20:10']], 'Closes under the line 20:10\n(RSI 57, never above 70)', -110, -16, R)
ar.axhline(70, color=GR, lw=0.6, ls=':'); ar.axhline(30, color=GR, lw=0.6, ls=':'); ar.set_ylim(20, 85); ar.legend(loc='upper left', fontsize=7.5); ar.grid(alpha=0.25); ar.set_ylabel('RSI')
aw.plot(x, wt1[s], color=BL, lw=1.1, label='wt1'); aw.plot(x, wt2[s], color='#90caf9', lw=1.1, label='wt2')
for yb in (-53, 53): aw.axhline(yb, color=G if yb < 0 else R, lw=0.8, ls='--')
gi = [i for i in range(a, b + 1) if green[i]]; ri = [i for i in range(a, b + 1) if red[i]]
aw.scatter([i - a for i in gi], wt2[gi], color=G, s=45, zorder=5, label='Green dot (band)'); aw.scatter([i - a for i in ri], wt2[ri], color=R, s=45, zorder=5, label='Red dot (band)')
aw.set_ylim(-100, 100); aw.legend(loc='upper left', fontsize=7.5, ncol=4); aw.grid(alpha=0.25); aw.set_ylabel('Cipher B wave')
idx = [i for i in x if TH(t[a + i]).endswith(':00') or TH(t[a + i]).endswith(':30')]; aw.set_xticks(idx); aw.set_xticklabels([TH(t[a + i]) for i in idx], fontsize=8)
fig.tight_layout(); fig.savefig('/home/user/mwc-notes/journal/t4_t5_zec_5m.png', dpi=150)
