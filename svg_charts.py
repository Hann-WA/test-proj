# svg_charts.py
# Draws charts as .svg image files using plain Python only (no matplotlib).
# Open an .svg in your browser, or insert it in Word / PowerPoint (Insert > Pictures).

import math
import pandas as pd

GREEN, RED, BLUE, ORANGE, GREY = "#2e8b57", "#dc143c", "#2f6fd6", "#f4a62a", "#9ca3af"
TENOR_COLORS = ["#440154", "#3b528b", "#21918c", "#5ec962", "#e0b000", "#f4a62a", "#dc143c"]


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
            self.add(f'<line x1="{self.x}" x2="{self.x+self.w}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#eceff3"/>')
            self.add(f'<text x="{self.x-6}" y="{yy+4:.1f}" text-anchor="end">{yfmt.format(t)}</text>')
        if self.yr[0] < 0 < self.yr[1]:
            self.add(f'<line x1="{self.x}" x2="{self.x+self.w}" y1="{self.Y(0):.1f}" y2="{self.Y(0):.1f}" stroke="#6b7280"/>')
        for v, lab in xticks:
            xx = self.X(v)
            self.add(f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{self.y+self.h}" y2="{self.y+self.h+4}" stroke="#6b7280"/>')
            self.add(f'<text x="{xx:.1f}" y="{self.y+self.h+16}" text-anchor="middle">{lab}</text>')
        self.add(f'<rect x="{self.x}" y="{self.y}" width="{self.w}" height="{self.h}" fill="none" stroke="#6b7280"/>')
        if ylabel:
            self.add(f'<text transform="translate({self.x-48},{self.y+self.h/2}) rotate(-90)" text-anchor="middle" font-weight="600">{ylabel}</text>')
        if title:
            self.add(f'<text x="{self.x}" y="{self.y-8}" font-weight="700" font-size="13">{title}</text>')

    def line(self, xs, ys, color, width=1.6, dash=""):
        pts = " ".join(f"{self.X(a):.1f},{self.Y(b):.1f}" for a, b in zip(xs, ys) if pd.notna(b))
        self.add(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}"/>')

    def bars(self, xs, ys, width, color_pos=GREEN, color_neg=RED):
        for a, b in zip(xs, ys):
            if pd.isna(b):
                continue
            top, bot = self.Y(max(b, 0)), self.Y(min(b, 0))
            col = color_pos if b > 0 else color_neg
            self.add(f'<rect x="{self.X(a)-width/2:.1f}" y="{top:.1f}" width="{width:.2f}" height="{max(bot-top,0.5):.1f}" fill="{col}"/>')

    def svg(self):
        return "".join(self.parts)


def save_svg(path, w, h, body):
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="#1f2937">'
            f'<rect width="{w}" height="{h}" fill="white"/>')
    with open(path, "w", encoding="utf-8") as f:
        f.write(head + body + "</svg>")


def legend(items, x, y):
    out = []
    for i, (lab, col) in enumerate(items):
        out.append(f'<rect x="{x}" y="{y+i*17}" width="12" height="12" fill="{col}"/>'
                   f'<text x="{x+18}" y="{y+i*17+10}">{lab}</text>')
    return "".join(out)


def date_ticks(dates, every_months=3):
    """Tick marks on the 1st of every N months, labelled like 'Apr 25'."""
    d0, d1 = pd.Timestamp(dates.min()), pd.Timestamp(dates.max())
    ticks, t = [], pd.Timestamp(d0.year, d0.month, 1) + pd.DateOffset(months=1)
    while t <= d1:
        if (t.month - 1) % every_months == 0:
            ticks.append((t.toordinal(), t.strftime("%b %y")))
        t += pd.DateOffset(months=1)
    return ticks


def _ord(dates):
    return [pd.Timestamp(d).toordinal() for d in dates]


def _range(values, pad=0.08):
    s = pd.Series(values).dropna()
    lo, hi = float(s.min()), float(s.max())
    span = (hi - lo) or 1.0
    return lo - pad * span, hi + pad * span


# ---------------- the charts ----------------

def one_note_chart(path, life, K):
    """Price vs strike, hedge shares, cumulative P&L of one note."""
    x = _ord(life.index); xr = (min(x), max(x)); W, L = 900, 80
    ticks = [(v, pd.Timestamp.fromordinal(v).strftime("%d %b")) for v in x[:: max(len(x) // 6, 1)]]
    body = []
    p = Panel(L, 40, W - L - 30, 170, xr, _range(list(life["Close"]) + [K]))
    p.frame("Price", "{:g}", ticks, "Stock price vs strike"); p.line(x, life["Close"], BLUE)
    p.line(xr, [K, K], RED, 1.4, "6 4"); body.append(p.svg())
    p = Panel(L, 260, W - L - 30, 150, xr, _range([0] + list(life["Shares"])))
    p.frame("Shares", "{:,.0f}", ticks, "Hedge shares Maybank holds"); p.line(x, life["Shares"], GREEN, 2); body.append(p.svg())
    p = Panel(L, 460, W - L - 30, 170, xr, _range(list(life["CumPnL"]) + list(life["CumNoHedge"]) + [0]))
    p.frame("THB", "{:,.0f}", ticks, "Cumulative P&amp;L: hedged vs no hedge")
    p.line(x, life["CumNoHedge"], ORANGE, 1.6, "6 4"); p.line(x, life["CumPnL"], BLUE, 2.2); body.append(p.svg())
    body.append(legend([("Hedged", BLUE), ("No hedge", ORANGE), ("Strike", RED)], W - 140, 470))
    save_svg(path, W, 670, "".join(body))


def sliding_chart(path, px, res, strike):
    """Top: stock price. Below: one bar per note at its start date, per tenor."""
    tenors = sorted(res["TenorM"].unique())
    W, L, PH, GAP = 1000, 80, 120, 50
    x_all = _ord(px.index); xr = (min(x_all), max(x_all)); ticks = date_ticks(px.index)
    H = 40 + (len(tenors) + 1) * (PH + GAP)
    p = Panel(L, 40, W - L - 30, PH, xr, _range(px["Close"]))
    p.frame("Price", "{:g}", ticks, "Stock price"); p.line(x_all, px["Close"], "#111827")
    body = [p.svg()]
    bw = max((W - L - 30) / len(x_all) * 0.9, 0.6)
    for i, t in enumerate(tenors):
        d = res[(res["TenorM"] == t) & (res["StrikePct"] == strike)]
        p = Panel(L, 40 + (i + 1) * (PH + GAP), W - L - 30, PH, xr, _range(list(d["PnLPct"]) + [0]))
        p.frame("% notional", "{:g}", ticks, f"{t}-month notes, strike {strike:.0%}: P&amp;L of each note by its start date")
        p.bars(_ord(d["Start"]), d["PnLPct"], bw); body.append(p.svg())
    body.append(legend([("Maybank made money", GREEN), ("Maybank lost", RED)], W - 190, 8))
    save_svg(path, W, H, "".join(body))


def winrate_table(path, A):
    """Coloured table: share of notes where Maybank made money."""
    t = A["WinRate"].unstack()
    cw, ch, L, T = 110, 34, 130, 60
    W, H = L + cw * len(t.columns) + 20, T + ch * (len(t) + 1) + 30
    out = ['<text x="10" y="24" font-weight="700" font-size="13">Share of finished notes where Maybank made money</text>']
    for j, k in enumerate(t.columns):
        out.append(f'<text x="{L+j*cw+cw/2}" y="{T-8}" text-anchor="middle" font-weight="600">Strike {k:.0%}</text>')
    for i, (ten, row) in enumerate(t.iterrows()):
        y = T + i * ch
        out.append(f'<text x="{L-10}" y="{y+ch/2+4}" text-anchor="end" font-weight="600">{ten}-month</text>')
        for j, v in enumerate(row):
            r = int(220 - 140 * v) if v >= 0.5 else 230
            g = 200 if v >= 0.5 else int(110 + 180 * v)
            col = f"rgb({r},{g},{110 if v >= 0.5 else 100})"
            out.append(f'<rect x="{L+j*cw}" y="{y}" width="{cw-4}" height="{ch-4}" rx="4" fill="{col}"/>'
                       f'<text x="{L+j*cw+cw/2-2}" y="{y+ch/2+3}" text-anchor="middle" font-weight="700">{v:.0%}</text>')
    out.append(f'<text x="10" y="{H-10}" fill="#6b7280">Green = Maybank made money on most notes, red = lost on most notes.</text>')
    save_svg(path, W, H, "".join(out))


def histogram(path, hedged, nohedge, bin_size=1.0):
    """How many notes fall in each P&L bucket, hedged vs no hedge."""
    lo = math.floor(min(hedged.min(), nohedge.min()))
    hi = math.ceil(max(hedged.max(), nohedge.max()))
    edges = [lo + i * bin_size for i in range(int((hi - lo) / bin_size) + 1)]
    h1 = pd.cut(hedged, edges, include_lowest=True).value_counts(sort=False).values
    h2 = pd.cut(nohedge, edges, include_lowest=True).value_counts(sort=False).values
    W, L = 900, 80
    p = Panel(L, 40, W - L - 30, 300, (lo, hi), (0, max(max(h1), max(h2)) * 1.08))
    xt = [(v, f"{v:g}%") for v in nice_ticks(lo, hi, 10)]
    p.frame("Number of notes", "{:,.0f}", xt, "P&amp;L per note (% of notional): hedged vs no hedge")
    bw = p.w / len(h1)
    for a, c1, c2 in zip(edges, h2, h1):
        for c, col, op in ((c1, ORANGE, 0.85), (c2, BLUE, 0.75)):
            if c:
                p.add(f'<rect x="{p.X(a):.1f}" y="{p.Y(c):.1f}" width="{bw:.1f}" height="{p.Y(0)-p.Y(c):.1f}" fill="{col}" opacity="{op}"/>')
    body = p.svg() + legend([("Delta hedged", BLUE), ("No hedge", ORANGE)], W - 160, 50)
    body += f'<text x="{L+(W-L-30)/2}" y="380" text-anchor="middle" font-weight="600">P&amp;L per note, % of notional</text>'
    save_svg(path, W, 395, body)


def scatter(path, done):
    """Hedged P&L vs (realised vol - priced vol), one colour per tenor."""
    gap = done["VolRealised"] - done["VolPriced"]
    W, L = 760, 80
    p = Panel(L, 40, W - L - 150, 420, _range(list(gap) + [0]), _range(list(done["PnLPct"]) + [0]))
    xt = [(v, f"{v:+.0%}" if v else "0") for v in nice_ticks(*p.xr, 8)]
    p.frame("Hedged P&amp;L, % notional", "{:g}", xt, "Why Maybank wins or loses: the vol gap")
    if p.xr[0] < 0 < p.xr[1]:
        p.add(f'<line x1="{p.X(0):.1f}" x2="{p.X(0):.1f}" y1="{p.y}" y2="{p.y+p.h}" stroke="#6b7280"/>')
    items = []
    for i, (t, g) in enumerate(done.groupby("TenorM")):
        col = TENOR_COLORS[i % len(TENOR_COLORS)]; items.append((f"{t}-month", col))
        gx = g["VolRealised"] - g["VolPriced"]
        for a, b in zip(gx, g["PnLPct"]):
            p.add(f'<circle cx="{p.X(a):.1f}" cy="{p.Y(b):.1f}" r="2.2" fill="{col}" opacity="0.6"/>')
    body = p.svg() + legend(items, W - 130, 50)
    body += f'<text x="{L+(W-L-150)/2}" y="495" text-anchor="middle" font-weight="600">Realised vol minus priced vol (right = stock moved MORE than priced)</text>'
    save_svg(path, W, 510, body)
