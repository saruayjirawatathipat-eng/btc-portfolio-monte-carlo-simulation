import sys, pickle, random, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, '/tmp/claude-0/s/348816040280/scratchpad/wfix'); from broad import bars, TF
R = pickle.load(open('/tmp/claude-0/s/348816040280/scratchpad/wfix/broad.pkl', 'rb'))
key = lambda w: (w['found'], w['x1'])
step = [('G_gap0.6_entered', 'D_gap0.6', 'point-1 entered'), ('E_gap0.6_since', 'D_gap0.6', 'point-1 since entry'), ('D_gap0.6', 'A_p2', 'gap 0.6'), ('A_p2', 'old', 'point-2 fix'), ('B_p2_nogap', 'A_p2', 'no max gap'), ('C_p2_nogap_look10', 'B_p2_nogap', 'point-1 window 10')]
which = sys.argv[1]; per = int(sys.argv[2]); random.seed(7)
new, base, lab = [s for s in step if s[2] == which][0]
items = []
for tf in TF:
    have = {key(w) for w in R[(tf, base)][1]}
    add = [w for w in R[(tf, new)][1] if key(w) not in have]
    print(tf, which, 'added', len(add))
    items += [(tf, w) for w in random.sample(add, min(per, len(add)))]
cache = {tf: bars(*TF[tf]) for tf in TF}
n = len(items); cols = 3; rows = (n + cols - 1) // cols
fig, axs = plt.subplots(rows, cols, figsize=(cols * 6, rows * 3.6)); axs = np.array(axs).reshape(-1)
for ax, (tf, w) in zip(axs, items):
    x = cache[tf]; o, h, l, c = x.o.values, x.h.values, x.l.values, x.c.values
    a, b = max(0, w['x1'] - 12), min(len(c) - 1, w['end'] + 8); idx = np.arange(a, b + 1)
    for j in idx:
        col = '#26a69a' if c[j] >= o[j] else '#ef5350'
        ax.plot([j, j], [l[j], h[j]], color=col, lw=0.7); ax.add_patch(plt.Rectangle((j - 0.35, min(o[j], c[j])), 0.7, abs(c[j] - o[j]) or 1e-9, color=col))
    e = w['found']
    ax.plot([w['x1'], e], [w['y1'], w['y1'] + w['sA'] * (e - w['x1'])], color='purple', lw=1.3)
    ax.plot([w['x2'], e], [w['y2'], w['y2'] + w['sB'] * (e - w['x2'])], color='purple', lw=1.3)
    for q, tt in enumerate(w['tests']): ax.annotate(str(q + 1), (tt[0], tt[1]), color='blue', fontsize=9, fontweight='bold', ha='center', va='bottom' if (tt[2] == 1) == (w['u'] == 1) else 'top')
    ax.axvline(w['end'], color='k' if w['sig'] else 'grey', ls=':', lw=1)
    ax.set_title(f"{tf} {'rising' if w['fam'] == -1 else 'falling'} {x.index[w['x1']]:%Y-%m-%d %H:%M} {'BREAK' if w['sig'] else 'removed'}", fontsize=9)
    ax.tick_params(labelsize=7); ax.set_xticks([])
for ax in axs[n:]: ax.axis('off')
fig.suptitle(f'Wedges added by: {which}', fontsize=12); fig.tight_layout()
out = f"/tmp/claude-0/s/348816040280/scratchpad/wfix/grid_{which.replace(' ', '_')}.png"; fig.savefig(out, dpi=70); print(out)
