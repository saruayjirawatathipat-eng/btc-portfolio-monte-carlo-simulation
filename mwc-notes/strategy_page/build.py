"""Builds index.html: the strategy explained with drawn figures."""
import os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")

def Y(p, lo, hi, top, h):            # price -> y
    return top + (hi - p) / (hi - lo) * h

def candles(x0, dx, bars, lo, hi, top, h, w=None, cls=""):
    w = w or dx * 0.6
    s = []
    for i, (o, hh, ll, c) in enumerate(bars):
        x = x0 + i * dx
        yo, yc, yh, yl = (Y(v, lo, hi, top, h) for v in (o, c, hh, ll))
        k = "bull" if c >= o else "bear"
        s.append(f'<line class="wick" x1="{x:.1f}" y1="{yh:.1f}" x2="{x:.1f}" y2="{yl:.1f}"/>')
        s.append(f'<rect class="{k} {cls}" x="{x - w/2:.1f}" y="{min(yo, yc):.1f}" width="{w:.1f}" height="{max(abs(yc - yo), 1.2):.1f}"/>')
    return "".join(s)

def poly(pts, cls):
    return f'<polyline class="{cls}" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + '"/>'

def text(x, y, t, cls="lab", anchor="start"):
    return f'<text class="{cls}" x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}">{t}</text>'

ARROW = '<defs><marker id="{id}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="currentColor"/></marker></defs>'

# ------------------------------------------------------------------ hero: the cascade (short shown)
def hero():
    W, H = 1200, 400
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="The top-down cascade: 4h RSI break sets the side, 30m lower highs confirm it, price pulls back into a 15m zone, and the entry comes on a 5m RSI break plus a 1m CISD, with the stop above the push high and the target at its origin low.">',
         ARROW.format(id="ah")]
    px = [20, 315, 610, 905]; pw = 275; top = 70; ph = 250
    heads = [("1", "4h", "Pick the side"), ("2", "30m", "Confirm the trend"), ("3", "15m", "Mark the zone"), ("4", "5m + 1m", "Time the entry")]
    for i, (n, tf, what) in enumerate(heads):
        x = px[i]
        s.append(f'<rect class="panel" x="{x}" y="20" width="{pw}" height="{H - 40}" rx="14"/>')
        s.append(text(x + 18, 48, f"{n} · {tf}", "h"))
        s.append(text(x + 18, 70, what, "sub"))
        if i < 3:
            s.append(f'<line class="arr" x1="{x + pw + 4}" y1="{H/2}" x2="{px[i+1] - 4}" y2="{H/2}" marker-end="url(#ah)"/>')
    # panel 1: 4h RSI rising line broken
    x = px[0]; r = [40, 47, 44, 52, 49, 57, 54, 60, 52, 45, 41]
    pts = [(x + 25 + k * 23, Y(v, 30, 70, 110, 200)) for k, v in enumerate(r)]
    s.append(f'<line class="band" x1="{x+20}" y1="{Y(50,30,70,110,200):.1f}" x2="{x+pw-20}" y2="{Y(50,30,70,110,200):.1f}"/>')
    s.append(poly(pts, "rsi"))
    a, b = pts[2], pts[6]; m = (b[1] - a[1]) / (b[0] - a[0])
    xe1 = x + pw - 15
    s.append(f'<line class="tl" x1="{a[0]-30:.1f}" y1="{a[1]-30*m:.1f}" x2="{xe1:.1f}" y2="{a[1]+(xe1-a[0])*m:.1f}"/>')
    s.append(f'<circle class="hit" cx="{pts[8][0]:.1f}" cy="{pts[8][1]:.1f}" r="7"/>')
    s.append(text(x + 18, 345, "RSI closes below its", "small")); s.append(text(x + 18, 362, "rising line → shorts only", "small"))
    s.append(text(x + pw - 18, 100, "RSI", "tiny", "end"))
    # panel 2: 30m lower highs / lower lows + falling price line
    x = px[1]; zz = [100, 80, 92, 70, 85, 62, 74]
    pts = [(x + 25 + k * 38, Y(v, 55, 105, 100, 220)) for k, v in enumerate(zz)]
    s.append(poly(pts, "price"))
    s.append(f'<line class="tl" x1="{pts[0][0]-5:.1f}" y1="{pts[0][1]-4:.1f}" x2="{pts[6][0]+15:.1f}" y2="{pts[6][1]-28:.1f}"/>')
    for k, lab in ((2, "LH"), (4, "LH"), (3, "LL"), (5, "LL")):
        up = lab == "LH"
        s.append(text(pts[k][0], pts[k][1] + (-10 if up else 20), lab, "tag", "middle"))
    s.append(text(x + 18, 345, "Lower highs and lower lows,", "small")); s.append(text(x + 18, 362, "no close above the last LH", "small"))
    # panel 3: 15m zone (prior rejection) and the pullback into it
    x = px[2]
    bars = [(80, 86, 79, 85), (85, 97, 84, 88), (88, 89, 80, 81), (81, 82, 72, 74), (74, 75, 66, 68), (68, 72, 66, 71), (71, 78, 70, 77), (77, 85, 76, 84), (84, 90, 83, 86)]
    lo, hi, t0, hh = 60, 100, 100, 220
    s.append(f'<rect class="zone" x="{x+35}" y="{Y(97,lo,hi,t0,hh):.1f}" width="{pw-55}" height="{Y(88,lo,hi,t0,hh)-Y(97,lo,hi,t0,hh):.1f}"/>')
    s.append(candles(x + 45, 26, bars, lo, hi, t0, hh))
    s.append(text(x + pw - 22, Y(97,lo,hi,t0,hh) - 6, "zone", "tag", "end"))
    s.append(text(x + 18, 345, "Old rejection or VRVP node:", "small")); s.append(text(x + 18, 362, "wait for price to come back", "small"))
    # panel 4: trigger + plan
    x = px[3]
    bars = [(70, 72, 66, 71), (71, 75, 70, 74), (74, 79, 73, 78), (78, 84, 77, 83), (83, 86, 79, 80), (80, 81, 66, 67)]
    lo, hi, t0, hh = 40, 92, 90, 230
    ent, stp, tgt = 67, 86, 46
    ex = x + 40 + 5 * 30
    s.append(f'<rect class="risk" x="{ex}" y="{Y(stp,lo,hi,t0,hh):.1f}" width="44" height="{Y(ent,lo,hi,t0,hh)-Y(stp,lo,hi,t0,hh):.1f}"/>')
    s.append(f'<rect class="reward" x="{ex}" y="{Y(ent,lo,hi,t0,hh):.1f}" width="44" height="{Y(tgt,lo,hi,t0,hh)-Y(ent,lo,hi,t0,hh):.1f}"/>')
    s.append(f'<line class="openline" x1="{x+30}" y1="{Y(70,lo,hi,t0,hh):.1f}" x2="{ex}" y2="{Y(70,lo,hi,t0,hh):.1f}"/>')
    s.append(candles(x + 40, 30, bars, lo, hi, t0, hh))
    s.append(text(ex + 50, Y(stp,lo,hi,t0,hh) + 4, "stop", "tiny"))
    s.append(text(ex + 50, Y(ent,lo,hi,t0,hh) + 4, "entry", "tiny"))
    s.append(text(ex + 50, Y(tgt,lo,hi,t0,hh) + 4, "target", "tiny"))
    s.append(text(x + 18, 345, "5m RSI break + 1m CISD,", "small")); s.append(text(x + 18, 362, "enter on the second one", "small"))
    s.append("</svg>")
    return "".join(s)

# ------------------------------------------------------------------ step 1: side and structure
def fig_direction():
    W, H = 1000, 360
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Left: the 4h RSI breaks below its rising trendline, which makes the side short. Right: the 30m makes lower highs and lower lows under a falling trendline, and the RSI is under its own falling line.">', ARROW.format(id="a1")]
    # left: 4h RSI
    s.append(f'<rect class="panel" x="10" y="10" width="480" height="{H-20}" rx="14"/>')
    s.append(text(30, 40, "4h RSI: the side", "h"))
    r = [38, 46, 42, 50, 47, 55, 52, 59, 63, 56, 49, 44, 40]
    pts = [(40 + k * 34, Y(v, 25, 75, 70, 230)) for k, v in enumerate(r)]
    for lv in (70, 50, 30):
        y = Y(lv, 25, 75, 70, 230); s.append(f'<line class="band" x1="30" y1="{y:.1f}" x2="470" y2="{y:.1f}"/>'); s.append(text(476, y + 4, str(lv), "tiny", "end"))
    s.append(poly(pts, "rsi"))
    a, b = pts[2], pts[6]; m = (b[1] - a[1]) / (b[0] - a[0])
    s.append(f'<line class="tl" x1="{a[0]-20:.1f}" y1="{a[1]-20*m:.1f}" x2="{a[0]+330:.1f}" y2="{a[1]+330*m:.1f}"/>')
    for k in (2, 4, 6):
        s.append(f'<circle class="touch" cx="{pts[k][0]:.1f}" cy="{pts[k][1]:.1f}" r="4"/>')
    s.append(f'<circle class="hit" cx="{pts[10][0]:.1f}" cy="{pts[10][1]:.1f}" r="8"/>')
    s.append(text(pts[10][0] - 12, pts[10][1] + 28, "close below the line", "tag", "end"))
    s.append(text(30, 275, "Rising line through the RSI lows. A 4h close below it", "small"))
    s.append(text(30, 294, "= momentum turned down → only look for shorts.", "small"))
    s.append(text(30, 318, "Staying under a falling RSI line says the same thing.", "small"))
    # right: 30m structure
    s.append(f'<rect class="panel" x="510" y="10" width="480" height="{H-20}" rx="14"/>')
    s.append(text(530, 40, "30m price: structure (SST)", "h"))
    zz = [104, 82, 96, 74, 89, 66, 81, 60]
    pts = [(545 + k * 58, Y(v, 52, 110, 70, 190)) for k, v in enumerate(zz)]
    s.append(poly(pts, "price"))
    s.append(f'<line class="tl" x1="{pts[0][0]-10:.1f}" y1="{pts[0][1]-6:.1f}" x2="{pts[6][0]+40:.1f}" y2="{pts[6][1]-6+ (pts[6][1]-pts[0][1])*40/(pts[6][0]-pts[0][0]):.1f}"/>')
    for k, lab in ((0, "H"), (2, "LH"), (4, "LH"), (6, "LH"), (1, "L"), (3, "LL"), (5, "LL"), (7, "LL")):
        up = lab.endswith("H")
        s.append(text(pts[k][0], pts[k][1] + (-11 if up else 21), lab, "tag", "middle"))
    y = Y(81, 52, 110, 70, 190)
    s.append(f'<line class="openline" x1="{pts[6][0]+12:.1f}" y1="{y:.1f}" x2="975" y2="{y:.1f}"/>')
    s.append(text(975, y + 18, "last LH", "tiny", "end"))
    s.append(text(530, 294, "Lower highs and lower lows under a falling line, and the", "small"))
    s.append(text(530, 313, "30m RSI under its own falling line. A close above the", "small"))
    s.append(text(530, 332, "last LH ends the trend.", "small"))
    s.append("</svg>")
    return "".join(s)

# ------------------------------------------------------------------ step 2: three zone types
def fig_zones():
    W, H = 1050, 330
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Three zone types: a prior rejection box from the candle body to its wick high; a range where price spent hours, with a thick volume node; and a zone right at the edge where volume drops off.">']
    pw = 330
    # a) rejection
    x = 10
    s.append(f'<rect class="panel" x="{x}" y="10" width="{pw}" height="{H-20}" rx="14"/>')
    s.append(text(x + 20, 40, "a. Prior rejection", "h"))
    bars = [(78, 84, 77, 83), (83, 96, 82, 86), (86, 87, 79, 80), (80, 81, 71, 72), (72, 74, 68, 73), (73, 80, 72, 79), (79, 86, 78, 85), (85, 91, 84, 87)]
    lo, hi, t0, hh = 62, 100, 60, 190
    s.append(f'<rect class="zone" x="{x+40}" y="{Y(96,lo,hi,t0,hh):.1f}" width="{pw-60}" height="{Y(86,lo,hi,t0,hh)-Y(96,lo,hi,t0,hh):.1f}"/>')
    s.append(candles(x + 55, 34, bars, lo, hi, t0, hh))
    s.append(text(x + 20, 280, "Box = body top to wick high of the", "small")); s.append(text(x + 20, 298, "candle sellers rejected. Trades #1, #3.", "small"))
    # b) range / volume node
    x = 360
    s.append(f'<rect class="panel" x="{x}" y="10" width="{pw}" height="{H-20}" rx="14"/>')
    s.append(text(x + 20, 40, "b. Range with thick volume", "h"))
    bars = [(80, 83, 78, 82), (82, 84, 79, 80), (80, 83, 78, 81), (81, 84, 79, 83), (83, 84, 79, 80), (80, 82, 78, 81), (81, 92, 80, 91), (91, 95, 88, 89), (89, 90, 83, 84)]
    lo, hi, t0, hh = 70, 100, 60, 190
    s.append(f'<rect class="zone" x="{x+30}" y="{Y(84,lo,hi,t0,hh):.1f}" width="{pw-120}" height="{Y(78,lo,hi,t0,hh)-Y(84,lo,hi,t0,hh):.1f}"/>')
    s.append(candles(x + 45, 24, bars, lo, hi, t0, hh))
    vp = [(96, 10), (93, 16), (90, 22), (87, 30), (84, 70), (82, 84), (80, 78), (78, 60), (76, 20), (73, 12)]
    for p, wv in vp:
        y = Y(p, lo, hi, t0, hh); s.append(f'<rect class="vol" x="{x+pw-15-wv}" y="{y-5:.1f}" width="{wv}" height="10"/>')
    s.append(text(x + pw - 15, 52, "VRVP", "tiny", "end"))
    s.append(text(x + 20, 280, "Hours of sideways trading = a thick node.", "small")); s.append(text(x + 20, 298, "Breakout, then the retest. Trades #2, #4.", "small"))
    # c) cliff edge
    x = 710
    s.append(f'<rect class="panel" x="{x}" y="10" width="{pw}" height="{H-20}" rx="14"/>')
    s.append(text(x + 20, 40, "c. Edge of the volume drop-off", "h"))
    lo, hi, t0, hh = 60, 100, 60, 190
    vp = [(98, 8), (95, 10), (92, 12), (89, 70), (86, 92), (83, 96), (80, 88), (77, 74), (74, 60), (71, 40), (68, 26)]
    for p, wv in vp:
        y = Y(p, lo, hi, t0, hh); s.append(f'<rect class="vol" x="{x+pw-15-wv}" y="{y-6:.1f}" width="{wv}" height="12"/>')
    y1, y2 = Y(91.5, lo, hi, t0, hh), Y(87.5, lo, hi, t0, hh)
    s.append(f'<rect class="zone" x="{x+30}" y="{y1:.1f}" width="{pw-50}" height="{y2-y1:.1f}"/>')
    bars = [(80, 84, 79, 83), (83, 88, 82, 87), (87, 91, 85, 86), (86, 87, 78, 79), (79, 82, 77, 81), (81, 88, 80, 87), (87, 91, 86, 89)]
    s.append(candles(x + 45, 26, bars, lo, hi, t0, hh))
    s.append(text(x + pw - 112, Y(93.5, lo, hi, t0, hh), "volume drops off", "tiny", "end"))
    s.append(text(x + 20, 280, "The last level before the gap: sellers defend", "small")); s.append(text(x + 20, 298, "it. Best with a rejection (a + c), as in #3.", "small"))
    s.append("</svg>")
    return "".join(s)

# ------------------------------------------------------------------ step 3: the trigger, three lanes on one time axis
def fig_trigger():
    W, H = 1000, 520
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="On one time axis: 1m candles push up in a run of green candles, then a red candle closes below the open of the run, which is the CISD. The 5m RSI breaks below its rising line. Cipher B prints a red dot near the +45 band. The entry is the close of whichever of the CISD and the RSI break comes second.">', ARROW.format(id="a3")]
    s.append(f'<rect class="panel" x="10" y="10" width="{W-20}" height="{H-20}" rx="14"/>')
    xl, xr = 120, 960
    # lane labels
    for y, lab in ((60, "1m price"), (250, "5m RSI"), (378, "Cipher B")):
        s.append(text(30, y, lab, "h"))
    # 1m candles
    bars = [(60, 62, 57, 58), (58, 60, 55, 56), (56, 59, 55, 58), (58, 63, 57, 62), (62, 67, 61, 66), (66, 71, 65, 70), (70, 74, 69, 73), (73, 75, 69, 70), (70, 71, 66, 67), (67, 68, 53, 54), (54, 56, 51, 52), (52, 54, 49, 50)]
    lo, hi, t0, hh = 46, 78, 40, 190
    dx = 62
    s.append(f'<rect class="zone" x="{xl}" y="{Y(76,lo,hi,t0,hh):.1f}" width="{xr-xl}" height="{Y(68,lo,hi,t0,hh)-Y(76,lo,hi,t0,hh):.1f}"/>')
    s.append(text(xr - 6, Y(76, lo, hi, t0, hh) + 16, "15m zone", "tiny", "end"))
    yo = Y(56, lo, hi, t0, hh)
    s.append(f'<line class="openline" x1="{xl + 2*dx + 20:.1f}" y1="{yo:.1f}" x2="{xl + 9*dx + 50:.1f}" y2="{yo:.1f}"/>')
    s.append(text(xl + 30 + 5.5*dx, yo + 18, "open of the green run", "tiny", "middle"))
    s.append(f'<rect class="runbox" x="{xl + 2*dx + 6:.1f}" y="{Y(76,lo,hi,t0,hh)-4:.1f}" width="{5*dx - 2:.1f}" height="{Y(55,lo,hi,t0,hh)-Y(76,lo,hi,t0,hh)+4:.1f}" rx="6"/>')
    s.append(text(xl + 4.5*dx + 20, Y(76, lo, hi, t0, hh) - 10, "run of green candles (the push)", "tiny", "middle"))
    s.append(candles(xl + 30, dx, bars, lo, hi, t0, hh, w=26))
    xc = xl + 30 + 9 * dx
    s.append(f'<circle class="hit" cx="{xc:.1f}" cy="{Y(54,lo,hi,t0,hh):.1f}" r="9"/>')
    s.append(text(xc + 18, Y(63, lo, hi, t0, hh), "CISD: closes below that open", "tag"))
    # RSI lane
    r = [44, 40, 45, 50, 48, 55, 53.5, 58, 52, 46, 42, 40]
    rl, rh, rt, rhh = 34, 64, 262, 84
    pts = [(xl + 30 + k * dx, Y(v, rl, rh, rt, rhh)) for k, v in enumerate(r)]
    s.append(poly(pts, "rsi"))
    a, b = pts[1], pts[4]; m = (b[1] - a[1]) / (b[0] - a[0])
    s.append(f'<line class="tl" x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{a[0]+8.5*dx:.1f}" y2="{a[1]+8.5*dx*m:.1f}"/>')
    for k in (1, 4, 6):
        s.append(f'<circle class="touch" cx="{pts[k][0]:.1f}" cy="{pts[k][1]:.1f}" r="4"/>')
    xr8 = pts[8]
    s.append(f'<circle class="hit" cx="{xr8[0]:.1f}" cy="{xr8[1]:.1f}" r="9"/>')
    s.append(text(xr8[0] - 16, xr8[1] + 40, "5m close below the rising RSI line", "tag", "end"))
    # Cipher B lane
    cl, ch, ct, chh = -70, 70, 370, 100
    wave = [-20, -30, -18, 5, 25, 42, 52, 46, 30, 5, -15, -30]
    pts = [(xl + 30 + k * dx, Y(v, cl, ch, ct, chh)) for k, v in enumerate(wave)]
    for lv in (45, 0, -45):
        y = Y(lv, cl, ch, ct, chh); s.append(f'<line class="band" x1="{xl}" y1="{y:.1f}" x2="{xr}" y2="{y:.1f}"/>'); s.append(text(xr + 6, y + 4, f"{lv:+d}" if lv else "0", "tiny"))
    s.append(poly(pts, "wave"))
    s.append(f'<circle class="reddot" cx="{pts[7][0]:.1f}" cy="{pts[7][1]:.1f}" r="8"/>')
    s.append(text(pts[7][0] - 14, pts[7][1] - 10, "red dot near the top band", "tag", "end"))
    # entry line through all lanes
    xe = max(xc, xr8[0])
    s.append(f'<line class="entryline" x1="{xe:.1f}" y1="36" x2="{xe:.1f}" y2="{H-30}"/>')
    s.append(text(xe - 10, H - 34, "ENTRY: close of the second signal (here the CISD)", "tag", "end"))
    s.append("</svg>")
    return "".join(s)

# ------------------------------------------------------------------ step 4: stop and target
def fig_plan():
    W, H = 1000, 380
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Price pushes up from a low into the zone and turns. The stop sits at the high of the push, the entry at the trigger close, and the target at the low where the push began. Risk above the entry is one R, the reward below is the R:R.">', ARROW.format(id="a4")]
    s.append(f'<rect class="panel" x="10" y="10" width="{W-20}" height="{H-20}" rx="14"/>')
    lo, hi, t0, hh = 40, 100, 40, 300
    path = [(60, 78), (120, 66), (170, 72), (230, 48), (300, 58), (370, 70), (440, 82), (500, 92), (545, 86), (585, 80), (640, 84), (700, 70), (760, 62), (820, 50), (880, 47)]
    pts = [(x, Y(p, lo, hi, t0, hh)) for x, p in path]
    stp, ent, tgt = 92, 80, 48
    xe = 585
    s.append(f'<rect class="risk" x="{xe}" y="{Y(stp,lo,hi,t0,hh):.1f}" width="340" height="{Y(ent,lo,hi,t0,hh)-Y(stp,lo,hi,t0,hh):.1f}"/>')
    s.append(f'<rect class="reward" x="{xe}" y="{Y(ent,lo,hi,t0,hh):.1f}" width="340" height="{Y(tgt,lo,hi,t0,hh)-Y(ent,lo,hi,t0,hh):.1f}"/>')
    s.append(f'<line class="openline" x1="230" y1="{Y(tgt,lo,hi,t0,hh):.1f}" x2="{xe}" y2="{Y(tgt,lo,hi,t0,hh):.1f}"/>')
    s.append(f'<line class="openline" x1="500" y1="{Y(stp,lo,hi,t0,hh):.1f}" x2="{xe}" y2="{Y(stp,lo,hi,t0,hh):.1f}"/>')
    s.append(poly(pts, "price thick"))
    s.append(f'<circle class="hit" cx="{xe}" cy="{Y(ent,lo,hi,t0,hh):.1f}" r="8"/>')
    s.append(text(940, Y(stp, lo, hi, t0, hh) + 18, "1R risk", "tag", "end"))
    s.append(text(940, Y(64, lo, hi, t0, hh), "reward", "tag", "end"))
    s.append(text(500, Y(stp, lo, hi, t0, hh) - 12, "Stop = high of the push", "tag", "middle"))
    s.append(text(xe - 14, Y(ent, lo, hi, t0, hh) + 26, "Entry", "tag", "end"))
    s.append(text(230, Y(tgt, lo, hi, t0, hh) + 26, "Target = low where the push started", "tag", "middle"))
    s.append(text(40, H - 28, "R:R = reward ÷ risk. Yours were 3.5, 1.8, 1.6 and 4.3.", "small"))
    s.append("</svg>")
    return "".join(s)

# ------------------------------------------------------------------ HTML
trades = [
    ("#1", "13 Dec", "Short", "15m prior rejection", "47,919.2", "48,042.8", "47,483.0", 3.5, "Yes, exactly"),
    ("#2", "14 Dec", "Short", "30m VRVP sell node", "47,006.2", "47,242.8", "46,571.2", 1.8, "Yes, exactly"),
    ("#3", "14 Dec", "Short", "15m rejection at the volume edge", "46,695.6", "46,858.8", "46,441.0", 1.6, "Zone and target yes; it entered one push too early"),
    ("#4", "17 Dec", "Long", "15m range with a thick VRVP node", "45,283.6", "45,137.4", "45,914.5", 4.3, "Yes, with the range zone"),
]
rows = "".join(f'<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td><td>{e}</td><td>{f}</td><td>{g}</td><td class="rr"><span class="rrbar" style="--w:{h/4.5*100:.0f}%"></span>{h:.1f}</td><td>{i}</td></tr>' for a, b, c, d, e, f, g, h, i in trades)

bt = [  # name, gross, net
    ("Your rules as coded, market orders", 0.17, -0.07),
    ("Same rules, limit-order entry", 0.15, 0.02),
    ("Without the 4h filter", 0.03, -0.16),
    ("Range zones only", -0.10, -0.29),
]
def dbar(v):  # diverging bar, scale -0.3..+0.3
    pct = abs(v) / 0.3 * 50
    side = "pos" if v >= 0 else "neg"
    left = 50 if v >= 0 else 50 - pct
    return f'<div class="track"><i class="{side}" style="left:{left:.1f}%;width:{pct:.1f}%"></i><b class="zero"></b></div>'
btrows = "".join(f'<div class="brow"><div class="bname">{n}</div><div class="bpair"><div class="bl"><span>before fees</span><em>{g:+.2f}R</em>{dbar(g)}</div><div class="bl"><span>after fees</span><em>{nt:+.2f}R</em>{dbar(nt)}</div></div></div>' for n, g, nt in bt)
fees = [("0.25%", 0.48), ("0.35%", 0.34), ("0.5%", 0.24), ("1%", 0.12)]
feerows = "".join(f'<div class="frow"><span>stop {s}</span><div class="ftrack"><i style="width:{v/0.5*100:.0f}%"></i></div><em>≈{v:.2f}R</em></div>' for s, v in fees)

html = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Your BTC short-term strategy</title>
<meta name="claude:search" content="An illustrated explainer of a top-down BTC scalping strategy: 4h RSI trendline break for the side, 30m structure, 15m zones from rejections and VRVP volume nodes, and an entry on a 5m RSI break plus a 1m CISD with Cipher B confirmation. Drawn chart figures for each step, a table of four example trades, and a summary of seven years of backtest results with fees. Black and white with a mint accent, like a trading playbook or cheat sheet.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;700&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#ffffff,#0b0b0b);--ink:light-dark(#0e0e0e,#f1f1f1);--mute:light-dark(#585858,#a8a8a8);--line:light-dark(#e3e3e3,#2b2b2b);--panel:light-dark(#f5f5f4,#151515);--mint:#b8f5d0;--mint-ink:#0b3b22;--stop:light-dark(#d23b3b,#ff6b6b);--gain:light-dark(#17804f,#5fd49a);--zone:light-dark(rgba(214,120,30,.16),rgba(255,160,70,.18));--zone-ink:light-dark(#b35d12,#ffad66)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip}}
h1,h2,h3{{font-family:"Space Grotesk",Inter,sans-serif;line-height:1.08;margin:0}}
.wrap{{max-width:1240px;margin:0 auto;padding:0 16px}}
header{{background:var(--mint);color:var(--mint-ink);padding:34px 0 26px}}
h1{{font-size:clamp(32px,5.2vw,52px);font-weight:700;margin-bottom:12px}}
header p{{max-width:70ch;margin:0;font-size:17px}}
nav{{border-bottom:1px solid var(--line);background:var(--bg)}}
nav .scroll{{display:flex;gap:6px;overflow-x:auto;padding:10px 0}}
nav a{{flex:none;color:var(--ink);text-decoration:none;padding:8px 12px;border-radius:8px;font-size:15px}}
nav a:hover,nav a:focus-visible{{background:var(--panel);outline:none}}
@media(min-width:900px){{nav{{position:sticky;top:0;z-index:2}}}}
html{{scroll-padding-top:72px}}
section{{padding:40px 0 8px}}
h2{{font-size:clamp(26px,3.4vw,36px);margin-bottom:10px}}
.lead{{max-width:72ch;margin:0 0 18px;color:var(--mute)}}
figure{{margin:0 0 18px}}
figcaption{{color:var(--mute);font-size:15px;margin-top:8px;max-width:80ch}}
svg{{display:block;width:100%;height:auto;color:var(--ink)}}
svg .panel{{fill:var(--panel)}}
svg .h{{font:600 17px "Space Grotesk",Inter,sans-serif;fill:currentColor}}
svg .sub{{font:500 14px Inter,sans-serif;fill:var(--mute)}}
svg .small{{font:14px Inter,sans-serif;fill:var(--mute)}}
svg .tiny{{font:12.5px Inter,sans-serif;fill:var(--mute)}}
svg .tag{{font:600 13.5px Inter,sans-serif;fill:currentColor}}
svg .lab{{font:13px Inter,sans-serif;fill:currentColor}}
svg .wick{{stroke:currentColor;stroke-width:1.4}}
svg .bull{{fill:var(--bg);stroke:currentColor;stroke-width:1.4}}
svg .bear{{fill:currentColor;stroke:currentColor;stroke-width:1.4}}
svg .rsi{{fill:none;stroke:#7a5cff;stroke-width:2.4;stroke-linejoin:round}}
svg .wave{{fill:none;stroke:#3b6cff;stroke-width:2.4;stroke-linejoin:round}}
svg .price{{fill:none;stroke:currentColor;stroke-width:2.2;stroke-linejoin:round}}
svg .price.thick{{stroke-width:3}}
svg .tl{{stroke:var(--stop);stroke-width:2;stroke-dasharray:7 5}}
svg .band{{stroke:var(--line);stroke-width:1.2}}
svg .openline{{stroke:currentColor;stroke-width:1.2;stroke-dasharray:3 4;opacity:.7}}
svg .entryline{{stroke:#2f9a63;stroke-width:2.4}}
svg .hit{{fill:none;stroke:#2f9a63;stroke-width:3}}
svg .touch{{fill:var(--stop)}}
svg .reddot{{fill:var(--stop)}}
svg .zone{{fill:var(--zone);stroke:var(--zone-ink);stroke-width:1.4}}
svg .vol{{fill:light-dark(#d9d9d9,#333)}}
svg .runbox{{fill:none;stroke:var(--mute);stroke-width:1.2;stroke-dasharray:4 4}}
svg .risk{{fill:light-dark(rgba(210,59,59,.16),rgba(255,107,107,.2))}}
svg .reward{{fill:light-dark(rgba(23,128,79,.15),rgba(95,212,154,.18))}}
svg .arr{{stroke:currentColor;stroke-width:2}}
.hero{{padding:24px 0 6px}}
.scrollx{{overflow-x:auto}}
.scrollx svg{{min-width:760px}}
.rules{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px;margin:6px 0 10px}}
.rule{{background:var(--panel);border-radius:12px;padding:16px 18px}}
.rule h3{{font-size:19px;margin-bottom:6px}}
.rule p{{margin:0}}
.rule.key{{background:var(--mint);color:var(--mint-ink)}}
table{{width:100%;border-collapse:collapse;font-size:15px}}
th,td{{text-align:left;padding:10px 8px;border-bottom:1px solid var(--line);vertical-align:top}}
th{{font-weight:600;color:var(--mute);font-size:14px}}
td.rr{{white-space:nowrap}}
.rrbar{{display:inline-block;height:10px;width:calc(var(--w) * .7);max-width:70px;background:var(--gain);border-radius:3px;margin-right:6px;vertical-align:middle}}
.brow{{display:grid;grid-template-columns:minmax(0,260px) minmax(0,1fr);gap:16px;padding:12px 0;border-bottom:1px solid var(--line);align-items:center}}
@media(max-width:700px){{.brow{{grid-template-columns:minmax(0,1fr)}}}}
.bname{{font-weight:600}}
.bpair{{display:grid;gap:6px}}
.bl{{display:grid;grid-template-columns:7.5em 4.5em minmax(0,1fr);gap:10px;align-items:center;font-size:14px}}
.bl span{{color:var(--mute)}}.bl em{{font-style:normal;font-weight:600;text-align:right}}
.track{{position:relative;height:14px;background:var(--panel);border-radius:4px}}
.track i{{position:absolute;top:0;bottom:0;border-radius:3px}}
.track i.pos{{background:var(--gain)}}.track i.neg{{background:var(--stop)}}
.track .zero{{position:absolute;left:50%;top:-3px;bottom:-3px;width:2px;background:var(--ink)}}
.frow{{display:grid;grid-template-columns:6.5em minmax(0,1fr) 4.5em;gap:10px;align-items:center;padding:6px 0;font-size:15px}}
.ftrack{{height:14px;background:var(--panel);border-radius:4px;overflow:hidden}}
.ftrack i{{display:block;height:100%;background:var(--stop)}}
.frow em{{font-style:normal;font-weight:600}}
.two{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:28px}}
.verdict{{background:var(--ink);color:var(--bg);border-radius:14px;padding:22px 24px;margin:8px 0 18px}}
.verdict h3{{font-size:24px;margin-bottom:8px}}
.verdict p{{margin:0 0 8px;max-width:75ch}}
ul.tight{{margin:6px 0 0;padding-left:20px}} ul.tight li{{margin-bottom:6px}}
footer{{color:var(--mute);font-size:14px;padding:30px 0 40px}}
@media(max-width:600px){{table{{font-size:13px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px}}.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em;text-align:start}}.stack td::before{{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;white-space:normal;color:var(--mute)}}.stack td:empty{{display:none}}}}
</style><script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script></head><body>
<header><div class="wrap">
<h1>Your BTC short-term strategy</h1>
<p>Trade the pullback in the direction momentum just turned. The 4h RSI picks the side, the 30m structure confirms it, a 15m zone is where you wait, and a 5m RSI break plus a 1m CISD is the entry. Stop at the high of the push, target at the low it started from. Shorts are shown; longs are the mirror.</p>
</div></header>
<nav><div class="wrap scroll"><a href="#side">1 · Side</a><a href="#zone">2 · Zone</a><a href="#trigger">3 · Trigger</a><a href="#plan">4 · Stop and target</a><a href="#trades">Your 4 trades</a><a href="#backtest">Backtest</a><a href="#open">Not settled yet</a></div></nav>
<div class="wrap">
<figure class="hero"><div class="scrollx">{hero()}</div>
<figcaption>The whole strategy in one picture: each panel zooms into the one before it.</figcaption></figure>

<section id="side"><h2>1 · Pick the side, then confirm it</h2>
<p class="lead">Higher timeframes say which way to trade; nothing else is allowed to. DXY, the S&amp;P 500, Ichimoku and the weekly picture are macro context, not inputs.</p>
<figure><div class="scrollx">{fig_direction()}</div>
<figcaption>Short shown. For a long, the RSI closes above a falling line and the 30m makes higher highs and higher lows (your trade #4).</figcaption></figure>
<div class="rules">
<div class="rule key"><h3>4h: the side</h3><p>RSI closes below its rising trendline, or stays under a falling one → shorts only. The backtest says this filter carries most of the edge: without it, the edge disappears.</p></div>
<div class="rule"><h3>30m: the structure (SST)</h3><p>Lower highs and lower lows, under a falling price line, with the 30m RSI under a falling line. You use the 30m instead of the 1h because it shows more detail.</p></div>
<div class="rule"><h3>When the 30m turns first</h3><p>In trade #4 your 4h line still looked bearish but the 30m had turned up, and you went long. The code's 4h line, drawn through the last two RSI swings, had already turned too.</p></div>
</div></section>

<section id="zone"><h2>2 · Mark the zone where you wait</h2>
<p class="lead">A zone is a place sellers (for a short) have already shown up. You draw it on the 15m, sometimes the 30m, and do nothing until price comes back into it.</p>
<figure><div class="scrollx">{fig_zones()}</div>
<figcaption>Your three zone types. The strongest is a prior rejection sitting at the VRVP drop-off edge (trade #3).</figcaption></figure>
</section>

<section id="trigger"><h2>3 · Time the entry inside the zone</h2>
<p class="lead">Two things must happen while price is in the zone, in either order. You enter on the close of whichever comes second. Cipher B is the confirmation.</p>
<figure><div class="scrollx">{fig_trigger()}</div>
<figcaption>In trade #1 the 5m RSI broke first and the 1m CISD was the entry; in #2 the CISD came first and the 5m RSI close was the entry. In #4 the 1m confirmation was a break of a falling price line, which works like a CISD.</figcaption></figure>
<div class="rules">
<div class="rule"><h3>5m RSI break</h3><p>A 5m candle closes with the RSI below its rising trendline: momentum has turned.</p></div>
<div class="rule"><h3>1m CISD</h3><p>A 1m candle closes below the open of the last run of green candles: the push has failed.</p></div>
<div class="rule"><h3>Cipher B</h3><p>A red dot at or near the +45 band (green dot near −45 for a long): the top is likely in.</p></div>
</div></section>

<section id="plan"><h2>4 · Stop, target and size</h2>
<p class="lead">The chart gives you both levels; you don't choose them.</p>
<figure><div class="scrollx">{fig_plan()}</div>
<figcaption>Stop above the high of the push, target at the low where the push began. The R:R is whatever those two levels give.</figcaption></figure>
<div class="rules">
<div class="rule"><h3>Size from the stop</h3><p>Risk 0.5–1% of the trading account. Position size = risk ÷ stop distance; leverage is only what that size needs.</p></div>
<div class="rule"><h3>Use limit orders</h3><p>Fees are the biggest cost of this strategy. A limit entry at the signal price filled almost every time in the test and halved the fee.</p></div>
<div class="rule"><h3>Skip tiny stops</h3><p>A stop under about 0.35% loses too much of each win to fees (see the backtest below).</p></div>
</div></section>

<section id="trades"><h2>Your 4 trades</h2>
<p class="lead">All four went to target. Levels are the ones from your screenshots.</p>
<div class="scrollx"><table class="stack"><thead><tr><th>Trade</th><th>Day</th><th>Side</th><th>Zone</th><th>Entry</th><th>Stop</th><th>Target</th><th>R:R</th><th>Did the code find it?</th></tr></thead><tbody>{rows}</tbody></table></div>
</section>

<section id="backtest"><h2>Backtest: a real edge before fees, break-even after</h2>
<p class="lead">Seven years of Binance 1m data (Jan 2020 to Dec 2026), the same prices as Bitunix to about $0.10. Results are per trade, in R (1R = the amount risked).</p>
<div class="two">
<div>{btrows}</div>
<div><h3 style="font-size:20px;margin-bottom:6px">Why fees hurt so much</h3>
<p class="lead" style="margin-bottom:8px">Fees plus slippage cost about 0.12% of the position per trade. The tighter the stop, the bigger that is in R.</p>
{feerows}
<p class="lead" style="margin-top:10px">Average stop in the test: about 0.5%, so fees took about 0.24R from every trade.</p></div>
</div>
<div class="verdict"><h3>What it means</h3>
<p>The rules find good trades: before fees they make about +0.15 to +0.17R per trade, and that held in 2024–26 as well. After Bitunix fees the best version is break-even (+0.02R with limit entries), with most of its profit from 2020.</p>
<p>On every day you showed me, the code also took setups you skipped, and those lost. Your edge seems to be in which setups you skip, and that part isn't written down as rules yet.</p></div>
<h3 style="font-size:20px;margin:6px 0 6px">What helped and what didn't</h3>
<ul class="tight">
<li><b>Helped:</b> the 4h filter, needing both triggers (RSI break and CISD), the Cipher B dot, zones confirmed by a few candles, limit-order entries.</li>
<li><b>Didn't help:</b> trading without the 4h, range zones on their own, flip zones (more trades, same thin edge), a 1h bias instead of 4h.</li>
</ul>
</section>

<section id="open"><h2>Not settled yet</h2>
<div class="rules">
<div class="rule"><h3>Your skip rules</h3><p>What makes you pass on a setup that meets all the rules. This is the most likely source of your edge.</p></div>
<div class="rule"><h3>The second push</h3><p>In trade #3 you waited for the first push through the zone to fail and entered on the second. The code takes the first signal.</p></div>
<div class="rule"><h3>Your 4h line</h3><p>You sometimes draw the 4h RSI line from an older, bigger high than the code does. The two can disagree, as in trade #4.</p></div>
</div></section>
<footer>Built from 8 MegaWhale Crypto videos, your notebook and your 4 trades. Backtest on Binance BTCUSDT perpetual 1m data, Bitunix fees (taker 0.06%, maker 0.02%) plus 0.02% stop slippage.</footer>
</div></body></html>'''
open(OUT, "w").write(html)
print("written", len(html))
