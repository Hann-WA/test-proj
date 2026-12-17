# presentation/deck_charts_detailed.py
# Draws the 7 chart pictures for the DETAILED 10-slide deck (PNG, file names start with "detail_").
# Reads presentation/deck_data.json (run make_deck_data.py first).
#   python presentation/deck_charts_detailed.py

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE / "charts"
OUT.mkdir(exist_ok=True)
d = json.loads((HERE / "deck_data.json").read_text())

INK, MUTED, GRID = "#1F2937", "#6B7280", "#E5E7EB"
HEDGED, NOHEDGE, GOLD = "#257DE0", "#F47230", "#FCA311"
GREEN, RED, NAVY = "#0AAC23", "#DC3C3D", "#14213D"
REAL_BAND = "#FEF3DC"          # light gold behind the real-product tenor

plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"], "font.size": 13,
    "axes.edgecolor": MUTED, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.grid.axis": "y",
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "axes.titlesize": 15, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlecolor": INK,
    "legend.frameon": False, "legend.fontsize": 12, "savefig.dpi": 220,
})
K = d["strike"]
ex = d["example"]
pctfmt = lambda v, _: f"{v:g}%"


def save(fig, name):
    fig.savefig(OUT / f"detail_{name}.png", bbox_inches="tight", pad_inches=0.08, facecolor="white")
    plt.close(fig)
    print("saved detail_" + name)


def waterfall(ax, steps, title):
    """steps = [(label, value, is_total)]. Green adds money, red costs money, navy = result."""
    run = 0.0
    for i, (lab, v, tot) in enumerate(steps):
        a, b = (0.0, v) if tot else (run, run + v)
        col = NAVY if tot else (GREEN if v >= 0 else RED)
        ax.bar(i, b - a, bottom=a, color=col, width=0.62, linewidth=0)
        down = v < 0 and not tot                          # costs: label under the bar end
        ax.annotate(f"{'+' if v >= 0 else '−'}{abs(v):,.0f}", (i, min(a, b) if down else max(a, b)),
                    xytext=(0, -4 if down else 4), textcoords="offset points", ha="center",
                    va="top" if down else "bottom", fontsize=12, fontweight="bold", color=INK)
        if not tot:
            if i < len(steps) - 1:
                ax.plot([i + 0.31, i + 0.69], [b, b], color=MUTED, lw=0.8, ls=":")
            run = b
    ax.axhline(0, color=MUTED, lw=1)
    ax.set_xticks(range(len(steps)), [s[0] for s in steps], fontsize=12, color=INK)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
    ax.set_title(title)
    path = np.cumsum([s[1] for s in steps if not s[2]])
    lo = min(0, path.min(), min(s[1] for s in steps if s[2]))
    hi = max(0, path.max(), max(s[1] for s in steps if s[2]))
    ax.set_ylim(lo - 0.12 * (hi - lo), hi + 0.14 * (hi - lo))


# ---- 1+2. waterfalls for the example note ----
other = ex["VolRemark"] + ex["LotRounding"] + ex["Residual"] + ex["MarkupEdge"]
fig, ax = plt.subplots(figsize=(6.0, 4.0))
waterfall(ax, [("Bond\nleg", ex["BondLeg"], False), ("Put premium\ngiven", ex["PremiumGiven"], False),
               ("Put\npayoff", ex["PutPayoff"], False), ("Hedge\ntrading", ex["HedgeTrading"], False),
               ("Margin\n& costs", ex["MarginLeg"] + ex["Costs"] + ex["Dividends"], False), ("Profit", ex["HedgedPnL"], True)],
          "What happened to the money (THB)")
save(fig, "waterfall_money")

fig, ax = plt.subplots(figsize=(6.0, 4.0))
waterfall(ax, [("Gamma gains\n(re-hedging)", ex["Gamma"], False), ("Theta\n(time decay)", ex["Theta"], False),
               ("Vol re-mark\n& other", other, False),
               ("Profit", ex["HedgedPnL"] - ex["MarginLeg"] - ex["Costs"] - ex["BondLeg"], True)],
          "Why: the put + hedge result (THB)")
save(fig, "waterfall_why")

# ---- 3. window by window ----
w = [r for r in d["windowsTable"] if abs(r["k"] - K) < 1e-9]
m = np.array([r["m"] for r in w])
fig, ax = plt.subplots(figsize=(8.0, 4.9))
real = m <= 2
ax.axvspan(-0.5, real.sum() - 0.5, color=REAL_BAND, zorder=0)
ax.text(real.sum() / 2 - 0.5, 0.97, "real\nproduct", transform=ax.get_xaxis_transform(), ha="center", va="top",
        fontsize=11, color="#9A6700")
x = np.arange(len(m))
ax.bar(x - 0.2, [r["pnl"] for r in w], 0.4, color=HEDGED, label="Delta hedged", linewidth=0)
ax.bar(x + 0.2, [r["noh"] for r in w], 0.4, color=NOHEDGE, label="No hedge", linewidth=0)
lo_v = min(min(r["pnl"] for r in w), min(r["noh"] for r in w), 0)
hi_v = max(max(r["pnl"] for r in w), max(r["noh"] for r in w), 0)
ax.set_ylim(lo_v - 0.22 * (hi_v - lo_v), hi_v + 0.15 * (hi_v - lo_v))
row_y = lo_v - 0.12 * (hi_v - lo_v)                       # one row of hedged values under the bars
for xi, r in zip(x, w):
    ax.text(xi, row_y, f"{r['pnl']:+.1f}".replace("-", "−"), ha="center", va="center", fontsize=11, color=HEDGED, fontweight="bold")
ax.axhline(0, color=MUTED, lw=1)
ax.set_xticks(x, [f"{v}m" for v in m])
ax.set_xlabel("Window = months between the sale date and today  ·  blue numbers = hedged P&L, %")
ax.yaxis.set_major_formatter(pctfmt)
ax.set_title(f"P&L today by window, % of notional (strike {K:.0%})")
ax.legend(loc="upper right", ncol=2)
save(fig, "windows")

# ---- 4. histogram hedged vs no hedge ----
h = d["hist"]
fig, ax = plt.subplots(figsize=(8.0, 4.9))
xb = np.arange(len(h["bins"]))
ax.bar(xb, h["nohedge"], 0.92, color=NOHEDGE, alpha=0.85, label=f"No hedge (SD {h['sdN']:.2f}%)", linewidth=0)
ax.bar(xb, h["hedged"], 0.92, color=HEDGED, alpha=0.85, label=f"Delta hedged (SD {h['sdH']:.2f}%)", linewidth=0)
edges = [int(e) for e in h["edges"]]
ticks = [i for i, e in enumerate(edges) if e % 20 == 0]
ax.set_xticks(ticks, [f"{edges[i]:+d}%".replace("-", "−") if edges[i] else "0%" for i in ticks])
ax.set_xlabel(f"P&L per note, % of notional ({h['step']}% buckets)")
ax.set_ylabel("Number of notes")
ax.set_title(f"All {h['n']:,} notes with strike {K:.0%}, every start date and tenor")
ax.legend(loc="upper right")
save(fig, "histogram")

# ---- 5. vol gap scatter ----
fig, ax = plt.subplots(figsize=(8.0, 4.9))
cols = {"2-3 months": "#84B9F3", "4-7 months": HEDGED, "8-12 months": "#0E3D7E"}
for g, c in cols.items():
    sd = d["scatter"][g]
    ax.scatter(sd["x"], sd["y"], s=12, color=c, alpha=0.6, linewidths=0, label=g.replace("-", "–"))
ax.axhline(0, color=MUTED, lw=1); ax.axvline(0, color=MUTED, lw=1)
ax.grid(axis="x", color=GRID)
ax.set_xlabel("Realised vol − priced vol, vol points  (right = the stock moved MORE than priced)")
ax.yaxis.set_major_formatter(pctfmt)
ax.set_title(f"Hedged P&L vs the vol gap (one dot = one note, strike {K:.0%})")
ax.text(0.98, 0.04, "Maybank wins", transform=ax.transAxes, ha="right", color=GREEN, fontsize=12, fontweight="bold")
ax.text(0.02, 0.92, "Maybank loses", transform=ax.transAxes, ha="left", color=RED, fontsize=12, fontweight="bold")
ax.legend(title="Tenor", loc="lower right", bbox_to_anchor=(1.0, 0.1), markerscale=2, title_fontsize=12)
save(fig, "vol_gap")

# ---- 6. tenor stress test ----
t = d["tenor"]
tm = np.array(t["TenorM"])
fig, ax = plt.subplots(figsize=(8.0, 4.9))
ax.axvspan(tm.min() - 0.5, 2.5, color=REAL_BAND, zorder=0)
ax.text(2, 0.02, "real\nproduct", transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=11, color="#9A6700")
ax.plot(tm, t["SDNoHedgePct"], color=NOHEDGE, lw=2.5, marker="o", ms=6, label="No hedge")
ax.plot(tm, t["SDHedgedPct"], color=HEDGED, lw=2.5, marker="o", ms=6, label="Delta hedged")
for xi, yh, yn, rc in zip(tm, t["SDHedgedPct"], t["SDNoHedgePct"], t["RiskCut"]):
    ax.plot([xi, xi], sorted([yh, yn]), color=GRID, lw=1, zorder=0)
    ax.annotate(f"{rc:.1f}x", (xi, max(yh, yn)), xytext=(0, 9), textcoords="offset points", ha="center",
                fontsize=10, color=RED if rc < 1 else MUTED, fontweight="bold" if rc < 1 else "normal")
ax.set_xticks(tm, [f"{v}m" for v in tm])
ax.set_ylim(0, max(max(t["SDNoHedgePct"]), max(t["SDHedgedPct"])) * 1.18)
ax.yaxis.set_major_formatter(pctfmt)
ax.set_xlabel("Tenor (life of the note)   ·   numbers = risk cut (no hedge ÷ hedged; red = below 1x)")
ax.set_title(f"Spread of P&L (SD, % of notional) by tenor, strike {K:.0%}")
ax.legend(loc="lower right")
save(fig, "tenor")

# ---- 7. margin needed ----
mg = d["margin"][str(K)]
fig, ax = plt.subplots(figsize=(8.0, 4.9))
xm = np.arange(len(mg["tenor"]))
ax.axvspan(-0.5, sum(1 for v in mg["tenor"] if v <= 2) - 0.5, color=REAL_BAND, zorder=0)
ax.bar(xm - 0.2, mg["m90"], 0.4, color=NAVY, label="Margin so 90% of notes make money", linewidth=0)
ax.bar(xm + 0.2, mg["mavg"], 0.4, color=GOLD, label="Margin so the AVERAGE note makes money", linewidth=0)
for xi, v in zip(xm, mg["m90"]):
    ax.annotate(f"{v:.1f}", (xi - 0.2, v), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=10,
                color=NAVY, fontweight="bold")
ax.set_xticks(xm, [f"{v}m" for v in mg["tenor"]])
ax.set_ylim(0, max(mg["m90"]) * 1.35)
ax.yaxis.set_major_formatter(lambda v, _: f"{v:.1f}%")
ax.set_xlabel("Tenor (life of the note)")
ax.set_title(f"Upfront margin needed, % of notional (strike {K:.0%})")
ax.legend(loc="upper left")
save(fig, "margin")
