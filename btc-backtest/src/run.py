"""Run the strategy over 2020-2026 with all variants; write results/variants.csv and trade lists."""
import os, sys, time, json, itertools
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(f"{root}/results", exist_ok=True)
m = E.load(f"{root}/data/btc_1m.npz")
SPLIT = pd.Timestamp("2024-01-01")   # in-sample 2020-2023, out-of-sample 2024-2026
t0 = time.time()
sig = {b: E.build(m, bias_minutes=b) for b in (240, 60)}
print("signals", round(time.time() - t0), "s", flush=True)

rows, keep = [], {}
for bias, mode, cb, zr in itertools.product((240, 60), ("both", "rsi_only"), (None, 30, 45), (1, 3)):
    cands = []
    for side in ("short", "long"):
        cands += E.candidates(m, sig[bias], side, mode=mode, cb_level=cb, zone_R=zr)
    for min_rr, buf, mrisk in itertools.product((1.0, 1.5, 2.0), (0.0, 0.5), (0.15, 0.25)):
        df = E.simulate(m, cands, min_rr=min_rr, buffer_atr=buf, min_risk_pct=mrisk)
        key = dict(bias=f"{bias//60}h", trigger=mode, cipher_b=cb or "off", zone_confirm=zr, min_rr=min_rr,
                   buffer=buf, min_stop_pct=mrisk)
        parts = {"all": df}
        if len(df):
            parts.update({"in_2020_23": df[df.entry_time < SPLIT], "out_2024_26": df[df.entry_time >= SPLIT],
                          "short": df[df.side == "short"], "long": df[df.side == "long"]})
        for part, d in parts.items():
            rows.append({**key, "part": part, **E.stats(d)})
        keep[json.dumps(key)] = df
    print(bias, mode, cb, zr, "done", round(time.time() - t0), "s", flush=True)

res = pd.DataFrame(rows)
res.to_csv(f"{root}/results/variants.csv", index=False)
pd.to_pickle(keep, f"{root}/results/all_trades.pkl")
a = res[res.part == "all"].sort_values("avg_R", ascending=False)
print(a.head(12).to_string())
print(a.tail(5).to_string())
