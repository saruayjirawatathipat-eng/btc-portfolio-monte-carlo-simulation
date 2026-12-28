"""Deeper look at the best variant: stability, sides, years, stop size and fee levels."""
import os, sys, json, itertools
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
res = pd.read_csv(f"{root}/results/variants.csv")
top = res[(res.bias == "4h") & (res.trigger == "both") & (res.cipher_b == "30") & (res.zone_confirm == 3)
          & (res.min_rr == 2.0) & (res.buffer == 0.0) & (res.min_stop_pct == 0.25)]
print(top[["part", "trades", "win_rate", "avg_rr", "avg_R_gross", "avg_R", "profit_factor", "max_dd_R"]].to_string())

m = E.load(f"{root}/data/btc_1m.npz")
S = E.build(m, bias_minutes=240)
cands = E.candidates(m, S, "short", cb_level=30, zone_R=3) + E.candidates(m, S, "long", cb_level=30, zone_R=3)
fees = {"Bitunix list (taker 0.06 / maker 0.02)": (0.0006, 0.0002),
        "30% fee discount": (0.00042, 0.00014),
        "no fees (gross)": (0.0, 0.0)}
rows = []
for mrisk, (fname, (tk, mk)) in itertools.product((0.25, 0.35, 0.5, 0.7), fees.items()):
    df = E.simulate(m, cands, min_rr=2.0, min_risk_pct=mrisk, taker=tk, maker=mk, slip=0.0002 if tk else 0.0)
    st = E.stats(df)
    oos = E.stats(df[df.entry_time >= pd.Timestamp("2024-01-01")])
    rows.append({"min_stop_%": mrisk, "fees": fname, "trades": st["trades"], "win%": st["win_rate"],
                 "avg_R": st["avg_R"], "PF": st["profit_factor"], "OOS_avg_R": oos["avg_R"], "OOS_trades": oos["trades"],
                 "max_dd_R": st["max_dd_R"]})
print(pd.DataFrame(rows).to_string())
df = E.simulate(m, cands, min_rr=2.0, min_risk_pct=0.25)
df["year"] = df.entry_time.dt.year
print(df.groupby(["year"]).agg(trades=("R", "size"), avg_R=("R", "mean"), gross=("R_gross", "mean"), win=("R", lambda r: (r > 0).mean())).round(3).to_string())
print(df.groupby("side").agg(trades=("R", "size"), avg_R=("R", "mean"), gross=("R_gross", "mean")).round(3).to_string())
print(df.groupby("why").size())
