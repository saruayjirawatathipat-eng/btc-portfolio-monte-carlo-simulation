"""Which timeframe's SST (Strength, Structure, Trend) is the best directional context?

SST on each TF, known only once that TF bar has closed:
  Strength : RSI(14) trendline regime. +1 after RSI closes above its falling line (last 2 RSI pivot highs),
             -1 after it closes below its rising line (last 2 RSI pivot lows). Holds until the opposite break.
  Structure: +1 HH/HL and no close below the last swing low; -1 LH/LL and no close above the last swing high.
  Trend    : price trendline regime. +1 after a close above the falling line through the last 2 swing highs,
             -1 after a close below the rising line through the last 2 swing lows.
  score = sum (-3..+3). Full SST = +3 (long) or -3 (short).

Test A (direction): sampled at every 15m close; does price move +B before -B (long) within 72h?
Test B (strategy): the user's trigger (15m zone, 5m RSI break + 1m CISD, Cipher B >=30, limit entry,
  stop >=0.35%, 2R cap) with NO 4h/30m filter, then filtered by each TF's SST.
"""
import os, sys, time, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TFS = {"15m": 15, "30m": 30, "1h": 60, "4h": 240}


def trendline_breaks(lo, hi, c, L=5, R=5, maxage=120):
    """Price trendlines: bear = close below the rising line through the last 2 swing lows;
    bull = close above the falling line through the last 2 swing highs."""
    n = len(c)
    out = {}
    for kind, name, src in (("low", "bear", lo), ("high", "bull", hi)):
        pv = E.pivots(src, L, R, kind)
        ev = np.zeros(n, dtype=bool)
        for i, (a, b) in enumerate(zip(pv[:-1], pv[1:])):
            va, vb = src[a], src[b]
            if (kind == "low" and not vb > va) or (kind == "high" and not vb < va):
                continue
            slope = (vb - va) / (b - a)
            t0, t1 = b + R, min(n, b + maxage + 1)
            if i + 2 < len(pv):
                t1 = min(t1, pv[i + 2] + R)     # replaced once the next pivot confirms
            if t0 >= t1:
                continue
            ts = np.arange(t0, t1)
            line = vb + slope * (ts - b)
            hit = (c[ts] < line) if kind == "low" else (c[ts] > line)
            k = np.flatnonzero(hit)
            if len(k):
                ev[ts[k[0]]] = True
        out[name] = ev
    return out["bear"], out["bull"]


def sst_tf(m, minutes):
    tf = E.resample(m, minutes)
    r = E.rsi(tf["c"])
    rb, ru = E.rsi_trendline_breaks(r, 5, 5, maxage=120)
    strength = E.regime_from_breaks(rb, ru)
    sb, su = E.structure(tf, 3, 3)
    struct = su.astype(int) - sb.astype(int)
    pb, pu = trendline_breaks(tf["l"], tf["h"], tf["c"], 5, 5, 120)
    trend = E.regime_from_breaks(pb, pu)
    n = len(m["c"])
    k = E.known_at(tf, n)
    ok = k >= 0
    kk = np.maximum(k, 0)
    res = {}
    for name, arr in (("S", strength), ("St", struct), ("T", trend)):
        x = arr[kk].astype(np.int8)
        x[~ok] = 0
        res[name] = x
    res["score"] = (res["S"] + res["St"] + res["T"]).astype(np.int8)
    return res


def barrier(m, j, B, horizon_min=72 * 60):
    """For sample 1m indices j and barrier sizes B (price units): +1 if +B hit first, -1 if -B first,
    0 if neither within horizon, 2 if both inside the same 15m bar (ambiguous). Uses 15m bars."""
    z = E.resample(m, 15)
    # sample j is a 15m close -> next 15m bar index
    zi = np.searchsorted(z["end"], j, side="left") + 1
    p0 = m["c"][j]
    up, dn = p0 + B, p0 - B
    res = np.zeros(len(j), dtype=np.int8)
    open_ = np.ones(len(j), dtype=bool)
    H = horizon_min // 15
    nz = len(z["c"])
    for s in range(H):
        idx = zi + s
        valid = open_ & (idx < nz)
        if not valid.any():
            break
        ii = np.minimum(idx, nz - 1)
        hu = valid & (z["h"][ii] >= up)
        hd = valid & (z["l"][ii] <= dn)
        both = hu & hd
        res[both] = 2
        res[hu & ~hd] = 1
        res[hd & ~hu] = -1
        open_ &= ~(hu | hd)
    return res


def main():
    t0 = time.time()
    m = E.load(f"{root}/data/btc_1m.npz")
    n = len(m["c"])
    sst = {k: sst_tf(m, v) for k, v in TFS.items()}
    print("sst built", round(time.time() - t0), "s", flush=True)

    # ---------------- Test A
    z15 = E.resample(m, 15)
    j = z15["end"][200:-300]
    h1 = E.resample(m, 60)
    tr = np.maximum(h1["h"], np.r_[h1["c"][0], h1["c"][:-1]]) - np.minimum(h1["l"], np.r_[h1["c"][0], h1["c"][:-1]])
    atr1h = pd.Series(tr).rolling(14, min_periods=14).mean().values
    k1h = E.known_at(h1, n)
    a = atr1h[np.maximum(k1h[j], 0)]
    good = np.isfinite(a)
    j, a = j[good], a[good]
    year = pd.to_datetime(m["t"][j], unit="ms").year
    outc = {name: barrier(m, j, mult * a) for name, mult in (("small_1.5atr", 1.5), ("large_4atr", 4.0))}
    print("barriers", round(time.time() - t0), "s", flush=True)

    rows = []
    for bname, o in outc.items():
        dec = (o == 1) | (o == -1)
        base_up = (o[dec] == 1).mean()
        for tfn in TFS:
            sc = sst[tfn]["score"][j]
            for thr_name, longm, shortm in (("full (3/3)", sc == 3, sc == -3), ("2 of 3+", sc >= 2, sc <= -2)):
                for part, pm in (("all", np.ones(len(j), bool)), ("2020-23", year < 2024), ("2024-26", year >= 2024)):
                    L = longm & dec & pm
                    S = shortm & dec & pm
                    wl = (o[L] == 1).mean() if L.any() else np.nan
                    ws = (o[S] == -1).mean() if S.any() else np.nan
                    bu = (o[dec & pm] == 1).mean()
                    nl, ns = L.sum(), S.sum()
                    acc = ((o[L] == 1).sum() + (o[S] == -1).sum()) / max(1, nl + ns)
                    rows.append(dict(barrier=bname, tf=tfn, rule=thr_name, part=part,
                                     pct_time_long=round(100 * (longm & pm).sum() / pm.sum(), 1),
                                     pct_time_short=round(100 * (shortm & pm).sum() / pm.sum(), 1),
                                     long_win=round(100 * wl, 1), short_win=round(100 * ws, 1),
                                     base_up=round(100 * bu, 1), base_down=round(100 * (1 - bu), 1),
                                     long_edge=round(100 * (wl - bu), 1), short_edge=round(100 * (ws - (1 - bu)), 1),
                                     accuracy=round(100 * acc, 1)))
        # each SST leg on its own (single TF), full sample
        for tfn in TFS:
            for leg in ("S", "St", "T"):
                x = sst[tfn][leg][j]
                L, S = (x == 1) & dec, (x == -1) & dec
                acc = ((o[L] == 1).sum() + (o[S] == -1).sum()) / max(1, L.sum() + S.sum())
                rows.append(dict(barrier=bname, tf=tfn, rule=f"leg {leg} only", part="all",
                                 long_win=round(100 * (o[L] == 1).mean(), 1), short_win=round(100 * (o[S] == -1).mean(), 1),
                                 base_up=round(100 * base_up, 1), base_down=round(100 * (1 - base_up), 1),
                                 long_edge=round(100 * ((o[L] == 1).mean() - base_up), 1),
                                 short_edge=round(100 * ((o[S] == -1).mean() - (1 - base_up)), 1),
                                 accuracy=round(100 * acc, 1)))
        # stacks: the higher TF and a lower TF agree on full SST
        for combo in (("4h", "1h"), ("4h", "30m"), ("1h", "30m"), ("1h", "15m"), ("4h", "1h", "30m")):
            scs = [sst[t]["score"][j] for t in combo]
            longm = np.all([s == 3 for s in scs], axis=0)
            shortm = np.all([s == -3 for s in scs], axis=0)
            L, S = longm & dec, shortm & dec
            acc = ((o[L] == 1).sum() + (o[S] == -1).sum()) / max(1, L.sum() + S.sum())
            rows.append(dict(barrier=bname, tf="+".join(combo), rule="full, all agree", part="all",
                             pct_time_long=round(100 * longm.mean(), 1), pct_time_short=round(100 * shortm.mean(), 1),
                             long_win=round(100 * (o[L] == 1).mean(), 1), short_win=round(100 * (o[S] == -1).mean(), 1),
                             base_up=round(100 * base_up, 1), base_down=round(100 * (1 - base_up), 1),
                             long_edge=round(100 * ((o[L] == 1).mean() - base_up), 1),
                             short_edge=round(100 * ((o[S] == -1).mean() - (1 - base_up)), 1),
                             accuracy=round(100 * acc, 1)))
    A = pd.DataFrame(rows)
    A.to_csv(f"{root}/results/sst_direction.csv", index=False)
    print("test A done", round(time.time() - t0), "s", flush=True)

    # ---------------- Test B
    S = E.build(m, bias_minutes=240)
    cands = []
    for side in ("short", "long"):
        cands += E.candidates(m, S, side, cb_level=30, zone_R=3, require_bias=False, require_struct=False)
    print("candidates", len(cands), round(time.time() - t0), "s", flush=True)

    def run(cs):
        if not cs:
            return {}
        tr, _ = E.simulate_limit(m, cs, offset_R=0.0, window=15, min_rr=2.0, min_risk_pct=0.35, tp_cap_R=2.0)
        if not len(tr):
            return {}
        et = pd.to_datetime(tr["entry_time"])
        oos = tr[et >= pd.Timestamp("2024-01-01")]
        R = tr["R"].values
        return dict(trades=len(tr), win_rate=round(100 * (tr["R_gross"] > 0).mean(), 1),
                    gross_R=round(tr["R_gross"].mean(), 3), net_R=round(R.mean(), 3),
                    t_net=round(R.mean() / (R.std(ddof=1) / np.sqrt(len(R))), 2) if len(R) > 2 else np.nan,
                    total_net_R=round(R.sum(), 1),
                    net_R_2020_23=round(tr[et < pd.Timestamp("2024-01-01")]["R"].mean(), 3),
                    net_R_2024_26=round(oos["R"].mean(), 3) if len(oos) else np.nan, trades_2024_26=len(oos))

    def want(c):
        return 1 if c[1] == "long" else -1

    filters = {"no filter": lambda c: True,
               "current (4h RSI line + 30m structure)": lambda c: S["bias"][c[5]] == want(c) and
               (S["struct_bull"][c[5]] if want(c) == 1 else S["struct_bear"][c[5]])}
    for tfn in TFS:
        filters[f"{tfn} SST full"] = (lambda t: lambda c: sst[t]["score"][c[5]] == 3 * want(c))(tfn)
        filters[f"{tfn} SST 2 of 3+"] = (lambda t: lambda c: sst[t]["score"][c[5]] * want(c) >= 2)(tfn)
        filters[f"{tfn} SST against"] = (lambda t: lambda c: sst[t]["score"][c[5]] * want(c) <= -2)(tfn)
    for combo in (("4h", "1h"), ("4h", "30m"), ("1h", "30m"), ("4h", "1h", "30m"), ("4h", "1h", "30m", "15m")):
        filters["+".join(combo) + " SST 2 of 3+ all agree"] = (
            lambda cb: lambda c: all(sst[t]["score"][c[5]] * want(c) >= 2 for t in cb))(combo)
    rowsB = []
    for name, f in filters.items():
        rowsB.append({"filter": name, **run([c for c in cands if f(c)])})
        print(name, rowsB[-1], flush=True)
    B = pd.DataFrame(rowsB)
    B.to_csv(f"{root}/results/sst_strategy.csv", index=False)
    print("done", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
