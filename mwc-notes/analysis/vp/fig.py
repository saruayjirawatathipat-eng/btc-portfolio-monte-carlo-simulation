import json, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
D = '/tmp/claude-0/s/348816040280/scratchpad/vp/'
UP, DN, TX, T2X, GRID = '#257de0', '#f0b429', '#191919', '#666666', '#e6e6e6'
TR = [('T1', 'Trade #1, long 25 Dec 22:30 (Binance spot chart)', {'stop': 49087.9, 'level': 49205, 'entry': 49270, 'TP1': 49400, 'TP3': 49770}),
      ('T2', 'Trade #2, long 27 Dec 22:14 (Bitunix)', {'stop': 49730, 'level': 49751, 'entry': 49799, 'TP': 49953}),
      ('T3', 'Trade #3, short 28 Dec 17:09 (Bitunix)', {'TP': 47770, 'BE': 48125, 'entry': 48272, 'stop': 48420})]
STY = {'entry': ('#191919', '-'), 'stop': ('#d64545', '--'), 'level': ('#7b1fa2', ':'), 'BE': ('#666666', ':')}
TFS = ['1m', '5m', '15m', '1h', '4h']
fig, AX = plt.subplots(3, 5, figsize=(17, 13.5))
for r, (k, title, keys) in enumerate(TR):
    R = json.load(open(D + f'{k}.json')); lo, hi = min(keys.values()), max(keys.values()); pad = (hi - lo) * 0.35
    for c, tf in enumerate(TFS):
        ax = AX[r, c]; P = R[tf]; e = np.array(P['edges']); v = np.array(P['v']); vu = np.array(P['vu']); mid = (e[:-1] + e[1:]) / 2; hgt = (e[1] - e[0]) * 0.86; mx = v.max()
        ax.barh(mid, vu / mx, height=hgt, color=UP, lw=0); ax.barh(mid, (v - vu) / mx, left=vu / mx, height=hgt, color=DN, lw=0)
        for pk, a, b, sz in P['nodes']:
            if b > lo - pad and a < hi + pad: ax.axhspan(a, b, xmin=0.94, xmax=1.0, color='#00b894', alpha=0.55, lw=0)
        ax.set_ylim(lo - pad, hi + pad); ax.set_xlim(0, 1.08); ax.set_xticks([]); ax.grid(axis='y', color=GRID, lw=0.6); ax.tick_params(labelsize=8)
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, p: f'{x:,.0f}'))
        for name, p in keys.items():
            col, ls = STY.get(name, ('#1b8a5a', '--')); ax.axhline(p, color=col, ls=ls, lw=1.3)
            if c == 0: ax.text(1.07, p, f'{name} {p:,.0f}', color=TX, fontsize=8, ha='right', va='bottom', bbox=dict(fc='white', ec='none', alpha=0.8, pad=0.5))
        poc = P['poc']
        if lo - pad <= poc <= hi + pad: ax.axhline(poc, color='#d64545', lw=2.2, alpha=0.55); ax.text(0.98, poc, 'POC', color='#d64545', fontsize=8, ha='right', va='top', fontweight='bold')
        else: ax.text(0.5, 0.985 if poc > hi else 0.015, f"POC {poc:,.0f} {'above ↑' if poc > hi else 'below ↓'}", transform=ax.transAxes, ha='center', va='top' if poc > hi else 'bottom', fontsize=8, color='#d64545', fontweight='bold')
        if r == 0: ax.set_title(tf + ' (last 200 candles)', fontsize=11, color=TX)
        if c == 0: ax.set_ylabel(title, fontsize=10.5, color=TX)
fig.suptitle('VRVP before each entry: volume at each price over the last 200 candles of each timeframe (blue = up candles, yellow = down candles)\n'
             'Green strip on the right = a high-volume node ("mountain"), from edge to edge. Thick red line = POC. My calculation from 1m candles, 120 rows', fontsize=11.5, color=TX)
fig.tight_layout(rect=(0, 0, 1, 0.95)); fig.savefig('/home/user/mwc-notes/journal/vrvp_trades_1_3.png', dpi=110)
