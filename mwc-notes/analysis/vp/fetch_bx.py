import json, urllib.request, ssl, time, sys, calendar
ctx = ssl.create_default_context(cafile='/root/.ccr/ca-bundle.crt')
u0 = lambda s: calendar.timegm(time.strptime(s, '%Y-%m-%d %H:%M')) * 1000
start, end = u0('2026-11-24 00:00'), u0('2026-12-28 11:30'); M = 60000
out = {}; t = start; n = 0
while t < end:
    t2 = min(t + 200 * M, end)
    u = f'https://fapi.bitunix.com/api/v1/futures/market/kline?symbol=BTCUSDT&interval=1m&limit=200&startTime={t}&endTime={t2}'
    for k in range(5):
        try:
            d = json.load(urllib.request.urlopen(u, context=ctx, timeout=30))['data']; break
        except Exception as e:
            print('retry', e, file=sys.stderr); time.sleep(2 * (k + 1))
    for r in d:
        tt = int(r['time'])
        if t <= tt < t2: out[tt] = [tt, float(r['open']), float(r['high']), float(r['low']), float(r['close']), float(r['baseVol'])]
    t = t2; n += 1; time.sleep(0.12)
rows = [out[k] for k in sorted(out)]
json.dump(rows, open('BX_1m_long.json', 'w'))
exp = (end - start) // M
print(n, 'calls', len(rows), 'bars of', exp, '| first', time.strftime('%m-%d %H:%M', time.gmtime(rows[0][0] / 1000)), 'last', time.strftime('%m-%d %H:%M', time.gmtime(rows[-1][0] / 1000)))
gaps = [(rows[i][0], rows[i + 1][0]) for i in range(len(rows) - 1) if rows[i + 1][0] - rows[i][0] > M]
print('gaps', len(gaps), [(time.strftime('%m-%d %H:%M', time.gmtime(a / 1000)), (b - a) // M) for a, b in gaps[:10]])
