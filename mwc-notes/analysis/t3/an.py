import sys, json, numpy as np, pandas as pd
sys.path.insert(0, '/home/user/mwc-notes/backtest'); sys.path.insert(0, '/home/user/mwc-notes/backtest/full')
import mwc_full_bt as V1
def load(tf):
    d = json.load(open(f'/tmp/claude-0/s/348816040280/scratchpad/t3/BTC_{tf}.json'))
    a = np.array([[float(x) for x in r[:6]] for r in d]); return {k: a[:, i] for i, k in enumerate('tohlcv')}
TH = lambda ms: (pd.to_datetime(ms, unit='ms') + pd.Timedelta(hours=7)).strftime('%d %b %H:%M')
ENTRY_T = pd.Timestamp('2026-12-28 10:09').value // 10**6   # 22:14 TH = 15:14 UTC, open of the entry candle
def wave(h, l, c):
    ap = (h + l + c) / 3; esa = V1.ema(ap, 9); de = V1.ema(np.abs(ap - esa), 9)
    ci = (ap - esa) / (0.015 * np.where(de == 0, 1e-12, de)); wt1 = V1.ema(ci, 12); wt2 = pd.Series(wt1).rolling(4).mean().values
    return wt1, wt2
for tf, ms in (('1m', 60000), ('5m', 300000), ('15m', 900000), ('1h', 3600000), ('4h', 14400000)):
    D = load(tf); o, h, l, c, t = D['o'], D['h'], D['l'], D['c'], D['t']
    j = int(np.searchsorted(t + ms, ENTRY_T, 'right')) - 1           # last CLOSED candle at entry
    e50, e200, r = V1.ema(c, 50), V1.ema(c, 200), V1.rsi(c); red, green = V1.cipher_b(h, l, c); w1, w2 = wave(h, l, c)
    lr = np.where(red[:j + 1])[0]; lg = np.where(green[:j + 1])[0]
    print(f"{tf:3s} last closed {TH(t[j])} C {c[j]:.1f} | e50 {e50[j]:.1f} e200 {e200[j]:.1f} | RSI {r[j]:.1f} | wave {w1[j]:.0f}/{w2[j]:.0f} | last red {TH(t[lr[-1]]) if len(lr) else '-'} ({w2[lr[-1]]:.0f}) | last green {TH(t[lg[-1]]) if len(lg) else '-'} ({w2[lg[-1]]:.0f})")
# 1m detail 21:35 - 22:35 TH
D = load('1m'); o, h, l, c, t = D['o'], D['h'], D['l'], D['c'], D['t']
e50, e200, r = V1.ema(c, 50), V1.ema(c, 200), V1.rsi(c); red, green = V1.cipher_b(h, l, c); w1, w2 = wave(h, l, c)
a = int(np.searchsorted(t, pd.Timestamp('2026-12-28 09:20').value // 10**6)); b = int(np.searchsorted(t, pd.Timestamp('2026-12-28 11:21').value // 10**6))
for j in range(a, min(b, len(t))):
    print(f"  {TH(t[j])[7:]} O {o[j]:.1f} H {h[j]:.1f} L {l[j]:.1f} C {c[j]:.1f} | e50 {e50[j]:.0f} e200 {e200[j]:.0f} | RSI {r[j]:5.1f} | wt {w1[j]:4.0f}/{w2[j]:4.0f}{' RED' if red[j] else ''}{' GREEN' if green[j] else ''}")
