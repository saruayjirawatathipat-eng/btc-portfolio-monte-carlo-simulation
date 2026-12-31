# Latte's trade log (local copy)

Main journal (permanent): "MWC trade journal" Claude Doc, https://claude.ai/artifact/8qS473xGNoXfwQsMraQeRz
Charts: t1_fig2_5m_entry.png (Figure 1 in the doc), t1_fig3_5m_after.png (Figure 2); trade #2: t2_user_chart.png (figure 1), t2_fig1_1m_trade.png (figure 2); trade #3: t3_user_chart.jpg (figure 1), t3_fig1_1m_trade.png (figure 2); trades #4/#5: t4_t5_user_chart.jpg (figure 1), t4_t5_zec_5m.png (figure 2); trade #6: t6_user_chart.png (figure 1), t6_fig1_5m_trade.png (figure 2), in this folder. Zoomable copies: zoom_gallery.html (the Trade charts page).

| # | Opened (UTC+7) | Market | Setup | Side | Entry | Stop | Risk | Result | Followed rules | Net |
|---|---|---|---|---|---|---|---|---|---|---|
| 6 | 31 Dec 2026 20:55 | BTCUSDT (chart: Binance spot) | Continuation short on a 5m RSI break under the 15m falling trendline | Short | 50,896.72 | 51,077.03 (0.35%) | not recorded | LOSS (stopped 21:31 by the 21:30 spike to 51,123.71) | No (against the 1h; entry at the POC mid-squeeze; green dot 10 min before) | -1R; USDT not recorded |
| 5 | 29 Dec 2026 20:10 | ZECUSDT perp, Bitunix | Mean reversion to the 5m 50 EMA after a close back under the 15:40 high 821.64, against the 15m and 1h | Short | 820.77 | 823.68 (0.35%) | not recorded | LOSS (stopped 20:33 by the 824.67 wick) | No (counter-trend; stop under the 19:50 high) | -1R; USDT not recorded |
| 4 | 29 Dec 2026 19:30 | ZECUSDT perp, Bitunix | Breakout of the falling trendline + 5m BOS 817.22, entered on the retest | Long | 817.29 | 811.95 (0.65%) | not recorded | WIN (closed ~820.77 on a 5m RSI line break, flipped short; TP1/TP hit later at 21:12/21:31) | Partly (exit not by his invalidation rule) | +0.65R; about +5 USDT (user) |
| 3 | 28 Dec 2026 17:09 | BTCUSDT perp, Bitunix | B rising wedge break, 1m (5 touches) under the 15m level 48,434 | Short | ~48,293 (Binance level) | ~48,435 (0.29%) | not recorded | SCRATCH (stop moved to entry at the BE line, confirmed by user) | Partly (7 pass, 4 weak, 2 fail) | ~-0.3 to -0.4R in fees; USDT not recorded |
| 2 | 27 Dec 2026 22:14 | BTCUSDT perp, Bitunix | B falling wedge break, 1m (4 touches), after a sweep of the 22:06 low | Long | ~49,800 | ~49,730 (0.14%) | not recorded | WIN (user's record) | Partly (6 pass, 3 weak, 4 fail) | 2.2:1 before fees, no BE; USDT not recorded |
| 1 | 25 Dec 2026 22:30 | BTCUSDT perp, Bitunix, 10x cross | A deviation (49,200.8 / 49,210.6 15m equal lows) | Long | ~49,270 | 49,087.9 (0.37%) | ~2.38 USDT | WIN (user's first trade) | Partly (user's call) | ~+4 USDT, 2:1 (user's record) |

## Trade #1 key facts
- Size ~0.0099 BTC (margin 49.06 at 10x, ~488 USDT). Opening fee 0.2926 USDT (taker 0.06%, VIP 0).
- Sweep 22:10 wick 49,126, close 49,203. Rule trigger 22:20 (green dot wt -65 + RSI break 38.1 vs 37.1, close 49,361).
  RSI closed back under its line at 22:25 (35.9 vs 36.5) = rule exit. User entered 22:30, after that.
- Rule fails at entry: RSI line lost, no 4h/1h zone (nearest 49,540-49,700), stop 0.37% < 0.4%. Grade C.
- Context: 4h stretched, 1h and 30m fresh red dots pointing down, 15m waiting; only the 5m turned up.
- After entry: worst 49,145 (22:45); TP1 49,400 at 22:56; dip to 49,277 at 00:55 (stop-at-entry would be hit);
  TP2/TP3 at 04:27; high 50,299 at 05:03 (5.7R).
- Lessons: wait for the trigger close and check it holds; read 4h/1h first; 0.4% min stop;
  reduce-only limit TPs; log the management used; grade the process.

## Trade #2 key facts (Binance prices; Bitunix ~25 lower; user's chart axis = New York time)
- Context: 20:32-20:36 crash 49,836 -> 49,258, bounce to 50,145 at 21:40. 5m/15m/1h above 50 and 200 EMA; 4h under its 200 EMA.
- Wedge: upper 21:40 high 50,145 -> 22:10 high 49,833; lower 21:43 low 49,861 -> 22:06 49,787 -> 22:12 49,761.
  Touches: 1 21:40 H, 2 21:43-22:06 L cluster, 3 22:10 H, 4 22:12 L = 4, so not a wedge by his 5-point rule. Apex ~22:19, break at ~84%.
- Sweep: 22:11 close 49,783 under the 22:06 low; 22:12 wick 49,761 (also under the 1m 200 EMA 49,785), close 49,794.
- Trigger 22:13: close 49,826 over the upper line (~49,802); RSI 48 vs line 41 (line 21:39 RSI 77 -> 22:05 50).
  Cipher B: Binance green 22:04 (wt2 -58) only; user's chart green ~22:05/22:10/22:14 near the band.
- Entry 22:14 open = Binance 49,826, at the visible-range POC 49,840-49,850. Never traded lower after entry.
- TP ~49,953 Bitunix (21:49-21:52 lower highs 49,970-49,976) hit 22:28 (high 49,993). Measured move 50,099 (+0.55%) not hit by 22:37.
- Fails: 4 touches, no 4h/1h zone (nearest 49,521-49,684), stop 0.14% < 0.4%, target 0.31% < 0.5%. Grade C.
- Fees per 1,000 USDT: gross +3.07 / -1.41 (2.2:1); market in + market TP 0.7:1; market in + limit TP 0.9:1; limit in + limit TP 1.2:1.
- Still to fill: size, fees and net PnL in USDT from Bitunix.

## Trade #3 key facts (Binance prices read off the user's position tool, +-15; Bitunix ~10-30 lower)
- Context: day high 50,419 (00:53) -> crash low 47,676 (14:45). 4h under 200 EMA; 1h/15m under 50 EMA; 1h green band dot printed 17:00.
- Wedge (Wedge Finder rules, Python copy finds it at 16:27 on Bitunix and Binance; NOT on the user's chart at 18:20: default removal after 50 candles / SL hit, and no entry triangle visible, so likely not loaded): 1 14:35 H 48,126 | 2 14:45 L 47,676 | 3 15:45 H 48,368 | 4 16:10 L 48,157 | 5 16:27 H 48,431. Apex ~17:30, break at ~73%.
- Level: touch 5 under the 15m swing low 48,434 (10:00); 15m highs 48,469 (13:00) / 48,500 (14:00) above.
- Trigger: red band dot 16:29 (68); RSI breaks rising line 16:33; 5m red band dot 16:40; 16:42 close 48,313 under lower line; retest 16:54 48,396 fails.
- Entry 17:09 ~48,293; stop ~48,435 (0.29%); TP ~47,807 = measured move (width 506 from 16:42 close); BE line ~48,129 (+0.34%).
- After: worst 48,363 (17:18, 0.5R); best 48,146 (17:41, +0.30%, 1.03R) at touch-4 lows; back to entry 18:03; 18:12 high 48,455 through the original stop.
- Fails: no 4h/1h zone (none 47,600-48,900), stop < 0.4%. Weak: dot 40 candles before entry, 1m up-cross 17:06 (-47) + 1h green dot, stop 4 pts over the high, 1m 50 EMA above. Grade B.
- Fees per 1,000 USDT: gross +10.06 / -2.94 (3.4:1); market 2.1:1; limit in + limit TP 2.6:1. BE exit -1.20 (market) / -0.80 (limit in) = -0.41R / -0.27R.
- Stop moved to entry at the BE line: confirmed by the user. Still to fill: size, fees, net PnL.
- Bitunix levels: entry ~48,272, stop ~48,420, TP ~47,770, BE ~48,125; touch 5 48,414.4; 10:00 15m low 48,419.1; 17:41 low 48,130; 18:12 high 48,438.

## Trades #4 and #5 key facts (ZEC, Bitunix candles; user's chart axis = New York time; levels read off the chart +-0.05)
- User's lesson (their words): "shouldn't counter trend trade in a mean reversion set up. Better if exhaustion set ups but correct trend. Or else just dont trade."
- #4 long: 18:20 low 810.12; 5m green band dots 18:00/18:15; RSI ~33. 19:25 close 817.62 above the 18:25 high 817.22 (BOS) and the falling trendline from the 11:05 high 832.50. Entry 817.29 (19:30), stop 811.95 (19:00 low 811.92), TP1 826.26, TP 832.28.
  Closed ~820.77 at 20:10 when the 5m RSI closed under the rising line from the 18:15 low (RSI 57); red band dot 20:00. Lowest close after entry 817.84 (19:40), never under 817.22 = not invalidated by his rule. Peak 824.67 at 20:33, dip 816.90 at 20:45 (a stop at entry would have been hit), TP1 826.26 at 21:12, TP 832.28 at 21:31 (1m spike 826.6 -> 852.8, volume ~10x). High 853.22 at 21:33 (+6.73R); 842.00 at 21:48. Stop never hit (as of 21:48).
- #5 short: entry 820.77 (20:10), stop 823.68, TP 817.45 (5m 50 EMA, 1.14R). 15:40 high 821.64: 19:50 close 822.01 above, 19:55 821.13 under, 20:05 822.16 above, 20:10 820.30 under.
  Missing: trend (15m broke up at 19:45, 1h up); stop 0.19 under the 19:50 high 823.87 (his rule: just above the sweep high); RSI max 66, no divergence at entry.
  20:20 close 823.06 back above 821.64 and above the user's falling line from the 19:50 high = invalidation (~-0.8R). 20:33 wick 824.67 hit the stop. A stop above 824.7 would have survived by 0.03 but makes the target 0.85R.
  After: RSI lower highs 66.2/64.7/62.6 vs price higher highs; red band dot 20:35; low 816.90 at 20:45 (target hit 12 min after the stop). Then 853.22 at 21:33: without the stop -11.2R (-7.3R at 21:48).
- VRVP (200 candles): 5m/15m main block 811.6-819.6, thin area, next block 824.4-828.5; 1h/4h POCs 807.5/806.7. Price turned at 824.67 on the next block's bottom edge.
- Still to fill: size, fees and USDT PnL for both. Scripts: ../analysis/zec/.

## Trade #6 key facts (Binance spot = the user's chart feed: 5m EMA50/200 match to the dollar; chart axis = New York time)
- User's thesis: continuation, 15m bearish with a falling trendline, 5m RSI bearish; RSI break down read as exhaustion.
- HTF at 20:55: 5m down (LH 51,084->51,073, LL 50,849->50,821; under flat EMA50 50,976). 15m squeeze: lower highs 51,692 (08:00) -> 51,362 (14:45) -> 51,185 (18:30), higher lows 50,680 (16:15) -> 50,849 (19:15), above rising EMA50 50,793 / EMA200 49,670.
  1h up: above rising EMA50 49,643 (+1.46%/10) and EMA200 48,711; pausing under 51,692. 4h: rally from 47,676 into its 200 EMA 51,091.
- 5m RSI 45 at entry (20:50 close); Cipher B green band dot at 20:45. No exhaustion for a short.
- VRVP (200 candles): 5m/15m/1h one block ~50,780-51,315; 1m/5m POC 50,896/50,900 = entry. Stop inside the block. TP1 50,671.80 below it. Chart's red POC line 50,991.52 (visible range).
- Room: untaken lows 50,821 (0.42R), 50,744 (17:27, 0.85R), 50,680 (1.20R); 15m EMA50 0.57R below.
- Path: 21:00-21:12 up to 51,044 (0.82R against); 21:24 low 50,739.42 (+0.87R, +0.31%, swept the 17:27 low); 21:30 candle spike to 51,123.71, stop hit 21:31 (1m high 51,099.66). 50,964 at 21:36.
- Stop 3.6 above the 20:00 high 51,073.45, under the 15m lower high 51,185. A stop above 51,185: risk ~290, TP1 <0.8R.
- Still to fill: exchange used, size, fees and USDT PnL. Scripts: ../analysis/t6/.

Note: the 1h rising wedge was not part of this trade (user's question about the indicator only), so it was removed from the journal.

## VRVP before each entry (28 Dec analysis; last 200 candles per TF, 120 rows, from 1m candles)
- Data: T1 Binance spot (the user's chart feed then; my 1h POC 47,233 matches their 30m/1h red POC line 47,229.72). T2/T3 Bitunix 1m from fapi.bitunix.com (shape matches the 92.jpg profile; Binance spot did NOT match, POC 47,968 vs ~48,350-48,415).
- T1 long: equal lows 49,205 = bottom edge of the 1h node (49,207) and just inside the 15m node edge (49,171); wick 49,126 / stop 49,088 in the thin area below. Entry 49,270 = bottom edge of the small 1m/5m node. TP1 49,400 just under the main 1m/5m node (49,425-49,441); TP3 49,770 = 5m/15m POC (49,766/49,771).
- T2 long: sweep wick 49,734 = bottom edge of the 15m node (49,734) and 1m node (49,721); stop 49,730 a few points under. Entry 49,799 = 1m/5m POC (49,801/49,803). TP 49,953 in the thin area above the node tops (49,817-49,872).
- T3 short: entry 48,272 inside the 5m/15m/1h node (48,206-48,563), 5m POC 48,316; stop 48,420 inside the same node. 1m: entry at the 1m node bottom edge (48,264), wedge top just over its top edge (48,386). 17:41 low 48,130 = just under the HTF node bottom edge, in the thin area; 1m POC node 47,879-48,015 (POC 47,944) not reached.
- Base rate: 32-38% of prices in each 1m range sit within 0.05% of some 1m/15m/1h node edge, so a single edge touch is weak evidence; T1 had 2 TFs + equal lows together.
- Figure: vrvp_trades_1_3.png in this folder.

## Comparing trades: higher-timeframe (HTF) alignment and how far each ran (data in trade_compare.csv)
Method (keep the same for every new trade so they compare):
- Trend per TF (15m/1h/4h, last closed candle at entry, Binance candles): close vs 50 and 200 EMA, 50 EMA slope over 10 bars, last two confirmed swing highs/lows (pivots k=3). Script: ../analysis/htf/htf.py.
- "With the 1h" = 1h trend on my side, no 1h EMA/level within 1R against me, no fresh opposite 1h Cipher B dot.
- Room = distance to the next untaken 15m/1h swing in my direction, in R.
- Ran = furthest price went my way before the ORIGINAL stop was hit (48h max), in R and %. Script: ../analysis/htf/run_before_stop.py.
| # | Side | 15m | 1h | 4h | With 1h | Room | Ran | Taken |
|---|---|---|---|---|---|---|---|---|
| 1 | long | pullback | up | bounce under 200 EMA | yes | 3.4R / 6.4R | 5.7R (+2.1%) | ~2R |
| 2 | long | up | up | squeeze under 200 EMA | yes | ~6R / ~7R | 9.2R (+1.3%) | 2.2R |
| 3 | short | down | on its 200 EMA + green dot | down | no | 4.4R | 1.0R (+0.3%) | 0 (BE) |
| 4 | long (ZEC) | squeeze | up | lower highs/lows, above both EMAs | yes | 0.8R / 2.85R | 6.7R (+4.4%) so far, stop not hit | +0.65R |
| 5 | short (ZEC) | just broke up | up | lower highs/lows, above both EMAs | no | 1.14R (50 EMA) | 0.35R (+0.13%) | -1R |
| 6 | short (BTC) | squeeze above rising EMAs | up | into its 200 EMA | no | 0.42R / 0.85R / 1.2R | 0.87R (+0.31%) | -1R |
- So far: the 3 trades with the 1h ran 5.7R, 9.2R and 6.7R so far (#4 closed early; its stop hasn't been hit); the 3 against it ran 1.0R, 0.35R and 0.87R. 6 trades only: a pattern to watch, not proof.
- MWC: "counter-trend = smaller and higher risk" [said V9].
- Open offer: tag the 52 v5 backtest trades with/against the 1h and compare how far they ran.
