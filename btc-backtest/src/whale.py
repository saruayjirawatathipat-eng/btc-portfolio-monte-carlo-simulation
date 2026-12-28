"""MWC 'classic whale setup' (deviation + exhaustion + mean reversion to the 50 EMA), on 1m and 5m.

Short (long = mirror), on the setup timeframe TF:
  1. RSI(14) closes below its rising trendline at bar t (exhaustion trigger)
  2. In the last W bars: peak high; the peak was >= ext% above the 50 EMA (overextended run)
  3. RSI max in the last W bars >= rsi_hot (70)
  4. Optional: a Cipher B red dot with WaveTrend >= cb in the last W bars
  5. Optional level/deviation: the peak swept above the prior high of the `lvl` window before the run,
     and bar t closes back below that level
  Entry: close of bar t. Stop: peak high (+0.02%). Target: the 50 EMA at t (must be >= min_tgt% away and >= 1R).
  Management: optional breakeven: once price moves be% in favour, the stop moves to entry.
Fees: taker 0.06% + 0.02% slip on market entry and stop exits, maker 0.02% at the target.
"""
import os, sys, time, itertools
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
import sst as SST

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAKER, MAKER, SLIP = 0.0006, 0.0002, 0.0002


def signals(m, minutes):
    tf = E.resample(m, minutes) if minutes > 1 else {**{k: m[k] for k in "ohlcvt"}, "end": np.arange(len(m["c"]))}
    r = E.rsi(tf["c"])
    rb, ru = E.rsi_trendline_breaks(r, 5, 5, maxage=60)
    ema50 = E.ema(tf["c"], 50)
    wt1, wt2 = E.wavetrend(tf)
    p1, p2 = np.r_[wt1[0], wt1[:-1]], np.r_[wt2[0], wt2[:-1]]
    red = (wt1 < wt2) & (p1 >= p2)
    green = (wt1 > wt2) & (p1 <= p2)
    return dict(tf=tf, r=r, rb=np.flatnonzero(rb), ru=np.flatnonzero(ru), ema=ema50, wt1=wt1, red=red, green=green)


def setups(sig, side, W=15, ext=0.005, rsi_hot=70, cb=None, lvl=None, min_tgt=0.005):
    tf, r, ema, wt1 = sig["tf"], sig["r"], sig["ema"], sig["wt1"]
    h, l, c = tf["h"], tf["l"], tf["c"]
    short = side == -1
    ev = sig["rb"] if short else sig["ru"]
    dots = sig["red"] if short else sig["green"]
    out = []
    for t in ev:
        a = t - W
        if a < 300:
            continue
        seg = slice(a, t + 1)
        if short:
            ip = a + int(np.argmax(h[seg])); pk = h[ip]
            if (pk - ema[ip]) / ema[ip] < ext or r[seg].max() < rsi_hot:
                continue
            if cb is not None and not np.any(dots[seg] & (wt1[seg] >= cb)):
                continue
            if lvl is not None:
                L = h[max(0, a - lvl):a].max()
                if not (pk > L > c[t]):
                    continue
            stop = pk * 1.0002; entry = c[t]; tgt = ema[t]
            if not (stop > entry > tgt):
                continue
        else:
            ip = a + int(np.argmin(l[seg])); pk = l[ip]
            if (ema[ip] - pk) / ema[ip] < ext or r[seg].min() > 100 - rsi_hot:
                continue
            if cb is not None and not np.any(dots[seg] & (wt1[seg] <= -cb)):
                continue
            if lvl is not None:
                L = l[max(0, a - lvl):a].min()
                if not (pk < L < c[t]):
                    continue
            stop = pk * 0.9998; entry = c[t]; tgt = ema[t]
            if not (stop < entry < tgt):
                continue
        reward, risk = abs(tgt - entry), abs(entry - stop)
        if reward / entry < min_tgt or reward < risk:
            continue
        out.append((int(tf["end"][t]), side, entry, stop, tgt))
    return out


def sim(m, ev, be=None, hold=1440):
    h, l, c = m["h"], m["l"], m["c"]
    n = len(c)
    rows, busy = [], -1
    BIG = 10 ** 9
    for j, side, e, st, tp in sorted(ev):
        if j <= busy or j + 2 >= n:
            continue
        risk = abs(e - st)
        seg = slice(j + 1, min(n, j + 1 + hold))
        hs, ls = h[seg], l[seg]
        f = lambda mask: (np.flatnonzero(mask)[0] if mask.any() else BIG)
        if side == -1:
            ks, kt = f(hs >= st), f(ls <= tp)
            kb = f(ls <= e * (1 - be)) if be else BIG
        else:
            ks, kt = f(ls <= st), f(hs >= tp)
            kb = f(hs >= e * (1 + be)) if be else BIG
        why = None
        if kb < ks and kb < kt:                 # breakeven armed (same bar as target -> target later check)
            rest = slice(kb + 1, None)
            ks2 = f((hs[rest] >= e) if side == -1 else (ls[rest] <= e))
            kt2 = f((ls[rest] <= tp) if side == -1 else (hs[rest] >= tp))
            if ks2 == BIG and kt2 == BIG:
                k, px, fx, why = len(hs) - 1, c[min(n - 1, j + hold)], TAKER + SLIP, "time"
            elif ks2 <= kt2:
                k, px, fx, why = kb + 1 + ks2, e, TAKER + SLIP, "be"
            else:
                k, px, fx, why = kb + 1 + kt2, tp, MAKER, "target"
        elif ks == BIG and kt == BIG:
            k, px, fx, why = len(hs) - 1, c[min(n - 1, j + hold)], TAKER + SLIP, "time"
        elif ks <= kt:
            k, px, fx, why = ks, st * (1 + 0.0002 * (1 if side == -1 else -1)), TAKER + SLIP, "stop"
        else:
            k, px, fx, why = kt, tp, MAKER, "target"
        gross = (px - e) * side
        fees_mkt = e * (TAKER + SLIP) + px * fx
        fees_lim = e * MAKER + px * fx
        rows.append((j, side, gross / risk, (gross - fees_mkt) / risk, (gross - fees_lim) / risk, risk / e * 100,
                     abs(tp - e) / e * 100, why))
        busy = j + 1 + k
    return pd.DataFrame(rows, columns=["j", "side", "R_gross", "R", "R_limit", "stop_pct", "tgt_pct", "why"])


def summ(m, d):
    if len(d) < 5:
        return dict(trades=len(d))
    yr = pd.to_datetime(m["t"][d.j.values], unit="ms").year
    by = d.groupby(yr).R.mean()
    R = d.R.values
    return dict(trades=len(d), per_year=round(len(d) / yr.nunique()), win=round(100 * (d.R_gross > 0).mean(), 1),
                gross=round(d.R_gross.mean(), 3), net_mkt=round(R.mean(), 3),
                t=round(R.mean() / (R.std(ddof=1) / np.sqrt(len(R))), 2), net_limit=round(d.R_limit.mean(), 3),
                yrs_pos=f"{int((by > 0).sum())}/{len(by)}",
                net_2020_23=round(d[yr < 2024].R.mean(), 3), net_2024_26=round(d[yr >= 2024].R.mean(), 3),
                L=round(d[d.side == 1].R.mean(), 2), S=round(d[d.side == -1].R.mean(), 2),
                stop=round(d.stop_pct.mean(), 2), tgt=round(d.tgt_pct.mean(), 2),
                be_exits=round(100 * (d.why == "be").mean(), 1))


def main():
    t0 = time.time()
    m = E.load(f"{root}/data/btc_1m.npz")
    sst = {k: SST.sst_tf(m, v) for k, v in SST.TFS.items()}

    sc = np.stack([sst[t]["score"] for t in ("4h", "1h", "30m")])
    rows = []
    for minutes in (1, 5):
        sig = signals(m, minutes)
        print(minutes, "m signals", round(time.time() - t0), "s", flush=True)
        W = 15
        lvls = {"off": None, "prior 4h high/low": 240 // minutes, "prior 24h high/low": 1440 // minutes}
        for ext, cb, lv, be in itertools.product((0.005, 0.008), (None, 45), lvls, (None, 0.003)):
            ev = setups(sig, -1, W, ext, 70, cb, lvls[lv]) + setups(sig, 1, W, ext, 70, cb, lvls[lv])
            for ctx in ("any", "with SST", "against SST"):
                if ctx == "any":
                    e2 = ev
                else:
                    agree = lambda j, s: bool(np.all(sc[:, j] * s >= 2))
                    oppose = lambda j, s: bool(np.all(sc[:, j] * s <= -2))
                    e2 = [x for x in ev if (agree if ctx == "with SST" else oppose)(x[0], x[1])]
                d = sim(m, e2, be=be)
                rows.append(dict(tf=f"{minutes}m", ext=f"{ext*100:.1f}%", cipherB=cb or "off", level=lv,
                                 breakeven="+0.3%" if be else "off", context=ctx, **summ(m, d)))
        print(minutes, "m done", round(time.time() - t0), "s", flush=True)
    R = pd.DataFrame(rows)
    R.to_csv(f"{root}/results/whale_setup.csv", index=False)
    pd.set_option("display.width", 250)
    print(R.sort_values("net_mkt", ascending=False).head(30).to_string())


if __name__ == "__main__":
    main()
