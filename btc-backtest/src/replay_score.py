"""Score the blind replay test: python3 -I replay_score.py answers.json
answers.json = a list of {id, decision, reasons, note} (from the page's database)."""
import sys, json, os
import pandas as pd
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
key = pd.read_csv(f"{root}/replay/answer_key_PRIVATE.csv")
ans = pd.DataFrame(json.load(open(sys.argv[1])))
d = key.merge(ans[["id", "decision", "reasons", "note"]], on="id", how="left").fillna({"decision": "none"})
for col in ("R", "R_cap2"):
    print(f"\n== result per trade ({'target = origin' if col == 'R' else 'target capped at 2R'}), after Bitunix list fees ==")
    g = d.groupby("decision")[col].agg(n="size", avg_R="mean", total_R="sum", win=lambda r: (r > 0).mean() * 100).round(2)
    print(g.to_string()); print("all setups:", round(d[col].mean(), 3))
# reasons on skipped setups vs result
rs = d[d.decision == "skip"].explode("reasons")
if len(rs):
    print("\n== skip reasons: how those skipped setups would have done ==")
    print(rs.groupby("reasons").R.agg(n="size", avg_R="mean").round(2).to_string())
d.to_csv(f"{root}/replay/scored.csv", index=False)
