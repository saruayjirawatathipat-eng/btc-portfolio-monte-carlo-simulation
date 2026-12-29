# Higher-timeframe trend at each ZEC entry (trades #4 and #5), same method as ../htf/htf.py, on Bitunix candles.
# Run from the folder holding ZEC_15m.json, ZEC_1h.json and ZEC_4h.json (made by fetch.py).
import json, time, numpy as np, sys
sys.path.insert(0, '/home/user/mwc-notes/backtest'); sys.path.insert(0, '/home/user/mwc-notes/backtest/full'); import mwc_full_bt as V1
TH = lambda x: time.strftime('%d %H:%M', time.gmtime(x / 1000 + 7 * 3600))
u = lambda s: int(time.mktime(time.strptime('2026-12-29 ' + s, '%Y-%m-%d %H:%M'))) * 1000  # UTC; the container clock is UTC
TF = {'15m': 900000, '1h': 3600000, '4h': 14400000}
for name, E, side in (('#4 long', u('12:30'), 1), ('#5 short', u('13:10'), -1)):
    print('\n==', name, 'entry', TH(E))
    for tf, m in TF.items():
        d = [r for r in json.load(open(f'ZEC_{tf}.json')) if r[0] + m <= E]; t = np.array([r[0] for r in d]); o, h, l, c = (np.array([r[i] for r in d]) for i in (1, 2, 3, 4))
        e50, e200 = V1.ema(c, 50), V1.ema(c, 200); red, green = V1.cipher_b(h, l, c); rs = V1.rsi(c)
        ph, pl = V1.pivots(h, l, 3); ph = [i for i in ph if i + 3 < len(c)]; pl = [i for i in pl if i + 3 < len(c)]
        H2, L2 = [h[i] for i in ph[-2:]], [l[i] for i in pl[-2:]]
        st = 'HH+HL up' if H2[1] > H2[0] and L2[1] > L2[0] else 'LH+LL down' if H2[1] < H2[0] and L2[1] < L2[0] else ('HH+LL wide' if H2[1] > H2[0] else 'LH+HL squeeze')
        ri = [i for i in range(len(c)) if red[i]]; gi = [i for i in range(len(c)) if green[i]]; last = max([(i, 'red') for i in ri[-1:]] + [(i, 'green') for i in gi[-1:]])
        px = c[-1]; liq = sorted([h[i] for i in ph if h[i] > px and h[i] >= h[i:].max()])[:3] if side == 1 else sorted([l[i] for i in pl if l[i] < px and l[i] <= l[i:].min()], reverse=True)[:3]
        print(f'  {tf}: close {c[-1]:.2f} e50 {e50[-1]:.2f} ({(e50[-1]-e50[-11])/e50[-11]*100:+.2f}%/10) e200 {e200[-1]:.2f} rsi {rs[-1]:.0f} | {st} highs {H2[0]:.2f}->{H2[1]:.2f} lows {L2[0]:.2f}->{L2[1]:.2f} | last dot {last[1]} {TH(t[last[0]])} | untaken swings beyond: {[round(float(x), 2) for x in liq]}')
