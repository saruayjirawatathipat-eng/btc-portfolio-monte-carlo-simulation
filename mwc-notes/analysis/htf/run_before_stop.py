# How far a trade ran in its favour before its ORIGINAL stop was hit ("ran" in R and %), from 1m candles.
# Usage: run(rows, '2026-12-27 22:14', side=1, entry=49798.8, stop=49730)  rows = [[open_time_ms, o, h, l, c, vol], ...]
import time, calendar, numpy as np
M = 60000
ms = lambda s: (calendar.timegm(time.strptime(s, '%Y-%m-%d %H:%M')) - 7 * 3600) * 1000  # UTC+7 -> ms UTC
TH = lambda t: time.strftime('%d %b %H:%M', time.gmtime(t / 1000 + 7 * 3600))
def run(rows, entry_time, side, entry, stop, max_hours=48):
    A = np.array(rows); T = A[:, 0]; i0 = np.searchsorted(T, ms(entry_time)); R = abs(entry - stop); best, bt = 0.0, None
    for r in A[i0:]:
        if r[0] > ms(entry_time) + max_hours * 3600000: break
        fav = (r[2] - entry) if side == 1 else (entry - r[3])
        if fav > best: best, bt = fav, r[0]
        if (side == 1 and r[3] <= stop) or (side == -1 and r[2] >= stop):
            return dict(ran_R=best / R, ran_pct=best / entry * 100, peak=TH(bt) if bt else None, stop_hit=TH(r[0]))
    return dict(ran_R=best / R, ran_pct=best / entry * 100, peak=TH(bt) if bt else None, stop_hit=None)
