import sys, json, time, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, '/home/user/mwc-notes/backtest'); sys.path.insert(0, '/home/user/mwc-notes/backtest/full'); import mwc_full_bt as V1
G, R, BL, GR, DG = '#26a69a', '#ef5350', '#2962ff', '#787b86', '#1b5e20'
D = '/tmp/claude-0/s/348816040280/scratchpad/t6/'
d = json.load(open(D + 'bn5_from1.json'))
t = np.array([r[0] for r in d]); o, h, l, c = (np.array([r[i] for r in d]) for i in (1, 2, 3, 4))
TH = lambda x: time.strftime('%H:%M', time.gmtime(x / 1000 + 7 * 3600)); K = {TH(t[i]): i for i in range(len(t)) if t[i] > t[-1] - 12 * 3600000}
e50, e200, r = V1.ema(c, 50), V1.ema(c, 200), V1.rsi(c); red, green = V1.cipher_b(h, l, c)
with np.errstate(all='ignore'):
    ap = (h + l + c) / 3; esa = V1.ema(ap, 9); de = V1.ema(np.abs(ap - esa), 9); ci = (ap - esa) / (0.015 * de)
wt1 = V1.ema(ci, 12); wt2 = np.convolve(wt1, np.ones(4) / 4, 'full')[:len(wt1)]
q15 = json.load(open(D + 'bn_15m.json')); t15 = np.array([x[0] for x in q15]); e15 = V1.ema(np.array([x[4] for x in q15]), 50)
a, b = K['14:00'], len(t) - 1; s = slice(a, b + 1); x = np.arange(b - a + 1); q = lambda k: K[k] - a
fig, (ax, ar, aw) = plt.subplots(3, 1, figsize=(12, 9.4), sharex=True, gridspec_kw=dict(height_ratios=[3.4, 1.2, 1.2]))
for i in x:
    j = a + i; col = G if c[j] >= o[j] else R
    ax.vlines(i, l[j], h[j], color=col, lw=0.8, zorder=2); ax.add_patch(plt.Rectangle((i - 0.35, min(o[j], c[j])), 0.7, max(abs(c[j] - o[j]), 0.5), color=col, zorder=3))
ax.plot(x, e50[s], color='#ff9800', lw=1.2, label='5m 50 EMA'); ax.plot(x, e200[s], color='#7e57c2', lw=1.2, label='5m 200 EMA')
# 15m 50 EMA as a step line (value of the last closed 15m candle)
e15s = [e15[np.searchsorted(t15, t[a + i] - 15 * 60000, 'right') - 1] for i in x]; ax.plot(x, e15s, color='#00897b', lw=1.2, ls='--', label='15m 50 EMA (50,793 at entry)')
ax.axhspan(50780, 51315, color='#2f8fe0', alpha=0.07, lw=0); ax.text(q('16:30'), 51292, 'Volume block 50,780-51,315 (5m, 15m and 1h VRVP)', fontsize=8, color='#444')
# 15m triangle from its swing points
xh = np.array([q('14:45'), x[-1]]); ax.plot(xh, 51362.29 + (51185.05 - 51362.29) / 45 * (xh - q('14:45')), color='black', lw=1.2, ls='-.', label='15m lower highs (14:45, 18:30)')
xl = np.array([q('16:15'), x[-1]]); ax.plot(xl, 50680.44 + (50848.99 - 50680.44) / 36 * (xl - q('16:15')), color='#555', lw=1.2, ls=':', label='15m higher lows (16:15, 19:15)')
ie = q('20:55')
for y, txt, col, ls in ((51077.03, 'Stop 51,077.03', R, '--'), (50896.72, 'Entry 50,896.72', R, '-'), (50671.80, 'TP1 50,671.80', G, '--')):
    ax.hlines(y, ie, x[-1], color=col, ls=ls, lw=1.2); ax.text(x[-1] + 0.8, y, txt, color=col, fontsize=8, va='center')
ax.hlines(50743.65, q('17:25'), x[-1], color='black', ls=':', lw=1); ax.text(x[-1] + 0.8, 50752, '17:27 low 50,743.65', fontsize=8, va='center')
def note(axx, xx, yy, txt, dx, dy, col='black'):
    axx.annotate(txt, (xx, yy), xytext=(dx, dy), textcoords='offset points', fontsize=8.5, color=col, ha='center', va='center', arrowprops=dict(arrowstyle='->', color=col, lw=0.8), bbox=dict(boxstyle='round,pad=0.25', fc='white', ec=col, lw=0.6), zorder=7)
ax.scatter([ie], [50896.72], marker='v', s=90, color=R, zorder=8)
note(ax, ie, 50896.72, 'Short 20:55 at 50,897:\nat the 1m/5m POC, inside the block', -120, -55, R)
note(ax, q('21:20'), 50739.42, '21:24 low 50,739.42 (+0.87R):\nsweeps the 17:27 low, then turns', -150, -22, DG)
note(ax, q('21:30'), 51123.71, '21:30 spike to 51,123.71:\nstop hit at 21:31', -110, 18, R)
note(ax, q('16:15'), 50680.44, '16:15 low 50,680\n(15m and 1h higher low)', 75, -22)
ax.text(1, 51385, '1h: up, above its rising 50 EMA (49,643) and 200 EMA (48,711)', fontsize=9, color='black', bbox=dict(boxstyle='round,pad=0.3', fc='#fff3e0', ec='#ff9800', lw=0.8))
ax.set_ylim(50580, 51440); ax.set_xlim(-1, x[-1] + 22); ax.grid(alpha=0.25); ax.legend(loc='upper right', bbox_to_anchor=(0.80, 1.0), fontsize=7.5); ax.set_ylabel('USDT')
ax.set_title('Trade #6, BTCUSDT 5m (Binance, the feed on my chart), 31 Dec. Times UTC+7', fontsize=11)
ar.plot(x, r[s], color='#7e57c2', lw=1.2, label='RSI 14'); ar.axhline(50, color=GR, lw=0.6, ls=':'); ar.axhline(70, color=GR, lw=0.6, ls=':'); ar.axhline(30, color=GR, lw=0.6, ls=':')
ar.scatter([ie - 1], [r[K['20:50']]], color=R, s=30, zorder=5); note(ar, ie - 1, r[K['20:50']], 'RSI 45 at entry: middle of the range,\nnot exhausted (his short needs ~80)', -150, -18, R)
ar.set_ylim(20, 85); ar.legend(loc='upper left', fontsize=7.5); ar.grid(alpha=0.25); ar.set_ylabel('RSI')
aw.plot(x, wt1[s], color=BL, lw=1.1, label='wt1'); aw.plot(x, wt2[s], color='#90caf9', lw=1.1, label='wt2')
for yb in (-53, 53): aw.axhline(yb, color=G if yb < 0 else R, lw=0.8, ls='--')
gi = [i for i in range(a, b + 1) if green[i]]; ri = [i for i in range(a, b + 1) if red[i]]
aw.scatter([i - a for i in gi], wt2[gi], color=G, s=45, zorder=5, label='Green dot (band)'); aw.scatter([i - a for i in ri], wt2[ri], color=R, s=45, zorder=5, label='Red dot (band)')
note(aw, q('20:45'), wt2[K['20:45']], 'Green dot 20:45, 10 min\nbefore my short', -120, 22, DG)
aw.set_ylim(-100, 100); aw.legend(loc='upper left', fontsize=7.5, ncol=4); aw.grid(alpha=0.25); aw.set_ylabel('Cipher B wave')
idx = [i for i in x if TH(t[a + i]).endswith(':00')]; aw.set_xticks(idx); aw.set_xticklabels([TH(t[a + i]) for i in idx], fontsize=8)
fig.tight_layout(); fig.savefig('/home/user/btc-portfolio-monte-carlo-simulation/mwc-notes/journal/t6_fig1_5m_trade.png', dpi=150)
