# Playbook rulebook for the backtest (v5)

v5 = v3 plus the top-down map: mark zones on the 4h and 1h, take the setup level from the 15m, enter on the 5m (wedges: 15m). Rules R-L1b and R-Z below.

v3 = v2 plus R-S1 and R-S2: the RSI line break and the Cipher B dot are both required, as in his screenshots. In v2 any 2 of 4 signals were enough.

## Rule 0: how I make sure the backtest follows the playbook

1. **Every rule below comes from the playbook** and names its Part. Anything I had to add to make code run is marked **(mine)**, and anything I couldn't check is listed at the end.
2. **A trade counts only if it passes every rule.** The backtest rejects a setup at the first rule it fails and counts why (`summary.json`, "rejects").
3. **A second, separate program audits every trade** (`audit_v2.py`). It recalculates RSI, ATR, EMAs, Cipher B, swing points, the 1h range and the daily limits from the raw candles with its own code. It doesn't trust the backtest's own flags. The result must be 0 failures, or the results are not reported.
4. **The audit is tested too:** I plant rule breaks in a copy of the trades and confirm it catches every one.
5. **I look at real trades on charts** for each setup before reporting.

## The rules

| ID | Rule | Playbook |
|---|---|---|
| R-P2.1 | Max 3 trades a day (UTC) | Part 2 |
| R-P2.2 | Stop trading for the day after 2 losses | Part 2 |
| R-P2.3 | Risk 1% of equity per trade; size = risk ÷ stop distance | Part 2 (my note: 0.5–1%) |
| R-L1 | Levels = 15m and 1h swing highs/lows (15m: 4 candles each side, 1h: 3 each side), known before the entry | Parts 3, 4 |
| R-L1b | The setup level is a 15m swing high/low | Part 3 (map 4h → 1h, setup 15m, entry 5m) |
| R-Z | The 15m level (for wedges: the wedge's top or bottom) sits inside a **4h/1h zone**: 2+ different kinds of level, at 2+ different prices, within 0.6 × the 1h ATR. Kinds: 1h/4h swing highs and lows (last 5 / 20 days), 1h 5-day and 4h 20-day range high/low/midline, VRVP POC / mountains / cliff edges (5-day and 20-day profiles), equal 1h highs/lows. **(mine: the exact numbers; set so zones cover about 30% of the range, chosen before looking at results)** | Part 4 |
| R-L3 | Never the middle third of the 1h range (last 5 days). Shorts at the top third or the midline, longs at the bottom third or the midline | Part 4 |
| R-L4 | VRVP POC (last 2 days of 15m) is a target level | Part 4 |
| R-S1 | **RSI trendline break required:** RSI closes beyond its line (for wedges, the line from the first break-side touch) | Part 5 + his screenshots: the break is circled on every chart where he drew an RSI line |
| R-S2 | **Cipher B dot required:** red dot at the top band for shorts, green at the bottom band for longs, from 3 candles before the sweep up to the entry | Part 5 + his screenshots: a dot is there on every chart that shows Cipher B |
| R-S | Divergence and structure shift are extras: they add confidence but can't replace R-S1 or R-S2. RSI being high on its own does **not** count | Parts 5, 11 |
| R-P9.1 | No weekend trades (Sat/Sun UTC) | Part 9 |
| R-P9.3 | Signals must not disagree: no opposite Cipher B dot in the setup window | Part 9 |
| R-P9.4 | Don't chase: entry no more than halfway from the level to the first target | Part 9 |
| R-K | Final target ≥ 0.5% away and ≥ 1.5× the stop; stop ≥ 0.4% | Parts 10, 11 |
| R-T1–T4 | Targets: a level in the way first, then the 50 EMA; after a violent run (≥ 6 ATR in the last hour **(mine)**) the 200 EMA with the 50 EMA as derisk; otherwise the next level | Part 7 |
| R-A1 | Setup A: price left the level (≥ 1.5 ATR **(mine)**) and came back | Setup A step 2 |
| R-A2 | Setup A: a wick sweeps beyond the level | Setup A step 3 |
| R-A3 | Setup A: a 5m candle closes back inside; that close is the entry | Setup A step 3 |
| R-A6 | Setup A: stop just beyond the sweep (+0.1 ATR) | Setup A step 6 |
| R-B1 | Wedge: 5 alternating touches, both lines slope the same way and converge, lines through wicks and never through a body | Setup B |
| R-B2 | Wedge entry ②: RSI closes beyond its line drawn from the first break-side touch | Setup B |
| R-B4 | Wedge: not at the tip (width ≥ 20% of the start) | Setup B (my note) |
| R-B5 | Wedge: stop beyond the opposite line | Setup B |
| R-B6 | Wedge: partials at the higher lows, 200 EMA, POC; max target = measured move from the break | Setup B |
| R-C1 | Setup C: fast run into a level, RSI ≥ 75 (≤ 25 for longs), ≥ 4 ATR from the 50 EMA and ≥ 4 ATR within the last hour **(mine: numbers for "too far, too fast")** | Setup C |
| R-C3 | Setup C: entry at the level (within 0.5 ATR) | Setup C |
| R-M1–M5 | Management: stop first; out on invalidation (level reclaimed for 2 closes, wedge line, RSI back through its line **(mine for every setup: he gave the RSI exit only as an optional wedge exit, "can also exit if the RSI invalidates upward")**); stop to entry after +0.3% or TP1; scale out at the targets; trail above the last lower high after TP1 | Part 8 |
| R-P10.2 | Limit orders for targets (0.02%), market orders for entries, stops and exits (0.05%) | Part 10 |

**(mine), needed to run the code:** one position per coin, 10× leverage cap, levels expire after 3 days (A) or 7 days (C), a trade closes after 1 day (5m) or about 2 days (15m wedge).

## Rules the code cannot check

- **Big news (CPI, NFP, FOMC):** no news calendar is available here. It is a caution I added, not his rule.
- **"I'm calm, not revenge trading":** applies to a person, not code.
- **His judgement:** which level is "major", the liquidation data, how price entered the range, absorption. These need a human eye.
