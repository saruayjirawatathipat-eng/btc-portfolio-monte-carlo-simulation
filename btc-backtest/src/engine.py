"""Backtest engine for the MWC-derived short-term strategy (draft 1.6).

Chain (short side; longs are the mirror image):
  4h bias      : last RSI-trendline event on the bias TF was a bearish break (rising RSI line broken down)
  30m structure: lower high + lower low, and the 30m close is not above the last swing high
  15m zone     : a confirmed 15m swing high (prior rejection); box = body top .. wick high
  touch        : price comes back up into the box (after first trading below it)
  trigger      : 5m RSI closes below its rising trendline AND a 1m bearish CISD, either order,
                 within `pair_gap` minutes; entry = close of whichever comes second
  stop         : the high of the push (max high from touch to entry) [+ optional ATR buffer]
  target       : the low the push started from (min low between the zone's swing high and the touch)

No look-ahead: every higher-timeframe value is used only from the 1m bar where that bar has closed,
and pivots are used only after their right-hand confirmation bars have closed.
"""
import numpy as np
import pandas as pd

MIN = 60_000


# ---------------------------------------------------------------- data helpers
def load(path):
    d = np.load(path)
    return {k: d[k] for k in d.files}


def resample(m, minutes):
    """Aggregate 1m arrays into `minutes` bars. end[g] = index of the 1m bar at which bar g closes."""
    g = m["t"] // (minutes * MIN)
    start = np.flatnonzero(np.r_[True, g[1:] != g[:-1]])
    end = np.r_[start[1:] - 1, len(g) - 1]
    return {
        "o": m["o"][start], "h": np.maximum.reduceat(m["h"], start), "l": np.minimum.reduceat(m["l"], start),
        "c": m["c"][end], "v": np.add.reduceat(m["v"], start), "start": start, "end": end, "t": m["t"][start],
    }


def known_at(tf, n1m):
    """For each 1m index j: index of the latest TF bar that has closed at or before j (-1 if none)."""
    idx = np.full(n1m, -1, dtype=np.int64)
    idx[tf["end"]] = np.arange(len(tf["end"]))
    return np.maximum.accumulate(idx)


def rsi(c, n=14):
    d = np.diff(c, prepend=c[0])
    up = pd.Series(np.maximum(d, 0)).ewm(alpha=1 / n, adjust=False).mean().values
    dn = pd.Series(np.maximum(-d, 0)).ewm(alpha=1 / n, adjust=False).mean().values
    rs = up / np.where(dn == 0, 1e-12, dn)
    return 100 - 100 / (1 + rs)


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().values


def wavetrend(tf, ch=9, avg=12, ma=3):
    """VuManChu Cipher B WaveTrend (wt1, wt2)."""
    ap = (tf["h"] + tf["l"] + tf["c"]) / 3
    esa = ema(ap, ch)
    de = ema(np.abs(ap - esa), ch)
    ci = (ap - esa) / (0.015 * np.where(de == 0, 1e-12, de))
    wt1 = ema(ci, avg)
    wt2 = pd.Series(wt1).rolling(ma, min_periods=1).mean().values
    return wt1, wt2


def pivots(x, L, R, kind):
    """Fractal pivots. Returns pivot indices (bar i), confirmed at bar i+R."""
    s = pd.Series(x)
    if kind == "low":
        left = s.rolling(L, min_periods=L).min().shift(1)
        right = s[::-1].rolling(R, min_periods=R).min()[::-1].shift(-1)
        ok = (s < left) & (s <= right)
    else:
        left = s.rolling(L, min_periods=L).max().shift(1)
        right = s[::-1].rolling(R, min_periods=R).max()[::-1].shift(-1)
        ok = (s > left) & (s >= right)
    return np.flatnonzero(ok.fillna(False).values)


# ---------------------------------------------------------------- RSI trendline breaks
def rsi_trendline_breaks(r, L=5, R=5, maxage=60):
    """bear[t]: RSI closed below the rising line through the last two confirmed RSI pivot lows.
    bull[t]: RSI closed above the falling line through the last two confirmed RSI pivot highs."""
    n = len(r)
    out = {}
    for kind, name in (("low", "bear"), ("high", "bull")):
        pv = pivots(r, L, R, kind)
        ev = np.zeros(n, dtype=bool)
        for a, b in zip(pv[:-1], pv[1:]):
            va, vb = r[a], r[b]
            if kind == "low" and not vb > va:
                continue
            if kind == "high" and not vb < va:
                continue
            slope = (vb - va) / (b - a)
            t0 = b + R
            t1 = min(n, b + maxage + 1)
            if t0 >= t1:
                continue
            ts = np.arange(t0, t1)
            line = vb + slope * (ts - b)
            hit = (r[ts] < line) if kind == "low" else (r[ts] > line)
            # the line is replaced once the next pivot confirms
            nxt = np.searchsorted(pv, b, side="right")
            if nxt < len(pv):
                hit &= ts < pv[nxt] + R
            k = np.flatnonzero(hit)
            if len(k):
                ev[ts[k[0]]] = True
        out[name] = ev
    return out["bear"], out["bull"]


def rsi_anchor_breaks(r, N=36, min_gap=3):
    """Trendlines drawn the way the user draws them.
    Support (bear break): anchor = lowest RSI of the last N closed bars; the line is the steepest rising line
    from that anchor that stays under every RSI value after it (it touches one later point). A break is the
    first close below it. Resistance (bull break) is the mirror from the highest RSI of the last N bars."""
    n = len(r)
    bear = np.zeros(n, dtype=bool)
    bull = np.zeros(n, dtype=bool)
    fired_lo = fired_hi = -1
    for t in range(N, n):
        w = r[t - N:t]
        for kind in (0, 1):
            a = t - N + (int(np.argmin(w)) if kind == 0 else int(np.argmax(w)))
            if a > t - 2 - min_gap:
                continue
            if (kind == 0 and a == fired_lo) or (kind == 1 and a == fired_hi):
                continue
            ks = np.arange(a + 1, t)
            ratio = (r[a + 1:t] - r[a]) / (ks - a)
            k = int(np.argmin(ratio)) if kind == 0 else int(np.argmax(ratio))
            s, kk = ratio[k], ks[k]
            if kk - a < min_gap or kk > t - 2:
                continue
            line = r[a] + s * (t - a)
            if kind == 0 and s > 0 and r[t] < line:
                bear[t] = True
                fired_lo = a
            elif kind == 1 and s < 0 and r[t] > line:
                bull[t] = True
                fired_hi = a
    return bear, bull


def regime_from_breaks(bear, bull):
    """+1 after the latest bullish break, -1 after the latest bearish break, 0 before any."""
    s = np.zeros(len(bear))
    s[bull] = 1
    s[bear] = -1
    s = pd.Series(s).replace(0, np.nan).ffill().fillna(0).values
    return s


# ---------------------------------------------------------------- 30m structure
def structure(tf, L=3, R=3, need_ll=False):
    """+1 bullish (HH+HL, close not below last swing low), -1 bearish (LH+LL, close not above last swing high)."""
    n = len(tf["c"])
    out = np.zeros(n)
    ph = pivots(tf["h"], L, R, "high")
    pl = pivots(tf["l"], L, R, "low")
    sh = np.full(n, np.nan); sh_prev = np.full(n, np.nan)
    sl = np.full(n, np.nan); sl_prev = np.full(n, np.nan)
    for arr_last, arr_prev, pv, src in ((sh, sh_prev, ph, tf["h"]), (sl, sl_prev, pl, tf["l"])):
        conf = pv + R
        conf_ok = conf < n
        last = np.full(n, np.nan); last[conf[conf_ok]] = src[pv[conf_ok]]
        prev = np.full(n, np.nan)
        vals = src[pv[conf_ok]]
        prev[conf[conf_ok][1:]] = vals[:-1]
        arr_last[:] = pd.Series(last).ffill().values
        arr_prev[:] = pd.Series(prev).ffill().values
    c = tf["c"]
    if need_ll:   # strict: lower high AND lower low
        bear = (sh < sh_prev) & (sl < sl_prev) & (c <= sh)
        bull = (sl > sl_prev) & (sh > sh_prev) & (c >= sl)
    else:         # user's reading: still making lower highs OR lower lows, and no close above the last swing high
        bear = ((sh < sh_prev) | (sl < sl_prev)) & (c <= sh)
        bull = ((sl > sl_prev) | (sh > sh_prev)) & (c >= sl)
    return bear, bull


# ---------------------------------------------------------------- 1m CISD
def cisd(m, min_run=2):
    """bear[j]: 1m close below the open of the first candle of the last completed run of >= min_run bullish
    candles. bull[j]: the mirror."""
    o, c = m["o"], m["c"]
    up = c > o
    dn = c < o
    n = len(c)
    out = {}
    for name, same, opp, below in (("bear", up, dn, True), ("bull", dn, up, False)):
        ev = np.zeros(n, dtype=bool)
        # run starts / lengths, vectorised
        s = same.astype(np.int8)
        edges = np.diff(np.r_[0, s, 0])
        starts = np.flatnonzero(edges == 1)
        ends = np.flatnonzero(edges == -1) - 1
        keep = (ends - starts + 1) >= min_run
        starts, ends = starts[keep], ends[keep]
        level_idx = np.full(n, -1, dtype=np.int64)
        level_idx[ends] = starts          # level known once the run's last candle has closed
        level_idx = np.maximum.accumulate(level_idx)
        valid = level_idx >= 0
        lv = np.where(valid, o[np.maximum(level_idx, 0)], np.nan)
        cross = (c < lv) if below else (c > lv)
        cross &= valid
        # fire once per run: first crossing after the run ended
        run_id = np.cumsum(np.r_[False, level_idx[1:] != level_idx[:-1]])
        seen = pd.Series(cross).groupby(run_id).cummax()
        first = cross & ~seen.groupby(run_id).shift(1, fill_value=False).values.astype(bool)
        ev[first] = True
        out[name] = (ev, level_idx)
    return out["bear"], out["bull"]


# ---------------------------------------------------------------- build all signals once
def build(m, bias_minutes=240, struct_minutes=30, zone_minutes=15, trig_minutes=5, rsi_piv=(5, 5),
          bias_piv=(5, 5), cisd_run=2, need_ll=False, rsi_detector="union"):
    n = len(m["c"])
    S = {}
    tfb = resample(m, bias_minutes)
    rb = rsi(tfb["c"])
    bb, bu = rsi_trendline_breaks(rb, *bias_piv, maxage=120)
    S["bias"] = regime_from_breaks(bb, bu)[np.maximum(known_at(tfb, n), 0)]
    S["bias"][known_at(tfb, n) < 0] = 0

    tfs = resample(m, struct_minutes)
    sb, su = structure(tfs, need_ll=need_ll)
    ks = known_at(tfs, n)
    S["struct_bear"] = (ks >= 0) & sb[np.maximum(ks, 0)]
    S["struct_bull"] = (ks >= 0) & su[np.maximum(ks, 0)]

    tft = resample(m, trig_minutes)
    rt = rsi(tft["c"])
    tb, tu = rsi_trendline_breaks(rt, *rsi_piv, maxage=60)
    if rsi_detector != "pivot":
        ab, au = rsi_anchor_breaks(rt, 36, 3)
        tb, tu = (ab, au) if rsi_detector == "anchor" else (tb | ab, tu | au)
    S["rsi_bear_1m"] = tft["end"][tb]       # 1m index at which the 5m break is known
    S["rsi_bull_1m"] = tft["end"][tu]
    wt1, wt2 = wavetrend(tft)
    xdn = (wt1 < wt2) & (np.r_[wt1[0], wt1[:-1]] >= np.r_[wt2[0], wt2[:-1]])
    xup = (wt1 > wt2) & (np.r_[wt1[0], wt1[:-1]] <= np.r_[wt2[0], wt2[:-1]])
    S["red_dot_1m"], S["red_val"] = tft["end"][xdn], wt1[xdn]
    S["green_dot_1m"], S["green_val"] = tft["end"][xup], wt1[xup]

    (cb, cbs), (cu, cus) = cisd(m, cisd_run)
    S["cisd_bear_1m"] = np.flatnonzero(cb)
    S["cisd_bull_1m"] = np.flatnonzero(cu)
    S["cisd_bear_start"] = cbs[S["cisd_bear_1m"]]
    S["cisd_bull_start"] = cus[S["cisd_bull_1m"]]

    S["z"] = resample(m, zone_minutes)
    tr = np.maximum(m["h"], np.r_[m["c"][0], m["c"][:-1]]) - np.minimum(m["l"], np.r_[m["c"][0], m["c"][:-1]])
    S["atr1m"] = pd.Series(tr).rolling(14, min_periods=1).mean().values
    return S


def _first_true(mask):
    k = np.flatnonzero(mask)
    return k[0] if len(k) else -1


def _pair_entry(a, b, lo, hi, gap, mode):
    """Earliest time T in [lo, hi] where both event types happened in [lo, T] within `gap` of each other."""
    ea = a[(a >= lo) & (a <= hi)]
    eb = b[(b >= lo) & (b <= hi)]
    if mode == "rsi_only":
        return ea[0] if len(ea) else -1
    if mode == "cisd_only":
        return eb[0] if len(eb) else -1
    if not len(ea) or not len(eb):
        return -1
    best = -1
    for T in np.sort(np.r_[ea, eb]):
        other = eb if T in ea else ea
        if np.any((other <= T) & (other >= T - gap)):
            best = T
            break
    return best


# ---------------------------------------------------------------- candidate trades
def _range_zones(m, S, short, bars=12, width=0.008):
    """15m consolidations: at least `bars` candles whose bodies stay inside `width` (fraction of price).
    Time spent in a range is where the volume profile builds its thick node. Box = the body range.
    Ready when the first candle that leaves the range CLOSES beyond it in the trade's direction
    (up for a long, down for a short); the retest of the range from that side is the entry area."""
    z = S["z"]
    bt = np.maximum(z["o"], z["c"]); bb = np.minimum(z["o"], z["c"])
    nz = len(bt)
    hi = pd.Series(bt).rolling(bars).max().shift(-(bars - 1)).values
    lo = pd.Series(bb).rolling(bars).min().shift(-(bars - 1)).values
    i = 0
    while i < nz - bars:
        if not (hi[i] - lo[i] <= width * lo[i]):
            i += 1
            continue
        top, bot, j = hi[i], lo[i], i + bars
        while j < nz:
            t2, b2 = max(top, bt[j]), min(bot, bb[j])
            if t2 - b2 > width * b2:
                break
            top, bot, j = t2, b2, j + 1
        if j >= nz:
            break
        up = z["c"][j] > top
        dn = z["c"][j] < bot
        if (dn if short else up):
            yield z["end"][j], z["start"][j], top, bot, "range"
        i = j


def _zones(m, S, short, kind, zone_L, zone_R, min_box, range_bars=12, range_w=0.008):
    if kind == "range":
        yield from _range_zones(m, S, short, range_bars, range_w)
        return
    """Yield (j_ready, jp, top, bot, kind): the zone exists and price has moved away from it by j_ready.

    rej : a 15m swing high (short) / swing low (long). Box = swing extreme to its candle body (at least
          min_box tall). Ready once a 1m candle closes on the far side of the box.
    flip: a 15m swing LOW (short) / swing HIGH (long), i.e. old support / resistance. Box = swing extreme
          to its body. Ready once a 15m candle CLOSES through it (support broke); the retest from the
          other side is the entry area.
    """
    z = S["z"]; c = m["c"]; n = len(c)
    use_high = (kind == "rej") == short
    pv = pivots(z["h"] if use_high else z["l"], zone_L, zone_R, "high" if use_high else "low")
    nz = len(z["c"])
    for i in pv:
        if i + zone_R >= nz:
            break
        j0 = z["end"][i + zone_R] + 1
        if j0 >= n:
            break
        jp = z["start"][i]
        if use_high:
            top = z["h"][i]; bot = min(max(z["o"][i], z["c"][i]), top * (1 - min_box))
        else:
            bot = z["l"][i]; top = max(min(z["o"][i], z["c"][i]), bot * (1 + min_box))
        if kind == "rej":
            seg = slice(j0, n)
            away = _first_true(c[seg] < bot) if short else _first_true(c[seg] > top)
            if away < 0:
                continue
            yield j0 + away, jp, top, bot, kind
        else:
            k0 = i + zone_R + 1
            zc = z["c"][k0:]
            brk = _first_true(zc < bot) if short else _first_true(zc > top)
            if brk < 0:
                continue
            yield z["end"][k0 + brk], jp, top, bot, kind


def candidates(m, S, side, zone_L=3, zone_R=3, zone_life_min=3 * 1440, arm_min=240, pair_gap=60,
               mode="both", cb_level=None, cb_window=30, min_box=0.0015, require_bias=True,
               require_struct=True, origin_min=240, zone_types=("rej",), range_bars=12, range_w=0.008):
    h, l, c, o = m["h"], m["l"], m["c"], m["o"]
    n = len(c)
    short = side == "short"
    rsi_ev = S["rsi_bear_1m"] if short else S["rsi_bull_1m"]
    cisd_ev = S["cisd_bear_1m"] if short else S["cisd_bull_1m"]
    cisd_st = S["cisd_bear_start"] if short else S["cisd_bull_start"]
    dots = S["red_dot_1m"] if short else S["green_dot_1m"]
    dval = S["red_val"] if short else S["green_val"]
    want = -1 if short else 1
    out = []
    zl = []
    for kind in zone_types:
        zl += list(_zones(m, S, short, kind, zone_L, zone_R, min_box, range_bars, range_w))
    for ja, jp, top, bot, kind in zl:
        jend = min(n, jp + zone_life_min)
        if ja + 1 >= jend:
            continue
        seg2 = slice(ja + 1, jend)
        tch = _first_true(h[seg2] >= bot) if short else _first_true(l[seg2] <= top)
        if tch < 0:
            continue
        jt = ja + 1 + tch
        if require_bias and S["bias"][jt] != want:
            continue
        if require_struct and not (S["struct_bear"][jt] if short else S["struct_bull"][jt]):
            continue
        # armed window: ends early if price closes beyond the far side of the box
        jhi = min(n - 1, jt + arm_min)
        brk = _first_true(c[jt:jhi + 1] > top) if short else _first_true(c[jt:jhi + 1] < bot)
        if brk >= 0:
            jhi = jt + brk - 1
            if jhi < jt:
                continue
        T = _pair_entry(rsi_ev, cisd_ev, jt, jhi, pair_gap, mode)
        if T < 0:
            continue
        if cb_level is not None:
            k = (dots >= jt - cb_window) & (dots <= T)
            ok = np.any(dval[k] >= cb_level) if short else np.any(dval[k] <= -cb_level)
            if not ok:
                continue
        entry = c[T]
        k = np.flatnonzero((cisd_ev <= T) & (cisd_ev >= jt))
        js = cisd_st[k[-1]] if (len(k) and mode != "rsi_only") else T - 30
        js = max(js, jt - 60)
        if short:
            stop = h[js:T + 1].max()
            tp = l[max(0, jt - origin_min):jt + 1].min()
            if not (stop > entry > tp):
                continue
        else:
            stop = l[js:T + 1].min()
            tp = h[max(0, jt - origin_min):jt + 1].max()
            if not (stop < entry < tp):
                continue
        out.append((T, side, entry, stop, tp, jt, top, bot, S["atr1m"][T], kind))
    return out


# ---------------------------------------------------------------- simulation
def simulate(m, cands, min_rr=1.0, buffer_atr=0.0, taker=0.0006, maker=0.0002, slip=0.0002,
             max_hold=3 * 1440, min_risk_pct=0.0, max_risk_pct=2.0, tp_cap_R=None):
    """One position at a time, in time order. Same-bar stop and target counts as a stop (conservative)."""
    h, l, c, t = m["h"], m["l"], m["c"], m["t"]
    n = len(c)
    cands = sorted(cands, key=lambda x: x[0])
    trades = []
    busy_until = -1
    for cd in cands:
        T, side, entry, stop, tp, jt, top, bot, atr = cd[:9]
        kind = cd[9] if len(cd) > 9 else "rej"
        if T <= busy_until:
            continue
        short = side == "short"
        stop = stop + buffer_atr * atr if short else stop - buffer_atr * atr
        risk = abs(stop - entry)
        if not (min_risk_pct <= risk / entry * 100 <= max_risk_pct):
            continue
        rr = abs(entry - tp) / risk
        if rr < min_rr:
            continue
        if tp_cap_R is not None and rr > tp_cap_R:
            tp = entry - tp_cap_R * risk if short else entry + tp_cap_R * risk
            rr = tp_cap_R
        a, b = T + 1, min(n, T + 1 + max_hold)
        if a >= n:
            break
        hs = (h[a:b] >= stop) if short else (l[a:b] <= stop)
        ht = (l[a:b] <= tp) if short else (h[a:b] >= tp)
        ks, kt = _first_true(hs), _first_true(ht)
        if ks >= 0 and (kt < 0 or ks <= kt):
            j, px, fee_x, why = a + ks, stop, taker, "stop"
            px = px * (1 + slip) if short else px * (1 - slip)
        elif kt >= 0:
            j, px, fee_x, why = a + kt, tp, maker, "target"
        else:
            j, px, fee_x, why = b - 1, c[b - 1], taker, "time"
        gross = (entry - px) if short else (px - entry)
        fees = entry * taker + px * fee_x
        trades.append({
            "entry_time": pd.to_datetime(t[T], unit="ms") + pd.Timedelta(minutes=1), "side": side,
            "entry": entry, "stop": stop, "target": tp, "rr": rr, "exit": px, "why": why,
            "exit_time": pd.to_datetime(t[j], unit="ms") + pd.Timedelta(minutes=1),
            "risk_pct": risk / entry * 100, "R_gross": gross / risk, "R": (gross - fees) / risk,
            "zone_top": top, "zone_bot": bot, "zone": kind,
        })
        busy_until = j
    return pd.DataFrame(trades)


def stats(df, risk=0.01):
    if not len(df):
        return {"trades": 0}
    R = df["R"].values
    eq = np.cumprod(1 + risk * R)
    peak = np.maximum.accumulate(np.r_[1, eq])[1:]
    cumR = np.cumsum(R)
    ddR = (np.maximum.accumulate(np.r_[0, cumR])[1:] - cumR).max()
    wins, losses = R[R > 0].sum(), -R[R < 0].sum()
    years = (df["exit_time"].iloc[-1] - df["entry_time"].iloc[0]).days / 365.25
    return {
        "trades": len(R), "per_month": round(len(R) / max(years * 12, 1e-9), 1),
        "win_rate": round((R > 0).mean() * 100, 1), "avg_rr": round(df["rr"].mean(), 2),
        "avg_R": round(R.mean(), 3), "avg_R_gross": round(df["R_gross"].mean(), 3), "total_R": round(R.sum(), 1),
        "profit_factor": round(wins / losses, 2) if losses else np.inf, "max_dd_R": round(ddR, 1),
        "end_equity_x": round(eq[-1], 2), "max_dd_pct": round(((peak - eq) / peak).max() * 100, 1),
        "avg_risk_pct": round(df["risk_pct"].mean(), 3),
    }


def simulate_limit(m, cands, offset_R=0.0, window=15, min_rr=2.0, min_risk_pct=0.35, max_risk_pct=2.0,
                   tp_cap_R=2.0, taker=0.0006, maker=0.0002, slip=0.0002, max_hold=3 * 1440, chase=False):
    """Entry with a resting limit order instead of a market order.

    At the signal close, a limit is placed at entry + offset_R * risk (short; minus for long), i.e. back
    toward the stop. It fills only if price trades THROUGH the limit (high > limit for a short), so being
    last in the queue is assumed. The order is cancelled if the target trades first, or after `window`
    minutes. On the fill candle a stop hit counts, a target hit does not (conservative).
    Trade selection (min R:R, stop size) uses the signal as the market version does, so the trade set is
    the same and only the fill differs. chase=True: if unfilled after the window and the trade is still
    alive, enter at market (taker) instead of cancelling.
    """
    h, l, c, t = m["h"], m["l"], m["c"], m["t"]
    n = len(c)
    trades, missed = [], []
    busy_until = -1
    for cd in sorted(cands, key=lambda x: x[0]):
        T, side, entry, stop, tp, jt, top, bot, atr = cd[:9]
        kind = cd[9] if len(cd) > 9 else "rej"
        if T <= busy_until:
            continue
        short = side == "short"
        sgn = 1 if short else -1
        risk0 = abs(stop - entry)
        if not (min_risk_pct <= risk0 / entry * 100 <= max_risk_pct):
            continue
        if abs(entry - tp) / risk0 < min_rr:
            continue
        lim = entry + sgn * offset_R * risk0
        risk = abs(stop - lim)
        if tp_cap_R is not None and abs(lim - tp) / risk > tp_cap_R:
            tp = lim - sgn * tp_cap_R * risk
        a = T + 1
        if a >= n:
            break
        w = min(n, a + window)
        fill_m = (h[a:w] > lim) if short else (l[a:w] < lim)
        tgt_m = (l[a:w] <= tp) if short else (h[a:w] >= tp)
        kf, kt = _first_true(fill_m), _first_true(tgt_m)
        entry_fee = maker
        if kf < 0 or (kt >= 0 and kt <= kf):          # never filled, or target traded before the fill
            if not chase or kt >= 0:
                missed.append({"entry_time": pd.to_datetime(t[T], unit="ms") + pd.Timedelta(minutes=1),
                               "side": side, "lim": lim, "stop": stop, "target": tp,
                               "reason": "target first" if kt >= 0 else "not reached"})
                busy_until = a + (kt if kt >= 0 else window - 1)
                continue
            jf = w - 1                                 # chase: market entry at the window's last close
            stop_hit_before = ((h[a:w] >= stop) if short else (l[a:w] <= stop)).any()
            if stop_hit_before:
                busy_until = jf
                continue
            lim, entry_fee = c[jf], taker
            risk = abs(stop - lim)
            if risk <= 0 or (lim - tp) * sgn <= 0:
                busy_until = jf
                continue
            b0 = jf + 1
        else:
            jf = a + kf
            b0 = jf
        # exits; on the fill candle only the stop counts
        b = min(n, b0 + max_hold)
        hs = (h[b0:b] >= stop) if short else (l[b0:b] <= stop)
        ht = (l[b0:b] <= tp) if short else (h[b0:b] >= tp)
        if b0 == jf:
            ht = ht.copy(); ht[0] = False
        ks, kt2 = _first_true(hs), _first_true(ht)
        if ks >= 0 and (kt2 < 0 or ks <= kt2):
            j, px, fee_x, why = b0 + ks, stop * (1 + sgn * slip), taker, "stop"
        elif kt2 >= 0:
            j, px, fee_x, why = b0 + kt2, tp, maker, "target"
        else:
            j, px, fee_x, why = b - 1, c[b - 1], taker, "time"
        gross = (lim - px) * sgn
        fees = lim * entry_fee + px * fee_x
        trades.append({
            "entry_time": pd.to_datetime(t[T], unit="ms") + pd.Timedelta(minutes=1), "side": side,
            "fill_time": pd.to_datetime(t[jf], unit="ms"), "signal_px": entry,
            "entry": lim, "stop": stop, "target": tp, "rr": abs(lim - tp) / risk, "exit": px, "why": why,
            "exit_time": pd.to_datetime(t[j], unit="ms") + pd.Timedelta(minutes=1),
            "risk_pct": risk / lim * 100, "R_gross": gross / risk, "R": (gross - fees) / risk,
            "maker_entry": entry_fee == maker, "zone": kind, "zone_top": top, "zone_bot": bot,
        })
        busy_until = j
    return pd.DataFrame(trades), pd.DataFrame(missed)
