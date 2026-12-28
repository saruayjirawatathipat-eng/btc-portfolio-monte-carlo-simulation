import numpy as np
rng = np.random.default_rng(11); START, GOAL, RR, RUNS, MONTHS = 10_000.0, 1_000_000.0, 2.0, 4000, 48
def run(risk, E, per_m):
    n = per_m * MONTHS; p = (1 + E) / (1 + RR)
    lw, ll = np.log1p(risk * RR), np.log1p(-risk)
    lb = np.log(START) + np.cumsum(np.where(rng.random((RUNS, n)) < p, lw, ll), axis=1)
    hit = lb >= np.log(GOAL); reached = hit.any(1); first = np.where(reached, hit.argmax(1), n)
    peak = np.maximum.accumulate(np.maximum(lb, np.log(START)), axis=1)
    dd50 = np.array([(lb[i, :first[i] + 1] - peak[i, :first[i] + 1] <= np.log(0.5)).any() for i in range(RUNS)])
    months = (first[reached] + 1) / per_m
    y1 = np.exp(np.median(lb[:, 12 * per_m - 1]))
    return reached.mean(), (np.median(months) if reached.mean() >= 0.5 else None), dd50.mean(), y1, (lb[:, 12 * per_m - 1] < np.log(START)).mean()
print('need per month for 100x in 4 years:', f'{100 ** (1 / 48) - 1:.1%}', '| in 3 years:', f'{100 ** (1 / 36) - 1:.1%}')
for risk, E, per_m in ((0.01, 0.0, 60), (0.05, 0.0, 60), (0.05, -0.1, 60)):
    r, m, dd, y1, below = run(risk, E, per_m)
    print(f"risk {risk:.0%} | +{E}R | {per_m}/month | reach $1M in 4y: {r:.0%} | median months to $1M: {m if m is None else round(m)} | 50% crash on the way: {dd:.0%} | median after 1y ${y1:,.0f} | below $10k after 1y {below:.0%}")
