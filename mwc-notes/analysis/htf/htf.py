import sys, json, ssl, urllib.request, calendar, time, numpy as np
sys.path.insert(0, '/home/user/mwc-notes/backtest'); sys.path.insert(0, '/home/user/mwc-notes/backtest/full'); import mwc_full_bt as V1
ctx = ssl.create_default_context(cafile='/root/.ccr/ca-bundle.crt')
ms = lambda s: (calendar.timegm(time.strptime(s, '%Y-%m-%d %H:%M')) - 7 * 3600) * 1000
TH = lambda t: time.strftime('%d %b %H:%M', time.gmtime(t / 1000 + 7 * 3600))
def kl(tf, end):
    u = f'https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval={tf}&endTime={end - 1}&limit=1000'
    d = json.load(urllib.request.urlopen(u, context=ctx, timeout=30)); TFm = {'15m': 15, '1h': 60, '4h': 240}[tf] * 60000
    d = [r for r in d if r[0] + TFm <= end]  # closed candles only
    return [np.array([float(r[i]) for r in d]) for i in (0, 1, 2, 3, 4)]
TR = [('#1 long', '2026-12-25 22:30', 1), ('#2 long', '2026-12-27 22:14', 1), ('#3 short', '2026-12-28 17:09', -1)]
for name, ent, side in TR:
    E = ms(ent); print(f'\n== Trade {name} at {ent}')
    for tf in ('15m', '1h', '4h'):
        t, o, h, l, c = kl(tf, E); e50, e200 = V1.ema(c, 50), V1.ema(c, 200); red, green = V1.cipher_b(h, l, c)
        ph, pl = V1.pivots(h, l, 3); ph = [i for i in ph if i + 3 < len(c)]; pl = [i for i in pl if i + 3 < len(c)]
        H2, L2 = [h[i] for i in ph[-2:]], [l[i] for i in pl[-2:]]
        st = 'HH+HL (up)' if H2[1] > H2[0] and L2[1] > L2[0] else 'LH+LL (down)' if H2[1] < H2[0] and L2[1] < L2[0] else ('HH+LL (wide)' if H2[1] > H2[0] else 'LH+HL (squeeze)')
        slope = (e50[-1] - e50[-11]) / e50[-11] * 100
        ri, gi = [i for i in range(len(c)) if red[i]], [i for i in range(len(c)) if green[i]]
        last = max([(i, 'red') for i in ri[-1:]] + [(i, 'green') for i in gi[-1:]])
        # nearest untaken swing in the trade direction (liquidity) beyond entry
        px = c[-1]
        if side == 1: liq = sorted([h[i] for i in ph if h[i] > px and h[i] >= h[i:].max()])[:2]
        else: liq = sorted([l[i] for i in pl if l[i] < px and l[i] <= l[i:].min()], reverse=True)[:2]
        print(f'  {tf}: close {c[-1]:,.0f} | EMA50 {e50[-1]:,.0f} ({slope:+.2f}%/10 bars) EMA200 {e200[-1]:,.0f} | swings {st} highs {H2[0]:,.0f}->{H2[1]:,.0f} lows {L2[0]:,.0f}->{L2[1]:,.0f} | last dot {last[1]} {TH(t[last[0]])} ({len(c)-1-last[0]} bars ago) | untaken swing {"highs" if side==1 else "lows"} beyond: {", ".join(f"{x:,.0f}" for x in liq)}')
