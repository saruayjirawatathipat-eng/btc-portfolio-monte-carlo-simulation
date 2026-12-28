import sys, json, numpy as np, pandas as pd
sys.path.insert(0, '/tmp/claude-0/s/348816040280/scratchpad/wfix'); import w7, w6
d = json.load(open(sys.argv[1]))[:-1]
t = np.array([r[0] for r in d]); o, h, l, c = (np.array([float(r[i]) for r in d]) for i in (1, 2, 3, 4))
ts = lambda i: pd.to_datetime(t[i] + 7*3600000, unit='ms').strftime('%d %b %H:00'); ix = {ts(i): i for i in range(len(t))}
atr = w6.atr14(h, l, c); P = dict(w6.P0); P['maxSeg'] = None
i = ix['23 Dec 22:00']
print('touch-1 candidate rule at 23 Dec 22:00:', l[i] <= l[i-20:i].min(), l[i] <= l[i+1:i+3].min())
for T in ('25 Dec 20:00', '25 Dec 21:00', '25 Dec 22:00'):
    why = []; r = w7.evaluate(-1, i, ix[T], o, h, l, c, atr, P, why)
    print(f'\nnow = {T}:', 'FOUND' if r else 'none')
    for j, v, w in why: print(f'   point-2 try {ts(j)} {v:.0f}: {w}')
    if r: print('   touches:', ', '.join(f'{ts(q[0])} {q[1]:.0f}' for q in r['tests']), f"| sA {r['sA']:.1f} sB {r['sB']:.1f} w1 {r['w1']:.0f} maxGap {r['maxGap']}")
