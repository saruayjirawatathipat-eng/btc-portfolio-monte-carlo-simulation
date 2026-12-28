import json, urllib.request, ssl, time, sys
ctx = ssl.create_default_context(cafile='/root/.ccr/ca-bundle.crt')
start = int(time.mktime(time.strptime('2026-11-20 00:00', '%Y-%m-%d %H:%M'))) * 1000  # container clock is UTC
end = int(time.mktime(time.strptime('2026-12-28 11:30', '%Y-%m-%d %H:%M'))) * 1000
out = []; t = start
while t < end:
    u = f'https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1m&startTime={t}&limit=1000'
    for k in range(4):
        try:
            d = json.load(urllib.request.urlopen(u, context=ctx, timeout=30)); break
        except Exception as e:
            print('retry', e, file=sys.stderr); time.sleep(2 * (k + 1))
    if not d: break
    out += [[r[0], float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])] for r in d if r[0] < end]
    t = d[-1][0] + 60000
json.dump(out, open('BTC_1m_long.json', 'w'))
print(len(out), time.strftime('%Y-%m-%d %H:%M', time.gmtime(out[0][0] / 1000)), time.strftime('%Y-%m-%d %H:%M', time.gmtime(out[-1][0] / 1000)))
