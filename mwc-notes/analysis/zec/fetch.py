import json, urllib.request, ssl, time, sys
ctx = ssl.create_default_context(cafile='/root/.ccr/ca-bundle.crt')
MS = {'1m': 60000, '5m': 300000, '15m': 900000, '1h': 3600000, '4h': 14400000}
def get(sym, tf, start, end):
    out = {}; t = start; step = MS[tf]
    while t < end:
        t2 = min(t + 200 * step, end)
        u = f'https://fapi.bitunix.com/api/v1/futures/market/kline?symbol={sym}&interval={tf}&limit=200&startTime={t}&endTime={t2}'
        for k in range(5):
            try: d = json.load(urllib.request.urlopen(u, context=ctx, timeout=30))['data']; break
            except Exception as e: print('retry', e, file=sys.stderr); time.sleep(2 * (k + 1))
        for r in d:
            tt = int(r['time'])
            if t <= tt < t2: out[tt] = [tt, float(r['open']), float(r['high']), float(r['low']), float(r['close']), float(r['baseVol'])]
        t = t2; time.sleep(0.12)
    return [out[k] for k in sorted(out)]
def main():
  now = int(time.time() * 1000)
  for tf, days in (('1m', 3), ('5m', 6), ('15m', 12), ('1h', 30), ('4h', 90)):
    st = (now - days * 86400000) // MS[tf] * MS[tf]; rows = get('ZECUSDT', tf, st, now)
    json.dump(rows, open(f'ZEC_{tf}.json', 'w')); print(tf, len(rows), time.strftime('%m-%d %H:%M', time.gmtime(rows[0][0] / 1000)), '->', time.strftime('%m-%d %H:%M', time.gmtime(rows[-1][0] / 1000)), 'last', rows[-1][1:5])


if __name__ == '__main__':
    main()
