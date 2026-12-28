# Charts for the full MWC backtest: equity curve + real trades of each setup (2 winners, 2 losers).
import sys, pickle, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
sys.path.insert(0, '/home/user/mwc-notes/backtest/full'); sys.path.insert(0, '/home/user/mwc-notes/backtest/full/v5'); import mwc_full_bt as M, mwc_bt_v5 as V
OUT = '/home/user/mwc-notes/backtest/full/v5/'
cands = pickle.load(open(OUT + 'candidates.pkl', 'rb'))

# ---------- equity curve at three fee levels ----------
fig, ax = plt.subplots(figsize=(12, 5.2))
scen = [('No fees', '#1a8f3c', dict(taker=0, maker=0)), ('Playbook fees: 0.05% market, 0.02% limit', '#d62728', {})]
for lab, col, kw in scen:
    tk = V.portfolio(cands, **kw); df = pd.DataFrame(tk).sort_values('t_exit')
    x = pd.to_datetime(np.r_[df.t_dec.min(), df.t_exit.values], unit='ms'); y = 100_000 + np.r_[0, df.pnl.cumsum().values]
    ax.step(x, y / 1000, where='post', color=col, lw=2)
    ax.text(x[-1] + pd.Timedelta(days=3), y[-1] / 1000, f'{lab}\n${y[-1]:,.0f}', color=col, fontsize=10, va='center')
ax.axhline(100, color='#999', lw=1, ls='--')
ax.set_ylabel('Portfolio ($ thousands)'); ax.set_xlim(pd.Timestamp('2025-12-20'), pd.Timestamp('2027-04-10'))
for s in ('top', 'right'): ax.spines[s].set_visible(False)
ax.grid(alpha=.25)
ax.set_title('MWC playbook backtest: $100,000, BTC + ETH perps, 23 Dec 2025 \u2013 22 Dec 2026 (19 trades, 4h/1h zone → 15m setup → 5m entry, 1% risk)', fontsize=12, loc='left')
fig.tight_layout(); fig.savefig(OUT + 'equity_curve.png', dpi=150); plt.close(fig)

# ---------- trade panels ----------
tk = V.portfolio(cands); T = pd.DataFrame(tk)
cache = {}
def getD(sym, tf):
    if (sym, tf) not in cache: cache[(sym, tf)] = M.prep(sym, tf)
    return cache[(sym, tf)]
def candles(ax, D, a, b):
    o, h, l, c = D['o'], D['h'], D['l'], D['c']
    for i in range(a, b):
        col = '#222' if c[i] < o[i] else '#fff'
        ax.vlines(i, l[i], h[i], color='#222', lw=.7)
        ax.add_patch(Rectangle((i - .35, min(o[i], c[i])), .7, max(abs(c[i] - o[i]), 1e-9), facecolor=col, edgecolor='#222', lw=.5))
def panel(axp, axr, tr):
    D = getD(tr['sym'], tr['tf']); j, jx = tr['j'], tr['jx']; N = len(D['c'])
    if tr['setup'] == 'B wedge':
        a = max(0, tr['wedge']['x1'] - 8)
    elif tr['setup'] == 'A deviation':
        a = int(max(0, max(j - 150, min(tr['piv5'] - 10, j - 60))))
    else:
        a = max(0, j - 70)
    b = min(N, max(jx + 12, j + 25)); b = min(b, a + 260)
    candles(axp, D, a, b); xs = np.arange(a, b)
    z = tr.get('zone')
    if isinstance(z, tuple):
        axp.axhspan(z[0], z[1], color='#8a8a8a', alpha=0.25, lw=0, zorder=0)
        nm = sorted(set(x.replace(' swing', '') for x in z[3]))
        axp.text(a + 1, (z[0] + z[1]) / 2, ' 4h/1h zone: ' + ', '.join(nm[:4]) + (' ...' if len(nm) > 4 else ''), fontsize=7.5, color='#333', va='center', clip_on=True)
    axp.plot(xs, D['e50'][a:b], color='#e07b00', lw=1.4, label='50 EMA'); axp.plot(xs, D['e200'][a:b], color='#1f5fbf', lw=1.4, label='200 EMA')
    d = -1 if tr['side'] == 'short' else 1
    dots = D['red'] if d == -1 else D['green']
    for i in range(a, b):
        if dots[i]: axp.plot(i, D['h'][i] * 1.0008 if d == -1 else D['l'][i] * 0.9992, 'o', color='#d62728' if d == -1 else '#1a8f3c', ms=4)
    if tr['level'] is not None:
        axp.hlines(tr['level'], max(a, tr['piv5']), j, color='#555', ls='--', lw=1.3)
        axp.text(max(a, tr['piv5']), tr['level'], f" {tr['level_tf']} level", fontsize=8, color='#555', va='bottom' if d == -1 else 'top')
    if tr['setup'] == 'B wedge':
        w = tr['wedge']; e = min(b - 1, (w['sig'] or j) + 3)
        x1 = np.arange(w['x1'], e); x2 = np.arange(w['x2'], e)
        axp.plot(x1, w['y1'] + w['sA'] * (x1 - w['x1']), color='#7b2cbf', lw=1.6)
        axp.plot(x2, w['y2'] + w['sB'] * (x2 - w['x2']), color='#7b2cbf', lw=1.6)
        for k, (bx, by, ln, _f) in enumerate(w['tests']):
            axp.text(bx, by, str(k + 1), fontsize=8, color='white', weight='bold', ha='center', va='center',
                     bbox=dict(boxstyle='round,pad=.2', fc='#7b2cbf', ec='none'))
    axp.plot(j, tr['en'], 'v' if d == -1 else '^', color='k', ms=10, zorder=5)
    axp.hlines(tr['sl'], j, jx, color='#d62728', ls=':', lw=1.4)
    for q, (k, px) in enumerate(zip(tr['tg_kind'], tr['targets'])):
        if k == 'p': axp.hlines(px, j, jx, color='#1a8f3c', ls='--', lw=1)
    for (fj, fpx, part, why) in tr['fills'][1:]:
        col = '#1a8f3c' if why.startswith('TP') else ('#d62728' if d * (fpx - tr['en']) < 0 else '#666')
        axp.plot(fj, fpx, 'o', color=col, ms=7, mec='k', zorder=6)
        axp.text(fj + 1, fpx, why.replace('invalidated: ', 'out: '), fontsize=8, color=col, va='center')
    lo = min(D['l'][a:b].min(), tr['sl'] if d == 1 else 1e18); hi = max(D['h'][a:b].max(), tr['sl'] if d == -1 else -1)
    pad = (hi - lo) * .06; axp.set_ylim(lo - pad, hi + pad); axp.set_xlim(a - 1, b)
    t0 = pd.to_datetime(D['t'][j], unit='ms')
    sig = ' + '.join(n for n, v in (('divergence', tr['div']), ('red dot' if d == -1 else 'green dot', tr['dot']), ('RSI line break', tr['rsibrk']), ('structure shift', tr['shift'])) if v)
    axp.set_title(f"{tr['sym'][:3]} {tr['tf']} {tr['side']}, {t0:%d %b %Y %H:%M} UTC \u2192 {tr['pnl']/tr['risk_usd']:+.2f}R net ({tr['exit']})\n"
                  f"entry {tr['en']:,.2f}, stop {tr['sl']:,.2f} ({tr['stop_pct']:.2f}%), signals: {sig}", fontsize=9, loc='left')
    axp.set_xticks([]); axp.tick_params(labelsize=7)
    axr.plot(xs, D['r'][a:b], color='#7b2cbf', lw=1); axr.axhline(70, color='#aaa', lw=.6, ls='--'); axr.axhline(30, color='#aaa', lw=.6, ls='--')
    axr.axvline(j, color='k', lw=.6, ls=':'); axr.set_ylim(10, 95); axr.set_xlim(a - 1, b); axr.set_xticks([]); axr.tick_params(labelsize=7)
    axr.set_ylabel('RSI', fontsize=7)

rng = np.random.RandomState(4)
import sys as _s
mode = _s.argv[1] if len(_s.argv) > 1 else 'report'
T['Rn'] = T.pnl / T.risk_usd
for setup, fn in (('A deviation', 'trades_A_deviation.png'), ('B wedge', 'trades_B_wedge.png'), ('C mean reversion', 'trades_C_mean_reversion.png')):
    S = T[T.setup == setup]
    if mode == 'random':
        picks = list(S.iloc[rng.choice(len(S), min(4, len(S)), replace=False)].to_dict('records')); fn = 'check_' + fn; head = '4 random trades'
    elif len(S) <= 12:
        picks = list(S.to_dict('records')); head = f'all {len(S)} trades'
    else:
        win = S.sort_values('Rn', ascending=False).head(2); los = S[S.R < -0.9]
        if len(los) >= 2: los = los.iloc[rng.choice(len(los), 2, replace=False)]; lh = '2 random full losses'
        else: los = S.sort_values('Rn').head(2); lh = '2 worst losses'
        picks = list(win.to_dict('records')) + list(los.to_dict('records')); head = 'top: 2 best, bottom: ' + lh
    H = 5.6 * ((len(picks) + 1) // 2); fig = plt.figure(figsize=(18, H)); og = fig.add_gridspec((len(picks) + 1) // 2, 2, hspace=.22, wspace=.08, top=1 - 0.75 / H, bottom=0.45 / H)
    for k, tr in enumerate(picks):
        ig = og[k // 2, k % 2].subgridspec(2, 1, height_ratios=[3, 1], hspace=.04)
        panel(fig.add_subplot(ig[0]), fig.add_subplot(ig[1]), tr)
    fig.suptitle(f"Setup {setup}: real trades that pass every playbook rule ({head}).  "
                 f"{len(S)} trades, win rate {(S.pnl > 0).mean()*100:.0f}%, {S.Rn.mean():+.2f}R net per trade",
                 fontsize=12, x=.01, ha='left', y=.995)
    fig.text(.01, .003, 'Black triangle = entry. Red dotted = stop. Green dashed = level targets. Orange = 50 EMA, blue = 200 EMA. '
             'Small dots = Cipher B signals. Circles = exits. Grey band = the 4h/1h zone.', fontsize=9, color='#555')
    fig.savefig(OUT + fn, dpi=110, bbox_inches='tight'); plt.close(fig)
print('done')
