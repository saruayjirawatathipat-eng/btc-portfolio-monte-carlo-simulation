"""Entry-trigger shoot-out inside an HTF SST context.

Context: the HTF SST score (full = +3/-3, or 2 of 3+) on 4h or 1h decides the side.
Triggers compared (all mechanical, all in the context direction, known at bar close):
  T1 user      : 15m zone + 5m RSI trendline break + 1m CISD + Cipher B>=30 (from engine.candidates)
  T2 15m SST   : 15m SST turns full (+3 / -3) in the context direction (pullback ends)
  T3 30m SST   : same on 30m
  T4 5m RSI    : 5m RSI trendline break in the context direction
  T5 5m RSI+CISD: 5m RSI break and a 1m CISD within 30 min, either order (no zone)
  T6 15m RSI   : 15m RSI trendline break in the context direction
  T7 15m struct: 15m structure flips in the context direction (first bar of HH/HL or LH/LL)
Execution (same for all): market entry at the trigger close (taker 0.06% + 0.02% slip), stop beyond the
swing extreme of the last 12 trigger-TF bars (min 0.35%, skip if > 2.5%), target k*R (maker 0.02%),
stop exit taker + slip, max hold 3 days, one position at a time per trigger.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
import sst as SST

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAKER, MAKER, SLIP = 0.0006, 0.0002, 0.0002


def sim(m, ev, look_min, k_R=2.0, min_risk=0.0035, max_risk=0.025, hold=3 * 1440, user_levels=None):
    """ev: list of (j, side) sorted by j. Returns DataFrame of trades."""
    h, l, c = m["h"], m["l"], m["c"]
    n = len(c)
    out = []
    busy = -1
    for idx, (j, side) in enumerate(ev):
        if j <= busy or j + 2 >= n:
            continue
        e = c[j]
        if user_levels is not None:
            st = user_levels[idx]
        else:
            st = l[max(0, j - look_min):j + 1].min() if side == 1 else h[max(0, j - look_min):j + 1].max()
        risk = (e - st) if side == 1 else (st - e)
        if risk < min_risk * e:
            risk = min_risk * e
        if risk > max_risk * e:
            continue
        stop = e - risk if side == 1 else e + risk
        tp = e + k_R * risk if side == 1 else e - k_R * risk
        seg = slice(j + 1, min(n, j + 1 + hold))
        hs, ls = h[seg], l[seg]
        if side == 1:
            ks = np.flatnonzero(ls <= stop); kt = np.flatnonzero(hs >= tp)
        else:
            ks = np.flatnonzero(hs >= stop); kt = np.flatnonzero(ls <= tp)
        ks = ks[0] if len(ks) else 10 ** 9
        kt = kt[0] if len(kt) else 10 ** 9
        if ks == 10 ** 9 and kt == 10 ** 9:
            jx = min(n - 1, j + hold); px = c[jx]; fx = TAKER + SLIP
        elif ks <= kt:          # same bar -> stop first (conservative)
            jx = j + 1 + ks; px = stop; fx = TAKER + SLIP
        else:
            jx = j + 1 + kt; px = tp; fx = MAKER
        gross = (px - e) * side
        fees = e * (TAKER + SLIP) + px * fx
        out.append((j, side, gross / risk, (gross - fees) / risk, risk / e * 100))
        busy = jx
    return pd.DataFrame(out, columns=["j", "side", "R_gross", "R", "risk_pct"])


def summary(m, df):
    if not len(df):
        return dict(trades=0)
    yr = pd.to_datetime(m["t"][df["j"].values], unit="ms").year
    R = df["R"].values
    oos = df[yr >= 2024]["R"]
    by_year = df.groupby(yr)["R"].mean()
    return dict(trades=len(df), win=round(100 * (df.R_gross > 0).mean(), 1), gross_R=round(df.R_gross.mean(), 3),
                net_R=round(R.mean(), 3), t=round(R.mean() / (R.std(ddof=1) / np.sqrt(len(R))), 2),
                total_R=round(R.sum(), 1), net_2020_23=round(df[yr < 2024]["R"].mean(), 3),
                net_2024_26=round(oos.mean(), 3) if len(oos) else np.nan,
                years_positive=f"{int((by_year > 0).sum())}/{len(by_year)}",
                avg_stop_pct=round(df.risk_pct.mean(), 2))


def tf_events(tf, mask):
    return tf["end"][np.flatnonzero(mask)]


def main():
    t0 = time.time()
    m = E.load(f"{root}/data/btc_1m.npz")
    n = len(m["c"])
    sst = {k: SST.sst_tf(m, v) for k, v in SST.TFS.items()}
    S = E.build(m, bias_minutes=240)
    print("built", round(time.time() - t0), "s", flush=True)

    # trigger events per side: dict name -> (events_long, events_short, lookback minutes)
    trig = {}
    for tfn, mins in (("15m", 15), ("30m", 30)):
        tf = E.resample(m, mins)
        k = tf["end"]
        sc = sst[tfn]["score"][k]
        prev = np.r_[0, sc[:-1]]
        trig[f"T{2 if tfn == '15m' else 3} {tfn} SST turns full"] = (
            tf_events(tf, (sc == 3) & (prev < 3)), tf_events(tf, (sc == -3) & (prev > -3)), 12 * mins)
    t5 = E.resample(m, 5)
    trig["T4 5m RSI break"] = (S["rsi_bull_1m"], S["rsi_bear_1m"], 60)
    def pair(a, b, gap=30):
        a = np.sort(a); b = np.sort(b)
        out = []
        for T in np.sort(np.r_[a, b]):
            other = b if np.searchsorted(a, T) < len(a) and a[np.searchsorted(a, T)] == T else a
            i = np.searchsorted(other, T, side="right")
            if i and T - other[i - 1] <= gap:
                out.append(T)
        return np.unique(out)
    trig["T5 5m RSI + 1m CISD"] = (pair(S["rsi_bull_1m"], S["cisd_bull_1m"]), pair(S["rsi_bear_1m"], S["cisd_bear_1m"]), 60)
    t15 = E.resample(m, 15)
    r15 = E.rsi(t15["c"])
    b15, u15 = E.rsi_trendline_breaks(r15, 5, 5, maxage=60)
    trig["T6 15m RSI break"] = (tf_events(t15, u15), tf_events(t15, b15), 180)
    sb, su = E.structure(t15, 3, 3)
    trig["T7 15m structure flip"] = (tf_events(t15, su & ~np.r_[False, su[:-1]]),
                                     tf_events(t15, sb & ~np.r_[False, sb[:-1]]), 180)
    print("triggers", {k: (len(v[0]), len(v[1])) for k, v in trig.items()}, round(time.time() - t0), "s", flush=True)

    # user trigger, no HTF filter (context applied below)
    ucands = []
    for side in ("short", "long"):
        ucands += E.candidates(m, S, side, cb_level=30, zone_R=3, require_bias=False, require_struct=False)
    ucands.sort(key=lambda c: c[0])

    contexts = {"no context": None}
    for tfn in ("4h", "1h", "30m"):
        contexts[f"{tfn} SST full"] = (tfn, 3)
        contexts[f"{tfn} SST 2 of 3+"] = (tfn, 2)
    contexts["4h+1h SST 2 of 3+"] = (("4h", "1h"), 2)

    def ctx_ok(j, side, ctx):
        if ctx is None:
            return True
        tfs, thr = ctx
        tfs = (tfs,) if isinstance(tfs, str) else tfs
        return all(sst[t]["score"][j] * side >= thr for t in tfs)

    rows = []
    for cname, ctx in contexts.items():
        for tname, (evl, evs, look) in trig.items():
            ev = [(int(j), 1) for j in evl] + [(int(j), -1) for j in evs]
            ev = sorted(x for x in ev if ctx_ok(x[0], x[1], ctx))
            for kR in (1.5, 2.0, 3.0):
                d = sim(m, ev, look, k_R=kR)
                rows.append(dict(context=cname, trigger=tname, target_R=kR, **summary(m, d)))
        # user trigger with its own stop (push extreme) and the same execution
        ev, lv = [], []
        for c in ucands:
            side = 1 if c[1] == "long" else -1
            if ctx_ok(c[0], side, ctx):
                ev.append((c[0], side)); lv.append(c[3])
        for kR in (1.5, 2.0, 3.0):
            d = sim(m, ev, 0, k_R=kR, user_levels=lv)
            rows.append(dict(context=cname, trigger="T1 user (zone+5m RSI+1m CISD+CB)", target_R=kR, **summary(m, d)))
        print(cname, "done", round(time.time() - t0), "s", flush=True)
    R = pd.DataFrame(rows)
    R.to_csv(f"{root}/results/trigger_shootout.csv", index=False)
    print(R.sort_values("net_R", ascending=False).head(25).to_string())


if __name__ == "__main__":
    main()
