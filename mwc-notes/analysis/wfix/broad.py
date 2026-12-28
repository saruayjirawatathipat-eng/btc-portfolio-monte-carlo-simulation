import sys, time, pickle, numpy as np, pandas as pd
sys.path.insert(0, '/tmp/claude-0/s/348816040280/scratchpad/wfix'); import w7, w6
from multiprocessing import Pool
m = np.load('/home/user/btc-backtest/data/btc_1m.npz')
df = pd.DataFrame({k: m[k] for k in 'ohlc'}, index=pd.to_datetime(m['t'], unit='ms'))
def bars(rule, days):
    x = df[df.index >= df.index[-1] - pd.Timedelta(days=days)].resample(rule).agg({'o': 'first', 'h': 'max', 'l': 'min', 'c': 'last'}).dropna()
    return x
VAR = {'old': (False, 0.5, 20), 'A_p2': (True, 0.5, 20), 'B_p2_nogap': (True, None, 20), 'C_p2_nogap_look10': (True, None, 10)}
TF = {'1h': ('1h', 730), '15m': ('15min', 120), '5m': ('5min', 40)}
def job(args):
    tf, var = args; x = bars(*TF[tf]); new, seg, look = VAR[var]
    P = dict(w6.P0); P['maxSeg'] = seg; P['look'] = look
    t0 = time.time(); out, found = w7.run(x.o.values, x.h.values, x.l.values, x.c.values, P, new=new)
    keep = [dict(fam=w['fam'], u=w['u'], x1=w['x1'], y1=w['y1'], sA=w['sA'], x2=w['x2'], y2=w['y2'], sB=w['sB'], tests=[tuple(q) for q in w['tests']],
                 found=w['found'], end=w['end'], sig='sig' in w, ntry=w.get('ntry', 1)) for w in found]
    return tf, var, out, keep, time.time() - t0
if __name__ == '__main__':
    jobs = [(tf, v) for tf in TF for v in VAR]
    with Pool(4) as p: res = p.map(job, jobs)
    R = {}
    for tf, var, out, keep, dt in res: R[(tf, var)] = (out, keep); print(f'{tf:4s} {var:20s} {out}  ({dt:.0f}s)', flush=True)
    pickle.dump(R, open('/tmp/claude-0/s/348816040280/scratchpad/wfix/broad.pkl', 'wb'))
