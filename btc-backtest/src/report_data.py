"""Numbers for the report page: filter steps, fee levels, equity curves, years, validation trades."""
import os, sys, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
m = E.load(f"{root}/data/btc_1m.npz"); S = E.build(m, bias_minutes=240)
OOS = pd.Timestamp("2024-01-01")
def run(mode="both", cb=None, zr=3, min_rr=2.0, cap=None, mr=0.25, fees=True):
    c = E.candidates(m, S, "short", mode=mode, cb_level=cb, zone_R=zr) + E.candidates(m, S, "long", mode=mode, cb_level=cb, zone_R=zr)
    kw = {} if fees else dict(taker=0, maker=0, slip=0)
    return E.simulate(m, c, min_rr=min_rr, tp_cap_R=cap, min_risk_pct=mr, **kw)
steps = [("5m RSI break only", dict(mode="rsi_only", zr=1)),
         ("+ 1m CISD (both triggers)", dict(mode="both", zr=1)),
         ("+ Cipher B dot (wave ≥ 30)", dict(mode="both", cb=30, zr=1)),
         ("+ zone confirmed by 3 candles", dict(mode="both", cb=30, zr=3)),
         ("+ stop ≥ 0.35%, target capped at 2R", dict(mode="both", cb=30, zr=3, cap=2.0, mr=0.35))]
out = {"steps": []}
for name, kw in steps:
    g, n = run(**kw, fees=False), run(**kw)
    out["steps"].append({"name": name, "trades": len(n), "gross": round(g.R.mean(), 3), "net": round(n.R.mean(), 3),
                         "win": round((n.R > 0).mean() * 100, 1), "oos_gross": round(g[g.entry_time >= OOS].R.mean(), 3),
                         "oos_net": round(n[n.entry_time >= OOS].R.mean(), 3)})
best = dict(mode="both", cb=30, zr=3, cap=2.0, mr=0.35)
g, n = run(**best, fees=False), run(**best)
st = E.stats(n); sg = E.stats(g)
out["best"] = {"net": st, "gross": sg, "oos_net": E.stats(n[n.entry_time >= OOS]), "oos_gross": E.stats(g[g.entry_time >= OOS]),
               "short_net": round(n[n.side == "short"].R.mean(), 3), "long_net": round(n[n.side == "long"].R.mean(), 3),
               "short_gross": round(g[g.side == "short"].R.mean(), 3), "long_gross": round(g[g.side == "long"].R.mean(), 3),
               "avg_fee_R": round((g.R - n.R).mean(), 3) if len(g) == len(n) else None}
out["curve"] = {"t": [str(x)[:10] for x in n.entry_time], "net": np.round(n.R.cumsum().values, 2).tolist(),
                "gross": np.round(g.R.cumsum().values, 2).tolist() if len(g) == len(n) else []}
n["year"] = n.entry_time.dt.year; g["year"] = g.entry_time.dt.year
out["years"] = [{"year": int(y), "trades": int((n.year == y).sum()), "net": round(n[n.year == y].R.sum(), 1),
                 "gross": round(g[g.year == y].R.sum(), 1)} for y in sorted(n.year.unique())]
fl = []
for name, tk, mk in (("Bitunix list: taker 0.06%, maker 0.02%", .0006, .0002), ("30% discount", .00042, .00014),
                     ("Maker entries: limit order at entry, 0.02%", None, None), ("No fees", 0, 0)):
    c = E.candidates(m, S, "short", cb_level=30, zone_R=3) + E.candidates(m, S, "long", cb_level=30, zone_R=3)
    if tk is None:   # entry as a resting limit order (maker), stop still a market order
        d = E.simulate(m, c, min_rr=2.0, tp_cap_R=2.0, min_risk_pct=0.35, taker=.0006, maker=.0002)
        d["R"] = d.R + (.0006 - .0002) * d.entry / (d.risk_pct / 100 * d.entry)
    else:
        d = E.simulate(m, c, min_rr=2.0, tp_cap_R=2.0, min_risk_pct=0.35, taker=tk, maker=mk, slip=.0002 if tk else 0)
    fl.append({"name": name, "avg_R": round(d.R.mean(), 3), "total_R": round(d.R.sum(), 1)})
out["fees"] = fl
v = run(mode="both", cb=None, zr=3, min_rr=1.0, mr=0.0)
vv = v[(v.entry_time >= "2026-12-13") & (v.entry_time < "2026-12-15")]
out["validation"] = vv[["entry_time", "side", "entry", "stop", "target", "rr", "why", "R"]].astype(str).to_dict("records")
n.to_csv(f"{root}/results/trades_best.csv", index=False)
json.dump(out, open(f"{root}/results/report.json", "w"), indent=1, default=str)
print(json.dumps({k: out[k] for k in ("steps", "fees", "years")}, indent=1, default=str)); print(out["best"])
