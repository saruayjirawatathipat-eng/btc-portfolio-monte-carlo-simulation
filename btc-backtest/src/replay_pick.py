"""Pick setups for the blind replay test. Writes the public list (no outcomes) and a private answer key."""
import os, sys, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
m = E.load(f"{root}/data/btc_1m.npz"); S = E.build(m, bias_minutes=240)
kw = dict(zone_types=("rej", "flip", "range"), range_bars=12, range_w=0.010, cb_level=30, require_bias=True)
c = E.candidates(m, S, "short", **kw) + E.candidates(m, S, "long", **kw)
d = E.simulate(m, c, min_rr=1.5, min_risk_pct=0.25)            # market entry, target = origin, no cap
d2 = E.simulate(m, c, min_rr=1.5, min_risk_pct=0.25, tp_cap_R=2.0)
d = d.merge(d2[["entry_time", "R", "why"]].rename(columns={"R": "R_cap2", "why": "why_cap2"}), on="entry_time", how="left")
pool = d[(d.entry_time >= "2025-01-01") & ~((d.entry_time >= "2026-12-13") & (d.entry_time < "2026-12-18"))]
print("pool", len(pool), "avg R", round(pool.R.mean(), 3), "win", round((pool.R > 0).mean() * 100, 1))
pick = pool.sample(40, random_state=7).sort_values("entry_time").reset_index(drop=True)
pick["id"] = [f"S{i+1:02d}" for i in range(len(pick))]
# when the zone was touched (from the candidate tuples)
T_by_time = {pd.to_datetime(m["t"][x[0]], unit="ms") + pd.Timedelta(minutes=1): x for x in c}
touch = []
for et in pick.entry_time:
    x = T_by_time[et]
    touch.append(pd.to_datetime(m["t"][x[5]], unit="ms"))
pick["touch_time"] = touch
pick["kind"] = [T_by_time[et][9] for et in pick.entry_time]
pick["signal_candle"] = pick.entry_time - pd.Timedelta(minutes=1)   # open time of the 1m signal candle
pub = [{"id": r.id, "side": r.side, "signal_utc": r.signal_candle.strftime("%Y-%m-%d %H:%M"),
        "signal_bkk": (r.signal_candle + pd.Timedelta(hours=7)).strftime("%Y-%m-%d %H:%M"),
        "touch_utc": r.touch_time.strftime("%Y-%m-%d %H:%M"),
        "entry": round(r.entry, 1), "stop": round(r.stop, 1), "target": round(r.target, 1), "rr": round(r.rr, 2),
        "stop_pct": round(r.risk_pct, 2), "zone_top": round(r.zone_top, 1), "zone_bot": round(r.zone_bot, 1),
        "zone_kind": r.kind} for r in pick.itertuples()]
json.dump(pub, open(f"{root}/replay/setups.json", "w"), indent=1)
pick[["id", "side", "signal_candle", "entry", "stop", "target", "rr", "kind", "why", "R", "why_cap2", "R_cap2", "exit_time"]] \
    .to_csv(f"{root}/replay/answer_key_PRIVATE.csv", index=False)
print("picked", len(pick), "longs", (pick.side == "long").sum(), "kinds", pick.kind.value_counts().to_dict())
print("sample avg R (hidden from the page)", round(pick.R.mean(), 3), "win", round((pick.R > 0).mean() * 100, 1))
