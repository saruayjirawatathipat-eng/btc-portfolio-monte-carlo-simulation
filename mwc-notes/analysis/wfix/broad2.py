import sys, time, pickle, numpy as np
sys.path.insert(0, '/tmp/claude-0/s/348816040280/scratchpad/wfix'); import w7, w6
from broad import bars, TF
from multiprocessing import Pool
VAR = {'G_gap0.6_entered': (0.6, 'entered')}
def job(args):
    tf, var = args; x = bars(*TF[tf]); seg, p1 = VAR[var]; P = dict(w6.P0); P['maxSeg'] = seg; P['p1'] = p1
    out, found = w7.run2(x.o.values, x.h.values, x.l.values, x.c.values, P)
    keep = [dict(fam=w['fam'], u=w['u'], x1=w['x1'], y1=w['y1'], sA=w['sA'], x2=w['x2'], y2=w['y2'], sB=w['sB'], tests=[tuple(q) for q in w['tests']], found=w['found'], end=w['end'], sig='sig' in w) for w in found]
    return tf, var, out, keep
if __name__ == '__main__':
    with Pool(4) as p: res = p.map(job, [(tf, v) for tf in TF for v in VAR])
    R = pickle.load(open('/tmp/claude-0/s/348816040280/scratchpad/wfix/broad.pkl', 'rb'))
    for tf, var, out, keep in res: R[(tf, var)] = (out, keep); print(f'{tf:4s} {var:16s} {out}')
    pickle.dump(R, open('/tmp/claude-0/s/348816040280/scratchpad/wfix/broad.pkl', 'wb'))
