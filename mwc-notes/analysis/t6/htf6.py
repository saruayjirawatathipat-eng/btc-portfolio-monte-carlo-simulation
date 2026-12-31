import sys, json, ssl, urllib.request, calendar, time, numpy as np
sys.path.insert(0, '/home/user/mwc-notes/backtest'); sys.path.insert(0, '/home/user/mwc-notes/backtest/full'); import mwc_full_bt as V1
ctx = ssl.create_default_context(cafile='/root/.ccr/ca-bundle.crt')
ms = lambda s: (calendar.timegm(time.strptime(s, '%Y-%m-%d %H:%M')) - 7 * 3600) * 1000
TH = lambda t: time.strftime('%d %H:%M', time.gmtime(t / 1000 + 7 * 3600))
def kl(tf, end):
    u = f'https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval={tf}&endTime={end - 1}&limit=1000'
    d = json.load(urllib.request.urlopen(u, context=ctx, timeout=30)); m = {'5m': 5, '15m': 15, '1h': 60, '4h': 240}[tf] * 60000
    d = [r for r in d if r[0] + m <= end]
    return [np.array([float(r[i]) for r in d]) for i in (0, 1, 2, 3, 4)]
E = ms('2026-12-31 20:55'); side = -1; entry, stop = 50896.72, 51077.03; R = stop - entry
for tf in ('5m', '15m', '1h', '4h'):
    t, o, h, l, c = kl(tf, E); e50, e200 = V1.ema(c, 50), V1.ema(c, 200); red, green = V1.cipher_b(h, l, c); rs = V1.rsi(c)
    ph, pl = V1.pivots(h, l, 3); ph = [i for i in ph if i + 3 < len(c)]; pl = [i for i in pl if i + 3 < len(c)]
    H2, L2 = [h[i] for i in ph[-2:]], [l[i] for i in pl[-2:]]
    st = 'HH+HL up' if H2[1] > H2[0] and L2[1] > L2[0] else 'LH+LL down' if H2[1] < H2[0] and L2[1] < L2[0] else ('HH+LL wide' if H2[1] > H2[0] else 'LH+HL squeeze')
    ri = [i for i in range(len(c)) if red[i]]; gi = [i for i in range(len(c)) if green[i]]
    dots = sorted([(i, 'red') for i in ri[-3:]] + [(i, 'green') for i in gi[-3:]])[-4:]
    px = c[-1]; liq = sorted([l[i] for i in pl if l[i] < px and l[i] <= l[i:].min()], reverse=True)[:3]
    lvl = sorted([x for x in (e50[-1], e200[-1]) if entry - R <= x < entry], reverse=True)
    print(f'{tf}: close {c[-1]:,.2f} e50 {e50[-1]:,.2f} ({(e50[-1]-e50[-11])/e50[-11]*100:+.2f}%/10) e200 {e200[-1]:,.2f} rsi {rs[-1]:.1f} | {st} highs {H2[0]:,.0f}->{H2[1]:,.0f} ({TH(t[ph[-1]])}) lows {L2[0]:,.0f}->{L2[1]:,.0f} ({TH(t[pl[-1]])}) | dots {[(d, TH(t[i]), len(c)-1-i) for i, d in dots]} | untaken lows below: {[f"{x:,.0f} ({(entry-x)/R:.2f}R)" for x in liq]} | EMA within 1R below: {[f"{x:,.0f}" for x in lvl]}')
