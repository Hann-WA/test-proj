# svg_charts.py
# Draws charts as .svg image files using plain Python only (no matplotlib).
# This is the BACKUP used when matplotlib is blocked (e.g. on the work laptop).
# Open an .svg in your browser, or insert it in Word / PowerPoint (Insert > Pictures).

import math
from html import escape
import pandas as pd

# Colours (tested for colour-blind readers): hedged = blue, no hedge = orange
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
GREEN, RED, GREY = "#0aac23", "#dc3c3d", "#9c9c9c"
INK, INK2, GRID = "#191919", "#666666", "#e7e7e7"
STRIKE_COLORS = [BLUE, ORANGE, AQUA]                  # one colour per strike, fixed order
TENOR_RAMP = ["#84b9f3", "#0e3d7e"]                   # short tenor = light, long = dark

WATERMARK = ""          # set by charts.py when placeholder data is used


def tenor_color(i, n):
    """Light blue (short tenor) -> dark blue (long tenor)."""
    a = i / max(n - 1, 1)
    c0 = [int(TENOR_RAMP[0][k:k + 2], 16) for k in (1, 3, 5)]
    c1 = [int(TENOR_RAMP[1][k:k + 2], 16) for k in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * a):02x}" for x, y in zip(c0, c1))


def nice_ticks(lo, hi, n=5):
    """Round tick values (like 0, 2, 4, 6) between lo and hi."""
    if hi == lo:
        hi = lo + 1
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), default=10 * mag)
    first = math.ceil(lo / step) * step
    return [round(first + i * step, 10) for i in range(int((hi - first) / step) + 1)]


class Panel:
    """One plotting box: turns data values into pixel positions."""

    def __init__(self, x, y, w, h, xr, yr):
        self.x, self.y, self.w, self.h, self.xr, self.yr = x, y, w, h, xr, yr
        self.parts = []

    def X(self, v):
        return self.x + (v - self.xr[0]) / (self.xr[1] - self.xr[0]) * self.w

    def Y(self, v):
        return self.y + (self.yr[1] - v) / (self.yr[1] - self.yr[0]) * self.h

    def add(self, s):
        self.parts.append(s)

    def frame(self, ylabel="", yfmt="{:g}", xticks=(), title=""):
        for t in nice_ticks(*self.yr):
            yy = self.Y(t)
            self.add(f'<line x1="{self.x}" x2="{self.x+self.w}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{GRID}"/>')
            self.add(f'<text x="{self.x-6}" y="{yy+4:.1f}" text-anchor="end" fill="{INK2}">{yfmt.format(t)}</text>')
        if self.yr[0] < 0 < self.yr[1]:
            self.add(f'<line x1="{self.x}" x2="{self.x+self.w}" y1="{self.Y(0):.1f}" y2="{self.Y(0):.1f}" stroke="{INK2}"/>')
        for v, lab in xticks:
            xx = self.X(v)
            self.add(f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{self.y+self.h}" y2="{self.y+self.h+4}" stroke="{INK2}"/>')
            self.add(f'<text x="{xx:.1f}" y="{self.y+self.h+16}" text-anchor="middle" fill="{INK2}">{lab}</text>')
        self.add(f'<line x1="{self.x}" x2="{self.x+self.w}" y1="{self.y+self.h}" y2="{self.y+self.h}" stroke="{INK2}"/>')
        if ylabel:
            self.add(f'<text transform="translate({self.x-56},{self.y+self.h/2}) rotate(-90)" text-anchor="middle" fill="{INK2}">{ylabel}</text>')
        if title:
            self.add(f'<text x="{self.x}" y="{self.y-8}" font-weight="700" font-size="13">{title}</text>')

    def line(self, xs, ys, color, width=2, dash=""):
        pts = " ".join(f"{self.X(a):.1f},{self.Y(b):.1f}" for a, b in zip(xs, ys) if pd.notna(b))
        self.add(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}"/>')

    def bars(self, xs, ys, width, color_pos=GREEN, color_neg=RED):
        for a, b in zip(xs, ys):
            if pd.isna(b):
                continue
            top, bot = self.Y(max(b, 0)), self.Y(min(b, 0))
            col = color_pos if b > 0 else color_neg
            self.add(f'<rect x="{self.X(a)-width/2:.1f}" y="{top:.1f}" width="{width:.2f}" height="{max(bot-top,0.5):.1f}" fill="{col}"/>')

    def box(self, x_center, y0, y1, width, color):
        """A bar from y0 to y1, cut to this panel's y range (for broken axes)."""
        lo, hi = max(min(y0, y1), self.yr[0]), min(max(y0, y1), self.yr[1])
        if hi <= lo:
            return
        self.add(f'<rect x="{self.X(x_center)-width/2:.1f}" y="{self.Y(hi):.1f}" width="{width:.1f}" '
                 f'height="{self.Y(lo)-self.Y(hi):.1f}" fill="{color}"/>')

    def svg(self):
        return "".join(self.parts)


def save_svg(path, w, h, body):
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="{INK}">'
            f'<rect width="{w}" height="{h}" fill="white"/>')
    if WATERMARK:
        body += (f'<text x="{w-10}" y="{h-8}" text-anchor="end" font-size="12" font-weight="700" '
                 f'fill="{RED}">{WATERMARK}</text>')
    with open(path, "w", encoding="utf-8") as f:
        f.write(head + body + "</svg>")


def legend(items, x, y):
    out = []
    for i, (lab, col) in enumerate(items):
        out.append(f'<rect x="{x}" y="{y+i*17}" width="12" height="12" rx="2" fill="{col}"/>'
                   f'<text x="{x+18}" y="{y+i*17+10}" fill="{INK2}">{lab}</text>')
    return "".join(out)


def date_ticks(dates, every_months=3):
    """Tick marks on the 1st of every N months, labelled like 'Apr 25'."""
    d0, d1 = pd.Timestamp(min(dates)), pd.Timestamp(max(dates))
    ticks, t = [], pd.Timestamp(d0.year, d0.month, 1) + pd.DateOffset(months=1)
    while t <= d1:
        if (t.month - 1) % every_months == 0:
            ticks.append((t.toordinal(), t.strftime("%b %y")))
        t += pd.DateOffset(months=1)
    return ticks


def _ord(dates):
    return [pd.Timestamp(d).toordinal() for d in dates]


def _range(values, pad=0.08):
    s = pd.Series(list(values)).dropna()
    lo, hi = float(s.min()), float(s.max())
    span = (hi - lo) or 1.0
    return lo - pad * span, hi + pad * span


# ---------------- the charts ----------------

def one_note_chart(path, life, K):
    """Price vs strike, hedge shares, P&L of one note (marked to market each day)."""
    x = _ord(life.index); xr = (min(x), max(x)); W, L = 900, 90
    ticks = [(v, pd.Timestamp.fromordinal(v).strftime("%d %b")) for v in x[:: max(len(x) // 6, 1)]]
    body = []
    p = Panel(L, 40, W - L - 30, 170, xr, _range(list(life["Close"]) + [K]))
    p.frame("Price", "{:g}", ticks, "Stock price vs strike"); p.line(x, life["Close"], INK)
    p.line(xr, [K, K], RED, 1.4, "6 4"); body.append(p.svg())
    p = Panel(L, 260, W - L - 30, 150, xr, _range([0] + list(life["Shares"])))
    p.frame("Shares", "{:,.0f}", ticks, "Hedge shares Maybank holds"); p.line(x, life["Shares"], BLUE); body.append(p.svg())
    p = Panel(L, 460, W - L - 30, 170, xr, _range(list(life["MTM_Hedged"]) + list(life["MTM_NoHedge"]) + [0]))
    p.frame("THB", "{:,.0f}", ticks, "Maybank P&amp;L each day: hedged vs no hedge")
    p.line(x, life["MTM_NoHedge"], ORANGE, 2, "6 4"); p.line(x, life["MTM_Hedged"], BLUE); body.append(p.svg())
    body.append(legend([("Hedged", BLUE), ("No hedge", ORANGE), ("Strike", RED)], W - 140, 470))
    save_svg(path, W, 670, "".join(body))


def sliding_chart(path, px, res, strike):
    """Top: stock price. Below: one bar per note at its start date, per tenor."""
    tenors = sorted(res["TenorM"].unique())
    W, L, PH, GAP = 1000, 90, 120, 50
    x_all = _ord(px.index); xr = (min(x_all), max(x_all)); ticks = date_ticks(px.index)
    H = 40 + (len(tenors) + 1) * (PH + GAP)
    p = Panel(L, 40, W - L - 30, PH, xr, _range(px["Close"]))
    p.frame("Price", "{:g}", ticks, "Stock price"); p.line(x_all, px["Close"], INK)
    body = [p.svg()]
    bw = max((W - L - 30) / len(x_all) * 0.9, 0.6)
    for i, t in enumerate(tenors):
        d = res[(res["TenorM"] == t) & (res["StrikePct"] == strike)]
        p = Panel(L, 40 + (i + 1) * (PH + GAP), W - L - 30, PH, xr, _range(list(d["PnLPct"]) + [0]))
        p.frame("% notional", "{:g}", ticks, f"{t}-month notes, strike {strike:.0%}: hedged P&amp;L by sale date")
        p.bars(_ord(d["Start"]), d["PnLPct"], bw); body.append(p.svg())
    body.append(legend([("Maybank made money", GREEN), ("Maybank lost", RED)], W - 190, 8))
    save_svg(path, W, H, "".join(body))


def waterfall(path, steps, title):
    """steps = list of (label, amount); the last one is the total.
    Two panels with a broken axis: top shows the ~1,000,000 THB steps,
    bottom shows the small profit near zero."""
    run, bars = 0.0, []
    for lab, v in steps[:-1]:
        bars.append((lab, run, run + v)); run += v
    bars.append((steps[-1][0], 0.0, steps[-1][1]))
    big = [max(a, b) for _, a, b in bars if max(a, b) > 1e5]
    top_lo = min(min(a, b) for _, a, b in bars[1:-2]) - 0.02 * max(big)
    top_hi = max(big) * 1.01
    small = max(abs(bars[-1][2]), 1.0) * 1.6
    W, L, n = 980, 100, len(bars)
    bw = (W - L - 30) / n * 0.6
    top = Panel(L, 50, W - L - 30, 270, (-0.5, n - 0.5), (top_lo, top_hi))
    bot = Panel(L, 345, W - L - 30, 110, (-0.5, n - 0.5), (-small, small))
    top.frame("THB", "{:,.0f}", (), title)
    bot.frame("THB", "{:,.0f}", [(i, "") for i in range(n)])
    for i, (lab, a, b) in enumerate(bars):
        col = INK2 if i in (0, n - 1) else (GREEN if b >= a else RED)
        if i == n - 1:
            col = GREEN if b >= 0 else RED
        for p in (top, bot):
            p.box(i, a, b, bw, col)
        y_txt = top.Y(min(max(a, b), top_hi)) - 5 if max(a, b) > top_lo else bot.Y(max(a, b)) - 5
        top.add(f'<text x="{top.X(i):.1f}" y="{y_txt:.1f}" text-anchor="middle" font-weight="600">{b - a:+,.0f}</text>')
        for k, word in enumerate(lab.split("\n")):
            bot.add(f'<text x="{bot.X(i):.1f}" y="{bot.y+bot.h+16+k*13}" text-anchor="middle" fill="{INK2}">{escape(word)}</text>')
    note = '<text x="10" y="335" fill="#666666" font-style="italic">axis is broken: top = around 1 million THB, bottom = around zero</text>'
    save_svg(path, W, 520, top.svg() + bot.svg() + note)


def daily_curve(path, curve, windows, strikes):
    """P&L today vs the day the note was sold; monthly windows marked."""
    x_all = _ord(curve["Start"]); xr = (min(x_all) - 5, max(x_all) + 5)
    W, L = 1000, 90
    p = Panel(L, 50, W - L - 200, 380, xr, _range(list(curve["PnLPct"]) + [0]))
    p.frame("Hedged P&amp;L today, % notional", "{:g}", date_ticks(curve["Start"], 1),
            "Do we make money today? One note per sale date, all maturing today")
    items = []
    for j, k in enumerate(strikes):
        col = STRIKE_COLORS[j % len(STRIKE_COLORS)]
        d = curve[curve["StrikePct"] == k].sort_values("Start")
        p.line(_ord(d["Start"]), d["PnLPct"], col)
        w = windows[windows["StrikePct"] == k]
        for _, r in w.iterrows():
            p.add(f'<circle cx="{p.X(pd.Timestamp(r["Start"]).toordinal()):.1f}" cy="{p.Y(r["PnLPct"]):.1f}" '
                  f'r="4.5" fill="{col}" stroke="white" stroke-width="2"/>')
        items.append((f"Strike {k:.0%}", col))
    for _, r in windows[windows["StrikePct"] == strikes[0]].iterrows():
        xx = p.X(pd.Timestamp(r["Start"]).toordinal())
        p.add(f'<text x="{xx:.1f}" y="{p.y+12}" text-anchor="middle" fill="{INK2}">{int(r["TenorM"])}m</text>')
    body = p.svg() + legend(items, W - 180, 60)
    body += f'<text x="{W-180}" y="130" fill="#666666">dots = monthly windows</text>'
    save_svg(path, W, 470, body)


def winrate_table(path, A, title="Share of notes where Maybank made money"):
    """Coloured table: share of notes where Maybank made money (blue > 50% > red)."""
    t = A["WinRate"].unstack()
    cw, ch, L, T = 110, 30, 110, 60
    W, H = L + cw * len(t.columns) + 20, T + ch * (len(t) + 1) + 30
    out = [f'<text x="10" y="24" font-weight="700" font-size="13">{title}</text>']
    for j, k in enumerate(t.columns):
        out.append(f'<text x="{L+j*cw+cw/2}" y="{T-8}" text-anchor="middle" font-weight="600">Strike {k:.0%}</text>')
    for i, (ten, row) in enumerate(t.iterrows()):
        y = T + i * ch
        out.append(f'<text x="{L-10}" y="{y+ch/2+4}" text-anchor="end" font-weight="600">{ten}-month</text>')
        for j, v in enumerate(row):
            a = min(abs(v - 0.5) * 2, 1.0)
            base = (37, 125, 224) if v >= 0.5 else (236, 70, 71)
            rgb = tuple(round(239 + (b - 239) * a) for b in base)
            ink = "white" if a > 0.55 else INK
            out.append(f'<rect x="{L+j*cw}" y="{y}" width="{cw-4}" height="{ch-4}" rx="4" fill="rgb{rgb}"/>'
                       f'<text x="{L+j*cw+cw/2-2}" y="{y+ch/2+3}" text-anchor="middle" font-weight="700" fill="{ink}">{v:.0%}</text>')
    out.append(f'<text x="10" y="{H-10}" fill="{INK2}">Blue = Maybank made money on most notes, red = lost on most notes.</text>')
    save_svg(path, W, H, "".join(out))


def histogram(path, hedged, nohedge, bin_size=1.0, title="P&amp;L per note (% of notional): hedged vs no hedge"):
    """How many notes fall in each P&L bucket, hedged vs no hedge."""
    lo = math.floor(min(hedged.min(), nohedge.min()))
    hi = math.ceil(max(hedged.max(), nohedge.max()))
    edges = [lo + i * bin_size for i in range(int((hi - lo) / bin_size) + 1)]
    h1 = pd.cut(hedged, edges, include_lowest=True).value_counts(sort=False).values
    h2 = pd.cut(nohedge, edges, include_lowest=True).value_counts(sort=False).values
    W, L = 900, 90
    p = Panel(L, 40, W - L - 30, 300, (lo, hi), (0, max(max(h1), max(h2)) * 1.08))
    xt = [(v, f"{v:g}%") for v in nice_ticks(lo, hi, 10)]
    p.frame("Number of notes", "{:,.0f}", xt, title)
    bw = p.w / len(h1)
    for a, c1, c2 in zip(edges, h2, h1):
        for c, col, op in ((c1, ORANGE, 0.8), (c2, BLUE, 0.75)):
            if c:
                p.add(f'<rect x="{p.X(a):.1f}" y="{p.Y(c):.1f}" width="{max(bw-1,0.5):.1f}" height="{p.Y(0)-p.Y(c):.1f}" fill="{col}" opacity="{op}"/>')
    body = p.svg() + legend([("Delta hedged", BLUE), ("No hedge", ORANGE)], W - 160, 50)
    body += f'<text x="{L+(W-L-30)/2}" y="380" text-anchor="middle" fill="{INK2}">P&amp;L per note, % of notional</text>'
    save_svg(path, W, 400, body)


def scatter(path, done):
    """Hedged P&L vs (realised vol - priced vol), colour = tenor (light short, dark long)."""
    gap = done["VolRealised"] - done["VolPriced"]
    W, L = 800, 90
    p = Panel(L, 40, W - L - 150, 420, _range(list(gap) + [0]), _range(list(done["PnLPct"]) + [0]))
    xt = [(v, f"{v:+.0%}" if v else "0") for v in nice_ticks(*p.xr, 8)]
    p.frame("Hedged P&amp;L, % notional", "{:g}", xt, "Why Maybank wins or loses: the vol gap")
    if p.xr[0] < 0 < p.xr[1]:
        p.add(f'<line x1="{p.X(0):.1f}" x2="{p.X(0):.1f}" y1="{p.y}" y2="{p.y+p.h}" stroke="{INK2}"/>')
    items, groups = [], list(done.groupby("TenorM"))
    for i, (t, g) in enumerate(groups):
        col = tenor_color(i, len(groups)); items.append((f"{t}-month", col))
        gx = g["VolRealised"] - g["VolPriced"]
        for a, b in zip(gx, g["PnLPct"]):
            p.add(f'<circle cx="{p.X(a):.1f}" cy="{p.Y(b):.1f}" r="2.2" fill="{col}" opacity="0.6"/>')
    body = p.svg() + legend(items, W - 130, 50)
    body += f'<text x="{L+(W-L-150)/2}" y="495" text-anchor="middle" fill="{INK2}">Realised vol minus priced vol (right = stock moved MORE than priced)</text>'
    save_svg(path, W, 510, body)


def tenor_chart(path, E, strikes):
    """Per window length: SD hedged vs unhedged, risk cut ratio, win rate."""
    W, L, PW = 1100, 80, 270
    xr = (min(E["TenorM"]) - 0.5, max(E["TenorM"]) + 0.5)
    xt = [(t, f"{t}m") for t in sorted(E["TenorM"].unique())]
    specs = [("SD of P&amp;L, % notional", ["SDHedgedPct", "SDNoHedgePct"], "{:g}"),
             ("Risk cut = SD no hedge / SD hedged", ["RiskCut"], "{:g}x"),
             ("Win rate (hedged)", ["WinRate"], "{:.0%}")]
    body = []
    for n, (title, cols, fmt) in enumerate(specs):
        vals = pd.concat([E[c] for c in cols])
        yr = (0, float(vals.max()) * 1.1) if cols[0] != "WinRate" else (0, 1)
        p = Panel(L + n * (PW + 80), 50, PW, 300, xr, yr)
        p.frame("", fmt, xt, title)
        if cols[0] == "WinRate":
            p.line(xr, [0.5, 0.5], GREY, 1, "4 4")
        for j, k in enumerate(strikes):
            d = E[E["StrikePct"] == k].sort_values("TenorM")
            col = STRIKE_COLORS[j % len(STRIKE_COLORS)]
            p.line(d["TenorM"], d[cols[0]], col)
            if len(cols) > 1:
                p.line(d["TenorM"], d[cols[1]], col, 2, "6 4")
        body.append(p.svg())
    items = [(f"Strike {k:.0%}", STRIKE_COLORS[j % 3]) for j, k in enumerate(strikes)]
    body.append(legend(items, L, 385))
    body.append(f'<text x="{L+160}" y="395" fill="{INK2}">left chart: solid = hedged, dashed = no hedge</text>')
    save_svg(path, W, 450, "".join(body))


if __name__ == "__main__":
    # Tiny self-test: draw a waterfall with made-up numbers.
    import config as C
    steps = [("Issue\nprice", 977_000), ("Interest", 2_800), ("Put\nwe own", 20_000), ("Gamma", 44_000),
             ("Theta", -43_000), ("Other", 7_000), ("Costs", 0), ("Payout", -1_000_000), ("Profit", 8_800)]
    waterfall(C.CHART_DIR / "svg_selftest.svg", steps, "Self-test waterfall (made-up numbers)")
    print("Saved output/charts/svg_selftest.svg (open it in a browser). No matplotlib needed.")
