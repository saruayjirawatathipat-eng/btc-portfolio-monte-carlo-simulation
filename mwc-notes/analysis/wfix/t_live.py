import sys, json, numpy as np, pandas as pd
sys.path.insert(0, '/tmp/claude-0/s/348816040280/scratchpad/wfix'); import w7, w6
d = json.load(open(sys.argv[1]))[:-1]
t = np.array([r[0] for r in d]); o, h, l, c = (np.array([float(r[i]) for r in d]) for i in (1, 2, 3, 4))
ts = lambda i: pd.to_datetime(t[i] + 7*3600000, unit='ms').strftime('%d %b %H:00')
P = dict(w6.P0)
for name, new, seg in (('old', False, 0.5), ('p2 fix only', True, 0.5), ('p2 fix + no max gap', True, None)):
    P['maxSeg'] = seg
    out, found = w7.run(o, h, l, c, P, new=new)
    print(f'== {name}: {out}')
    for w in found:
        if t[w['x1']] < t[-1] - 6*86400000: continue
        print('  ', 'rising' if w['fam'] == -1 else 'falling', '| touches:', ', '.join(f'{ts(q[0])} {q[1]:.0f}' for q in w['tests']),
              '| ends', ts(w['end']), 'BREAK' if 'sig' in w else 'removed', f"| slopes A {w['sA']:.1f} B {w['sB']:.1f} | w1 {w['w1']:.0f}")
