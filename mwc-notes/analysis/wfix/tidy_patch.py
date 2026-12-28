import sys
src = open(sys.argv[1]).read()
def rep(old, new, n=1):
    global src
    c = src.count(old)
    assert c == n, (c, old[:80])
    src = src.replace(old, new)

# ---- inputs
rep('keepN    = input.int(2, "Finished wedges to keep on the chart", minval=0, maxval=50, group="Wedge", display=display.none)\n', '')
rep('showWedge = input.bool(true, "Show wedge lines and numbers", group="Display", display=display.none)\n',
'''showLines = input.bool(true, "Show wedge lines", group="Display", tooltip="Untick to hide the lines. Wedges are still found, and the entry triangles and alerts still work.", display=display.none)
showNums  = input.bool(true, "Show touch numbers (1-5)", group="Display", display=display.none)
''')
rep('showSig   = input.bool(true, "Show entry triangles", group="Display", display=display.none)\n',
'''showSig   = input.bool(true, "Show entry triangles", group="Display", display=display.none)
doneMode  = input.string("When its TP or SL is hit", "Remove a wedge after it breaks", options=["When its TP or SL is hit", "After N candles", "As soon as it breaks", "Keep it"], group="Display", tooltip="Clears old wedges off the chart. The lines, numbers and RSI divergence line go; the entry triangle stays. 'When its TP or SL is hit' also removes it after N candles if neither is hit. Applies to the higher-timeframe wedge too.", display=display.none)
doneBars  = input.int(50, "N candles", minval=1, maxval=1000, group="Display", tooltip="Counted in candles of the wedge's own timeframe (HTF candles for the higher-timeframe wedge).", display=display.none)
keepN     = input.int(2, "Most broken wedges kept on the chart", minval=0, maxval=50, group="Display", tooltip="The oldest goes first when there are more. 0 = remove each wedge as soon as it breaks.", display=display.none)
''')

# ---- chart-timeframe drawing: storage of broken wedges
rep('''var array<label> wLabels    = array.new<label>()
var array<line>  doneLines  = array.new<line>()
var array<label> doneLabels = array.new<label>()
var int drawnId = -1
''', '''var array<label> wLabels    = array.new<label>()
var int drawnId = -1

// a wedge that has broken, kept on the chart until the "Remove a wedge after it breaks" rule removes it
type Done
    line a
    line b
    line d
    array<label> labs
    int   side      // -1 short (rising wedge), 1 long (falling wedge)
    float sl
    float tp
    int   brk       // bar of the break
var array<Done> doneW = array.new<Done>()

delDone(Done x) =>
    if not na(x.a)
        line.delete(x.a)
    if not na(x.b)
        line.delete(x.b)
    if not na(x.d)
        line.delete(x.d)
    for lb in x.labs
        label.delete(lb)
''')
rep('''    if showWedge
        aLine := line.new(wX1, wY1, bar_index, aNow, color=wc, width=2, force_overlay=true)
        bLine := line.new(wX2, wY2, bar_index, bNow, color=wc, width=2, force_overlay=true)
        for q = 0 to 4
''', '''    if showLines
        aLine := line.new(wX1, wY1, bar_index, aNow, color=wc, width=2, force_overlay=true)
        bLine := line.new(wX2, wY2, bar_index, bNow, color=wc, width=2, force_overlay=true)
    if showNums
        for q = 0 to 4
''')
rep('''if wAct and not na(aLine)
    line.set_xy2(aLine, bar_index, aNow)
    line.set_xy2(bLine, bar_index, bNow)
    if array.size(wLabels) == 5
''', '''if wAct
    if not na(aLine)
        line.set_xy2(aLine, bar_index, aNow)
        line.set_xy2(bLine, bar_index, bNow)
    if array.size(wLabels) == 5
''')
rep('''    // keep only the last keepN finished wedges
    array.push(doneLines, aLine)
    array.push(doneLines, bLine)
    array.push(doneLines, dLine)
    for lb in wLabels
        array.push(doneLabels, lb)
    array.clear(wLabels)
    while array.size(doneLines) > keepN * 3
        line old = array.shift(doneLines)
        if not na(old)
            line.delete(old)
    while array.size(doneLabels) > keepN * 5
        label oldLb = array.shift(doneLabels)
        if not na(oldLb)
            label.delete(oldLb)
    aLine := na
''', '''    // the broken wedge stays on the chart until the removal rule below takes it away
    array.push(doneW, Done.new(aLine, bLine, dLine, array.copy(wLabels), wSig, sSl, sTp, bar_index))
    array.clear(wLabels)
    aLine := na
''')
rep('''if wSt == 3
    clearCurrent(aLine, bLine, dLine, wLabels)
    aLine := na
    bLine := na
    dLine := na
''', '''if wSt == 3
    clearCurrent(aLine, bLine, dLine, wLabels)
    aLine := na
    bLine := na
    dLine := na

// ---------- remove broken wedges (closed candles decide)
if barstate.isconfirmed and array.size(doneW) > 0
    for q = array.size(doneW) - 1 to 0
        Done x = array.get(doneW, q)
        int  age = bar_index - x.brk
        bool hit = age > 0 and (x.side == -1 ? (low <= x.tp or high >= x.sl) : (high >= x.tp or low <= x.sl))
        bool gone = switch doneMode
            "When its TP or SL is hit" => hit or age >= doneBars
            "After N candles"          => age >= doneBars
            "As soon as it breaks"     => true
            => false
        if gone
            delDone(x)
            array.remove(doneW, q)
while array.size(doneW) > keepN
    delDone(array.shift(doneW))
''')

# ---- HTF wrapper: also return the stop and target of the latest break
rep('''    float p5 = priceAt(ty, 4)
    [hs[1], wid[1], wf[1], wu[1], t1[1], y1[1], aMs[1], t2[1], y2[1], bMs[1], c1[1], c2[1], c3[1], c4[1], c5[1], p1[1], p2[1], p3[1], p4[1], p5[1]]
''', '''    float p5 = priceAt(ty, 4)
    var float bSl = na
    var float bTp = na
    if st == 2
        bSl := sl
        bTp := tp
    [hs[1], wid[1], wf[1], wu[1], t1[1], y1[1], aMs[1], t2[1], y2[1], bMs[1], c1[1], c2[1], c3[1], c4[1], c5[1], p1[1], p2[1], p3[1], p4[1], p5[1], bSl[1], bTp[1]]
''')
rep('[hSt, hId, hFam, hU, hT1, hY1, hSA, hT2, hY2, hSB, hc1, hc2, hc3, hc4, hc5, hp1, hp2, hp3, hp4, hp5] = request.security(',
    '[hSt, hId, hFam, hU, hT1, hY1, hSA, hT2, hY2, hSB, hc1, hc2, hc3, hc4, hc5, hp1, hp2, hp3, hp4, hp5, hSl, hTp] = request.security(')
rep('''var int hDrawnId = -1
''', '''var int hDrawnId = -1
var bool  hDone = false     // the drawn HTF wedge has broken
var int   hSide = 0
var float hSlD  = na
var float hTpD  = na
var int   hBrkT = na
''')
rep('''    array.clear(hLabels)
    hALine := line.new(hT1, hY1, time, hANow, xloc=xloc.bar_time, color=hc, width=4, force_overlay=true)
    hBLine := line.new(hT2, hY2, time, hBNow, xloc=xloc.bar_time, color=hc, width=4, force_overlay=true)
    array<int>   hts = array.from(hc1, hc2, hc3, hc4, hc5)
    array<float> hys = array.from(hp1, hp2, hp3, hp4, hp5)
    for q = 0 to 4
        // touches alternate: 1, 3, 5 on touch 1's line
        bool isHigh = (q % 2 == 0) == (hU == 1)
        label hl = label.new(array.get(hts, q), array.get(hys, q), "H" + str.tostring(q + 1), xloc=xloc.bar_time, style=isHigh ? label.style_label_down : label.style_label_up, color=hc, textcolor=color.white, size=size.small, force_overlay=true)
        array.push(hLabels, hl)
    hDrawnId := hId

if htfOn and hSt == 1 and not na(hALine)
    line.set_xy2(hALine, time, hANow)
    line.set_xy2(hBLine, time, hBNow)
    if array.size(hLabels) == 5
''', '''    array.clear(hLabels)
    hALine := na
    hBLine := na
    if showLines
        hALine := line.new(hT1, hY1, time, hANow, xloc=xloc.bar_time, color=hc, width=4, force_overlay=true)
        hBLine := line.new(hT2, hY2, time, hBNow, xloc=xloc.bar_time, color=hc, width=4, force_overlay=true)
    if showNums
        array<int>   hts = array.from(hc1, hc2, hc3, hc4, hc5)
        array<float> hys = array.from(hp1, hp2, hp3, hp4, hp5)
        for q = 0 to 4
            // touches alternate: 1, 3, 5 on touch 1's line
            bool isHigh = (q % 2 == 0) == (hU == 1)
            label hl = label.new(array.get(hts, q), array.get(hys, q), "H" + str.tostring(q + 1), xloc=xloc.bar_time, style=isHigh ? label.style_label_down : label.style_label_up, color=hc, textcolor=color.white, size=size.small, force_overlay=true)
            array.push(hLabels, hl)
    hDrawnId := hId
    hDone := false

if htfOn and hSt == 1
    if not na(hALine)
        line.set_xy2(hALine, time, hANow)
        line.set_xy2(hBLine, time, hBNow)
    if array.size(hLabels) == 5
''')
rep('''    hALine := na
    hBLine := na
    hDrawnId := -1

bool hActive''', '''    hALine := na
    hBLine := na
    hDrawnId := -1
    hDone := false

bool hActive''')
rep('''bool htfBroke   = htfOn and hSt == 2 and hSt[1] == 1
''', '''bool htfBroke   = htfOn and hSt == 2 and hSt[1] == 1

// ---------- remove the HTF wedge after it breaks (same rule as the chart wedge; N counted in HTF candles)
if htfBroke and hDrawnId != -1
    hDone := true
    hSide := hFam
    hSlD  := hSl
    hTpD  := hTp
    hBrkT := time
if hDone and hDrawnId != -1 and barstate.isconfirmed
    bool hOld = time - hBrkT >= doneBars * timeframe.in_seconds(htfReq) * 1000.0
    bool hHit = time > hBrkT and (hSide == -1 ? (low <= hTpD or high >= hSlD) : (high >= hTpD or low <= hSlD))
    bool hGone = switch doneMode
        "When its TP or SL is hit" => hHit or hOld
        "After N candles"          => hOld
        "As soon as it breaks"     => true
        => keepN == 0
    if hGone
        if not na(hALine)
            line.delete(hALine)
        if not na(hBLine)
            line.delete(hBLine)
        for lb in hLabels
            label.delete(lb)
        array.clear(hLabels)
        hALine := na
        hBLine := na
        hDrawnId := -1
        hDone := false
''')
open(sys.argv[2], 'w').write(src)
print('patched OK')
