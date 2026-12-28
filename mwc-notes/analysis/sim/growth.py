import numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
START, RISK, RR, PER_M, MONTHS, RUNS = 1000.0, 0.01, 2.0, 20, 12, 10000
N = PER_M * MONTHS; rng = np.random.default_rng(7)
COL = {0.1: '#257de0', 0.2: '#f47230', 0.3: '#00b894'}; TXT, TXT2, GRID = '#191919', '#666666', '#e6e6e6'
res = {}
for E in (0.1, 0.2, 0.3):
    p = (1 + E) / (1 + RR)                                    # win rate that gives E at 2:1
    win = rng.random((RUNS, N)) < p
    step = np.where(win, 1 + RISK * RR, 1 - RISK)             # risk 1% of the current balance each trade
    bal = START * np.cumprod(step, axis=1); bal = np.hstack([np.full((RUNS, 1), START), bal])
    dd = (bal / np.maximum.accumulate(bal, axis=1) - 1).min(axis=1)
    m = lambda k: bal[:, k * PER_M]
    res[E] = dict(p=p, bal=bal, dd=dd, avg=START * (1 + E * RISK) ** N,
                  rows={k: (np.percentile(m(k), 10), np.median(m(k)), np.percentile(m(k), 90)) for k in (3, 6, 12)},
                  below=np.mean(m(12) < START), dd_med=np.median(dd), dd_bad=np.percentile(dd, 10))
    r = res[E]; print(f"{E}R win {p:.1%} | " + ' | '.join(f"m{k}: {a:,.0f} / {b:,.0f} / {c:,.0f}" for k, (a, b, c) in r['rows'].items())
          + f" | below start at 12m {r['below']:.1%} | worst dip median {r['dd_med']:.1%}, bad 10% {r['dd_bad']:.1%} | no-luck {r['avg']:,.0f}")
fig, axs = plt.subplots(1, 3, figsize=(12, 4.6), sharey=True)
x = np.arange(0, MONTHS + 1)
for ax, E in zip(axs, (0.1, 0.2, 0.3)):
    r = res[E]; b = r['bal'][:, ::PER_M]; lo, md, hi = (np.percentile(b, q, axis=0) for q in (10, 50, 90))
    ax.fill_between(x, lo, hi, color=COL[E], alpha=0.18, lw=0)
    ax.plot(x, md, color=COL[E], lw=2, marker='o', ms=3.5)
    ax.axhline(START, color=TXT2, lw=0.8, ls=(0, (3, 3)))
    for y, lab, w, va, dy in ((hi[-1], f'Good luck  ${hi[-1]:,.0f}', 'normal', 'bottom', 3), (md[-1], f'Middle  ${md[-1]:,.0f}', 'bold', 'bottom', 4), (lo[-1], f'Bad luck  ${lo[-1]:,.0f}', 'normal', 'top', -3)):
        ax.annotate(lab, (12, y), xytext=(-4, dy), textcoords='offset points', ha='right', va=va, fontsize=9, color=TXT, fontweight=w)
    ax.set_title(f'+{E}R a trade  (win {r["p"]:.0%} of 2:1 trades)', fontsize=11, color=TXT, loc='left')
    ax.set_xticks(range(0, 13, 3)); ax.set_xlim(0, 12.2); ax.set_ylim(800, 2900); ax.grid(axis='y', color=GRID, lw=0.8); ax.set_axisbelow(True)
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    for s in ('left', 'bottom'): ax.spines[s].set_color('#bdbdbd')
    ax.tick_params(colors=TXT2, labelsize=9); ax.set_xlabel('Months', color=TXT2, fontsize=9)
axs[0].yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f'${v:,.0f}'))
fig.suptitle('Simulated growth of $1,000: risk 1% of the balance per trade, 20 trades a month, 2:1 trades', x=0.01, ha='left', fontsize=12.5, color=TXT, fontweight='bold')
fig.text(0.01, 0.895, 'Simulated, 10,000 runs per panel. Line = middle run; band = 80% of runs (bad luck to good luck); dashed = the $1,000 start. R is after fees.', fontsize=9, color=TXT2)
fig.tight_layout(rect=(0, 0, 1, 0.9)); fig.savefig('/home/user/mwc-notes/account_growth_sim.png', dpi=200, facecolor='white'); print('saved')
