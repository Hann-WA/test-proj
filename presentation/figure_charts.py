# presentation/figure_charts.py
# Draws the 4 chart pictures for the FIGURES deck in the Poppins font (PNG, names start with "fig_").
# Poppins is loaded from presentation/fonts/, so it works even if the font is not installed.
# Reads presentation/deck_data.json (run make_deck_data.py first).
#   python presentation/figure_charts.py

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE / "charts"
OUT.mkdir(exist_ok=True)
d = json.loads((HERE / "deck_data.json").read_text())

for ttf in (HERE / "fonts").glob("Poppins-*.ttf"):            # use Poppins without installing it
    font_manager.fontManager.addfont(str(ttf))

INK, MUTED, GRID = "#1F2937", "#6B7280", "#E5E7EB"
HEDGED, NOHEDGE, GREEN, RED, NAVY = "#257DE0", "#F47230", "#0AAC23", "#DC3C3D", "#14213D"
REAL_BAND, REAL_INK = "#FEF3DC", "#9A6700"
plt.rcParams.update({
    "font.family": ["Poppins", "DejaVu Sans"], "font.size": 15,
    "axes.edgecolor": MUTED, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.grid.axis": "y",
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "legend.frameon": False, "legend.fontsize": 15, "savefig.dpi": 220,
})
K = d["strike"]
ex = d["example"]
SIZE = (11.0, 4.6)                                             # wide pictures for a 16:9 slide
minus = lambda s: s.replace("-", "−")


def save(fig, name):
    fig.savefig(OUT / f"fig_{name}.png", bbox_inches="tight", pad_inches=0.08, facecolor="white")
    plt.close(fig)
    print("saved fig_" + name)


def no_frame(ax):
    ax.grid(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(left=False, bottom=False)
    ax.set_yticks([])


def label(ax, x, v, txt, size=17):
    ax.annotate(txt, (x, v), xytext=(0, 6 if v >= 0 else -6), textcoords="offset points", ha="center",
                va="bottom" if v >= 0 else "top", fontsize=size, fontweight="semibold", color=INK)


# ---- 1. the 2-month example: discount given -> earned back -> profit ----
given = ex["PremiumGiven"]
back = ex["PutPayoff"] + ex["HedgeTrading"] + ex["Dividends"] + ex["Costs"]
profit = ex["HedgedPnL"]
fig, ax = plt.subplots(figsize=SIZE)
ax.bar(0, given, 0.5, color=RED)
ax.bar(1, back, 0.5, bottom=given, color=GREEN)
ax.bar(2, profit, 0.5, color=NAVY if profit >= 0 else RED)
label(ax, 0, given, minus(f"{given:+,.0f}"))
label(ax, 1, given + back, minus(f"{back:+,.0f}"))
label(ax, 2, profit, minus(f"{profit:+,.0f}"))
ax.plot([0.25, 0.75], [given, given], color=MUTED, lw=1, ls=":")
ax.plot([1.25, 1.75], [given + back, given + back], color=MUTED, lw=1, ls=":")
ax.axhline(0, color=MUTED, lw=1.2)
ax.text(-0.42, 0, "0 THB  ", ha="right", va="center", color=MUTED, fontsize=14)
no_frame(ax)
ax.set_xticks([0, 1, 2], ["Discount given to the client", "Earned back (put + hedge)", "Left over = profit"], color=INK)
lo = min(0, given, given + back, profit); hi = max(0, given + back, profit)
ax.set_ylim(lo - 0.25 * (hi - lo), hi + 0.22 * (hi - lo))
save(fig, "example")

# ---- 2. every window that ends today: hedged result, green = made money ----
w = [r for r in d["windowsTable"] if abs(r["k"] - K) < 1e-9]
m = [r["m"] for r in w]
v = [r["pnl"] for r in w]
fig, ax = plt.subplots(figsize=SIZE)
ax.bar(range(len(m)), v, 0.6, color=[GREEN if x > 0 else RED for x in v])
for i, x in enumerate(v):
    label(ax, i, x, minus(f"{x:+.1f}"), size=15)
ax.axhline(0, color=MUTED, lw=1.2)
no_frame(ax)
ax.set_xticks(range(len(m)), [f"{x}m" for x in m], color=INK)
ax.get_xticklabels()[0].set_fontweight("bold")
span = max(v) - min(v)
ax.set_ylim(min(min(v), 0) - 0.22 * span, max(max(v), 0) + 0.2 * span)
ax.set_xlabel("Note sold this many months ago, ends today  ·  numbers = % of the note", fontsize=14)
save(fig, "today")

# ---- 3. hedged vs no hedge, every window ----
fig, ax = plt.subplots(figsize=SIZE)
mm = np.array(m)
real = (mm <= 2).sum()
ax.axvspan(-0.5, real - 0.5, color=REAL_BAND, zorder=0)
ax.text(real / 2 - 0.5, 0.97, "real\nproduct", transform=ax.get_xaxis_transform(), ha="center", va="top",
        fontsize=13, color=REAL_INK, linespacing=1.0)
x = np.arange(len(mm))
ax.bar(x - 0.2, [r["pnl"] for r in w], 0.4, color=HEDGED, label="Delta hedged", linewidth=0)
ax.bar(x + 0.2, [r["noh"] for r in w], 0.4, color=NOHEDGE, label="No hedge", linewidth=0)
lo_v = min(min(r["pnl"] for r in w), min(r["noh"] for r in w), 0)
hi_v = max(max(r["pnl"] for r in w), max(r["noh"] for r in w), 0)
ax.set_ylim(lo_v - 0.24 * (hi_v - lo_v), hi_v + 0.16 * (hi_v - lo_v))
row_y = lo_v - 0.13 * (hi_v - lo_v)                        # one row of hedged values under the bars
for xi, r in zip(x, w):
    ax.text(xi, row_y, minus(f"{r['pnl']:+.1f}"), ha="center", va="center", fontsize=14, color=HEDGED, fontweight="semibold")
ax.axhline(0, color=MUTED, lw=1)
ax.set_xticks(x, [f"{v}m" for v in mm])
ax.set_xlabel("Window = months between the sale date and today  ·  blue numbers = hedged P&L, %", fontsize=14)
ax.yaxis.set_major_formatter(lambda val, _: minus(f"{val:g}%"))
ax.legend(loc="upper right", ncol=2)
save(fig, "windows")

# ---- 4. histogram: hedged vs no hedge, all notes ----
h = d["hist"]
fig, ax = plt.subplots(figsize=SIZE)
xb = np.arange(len(h["bins"]))
ax.bar(xb, h["nohedge"], 0.92, color=NOHEDGE, alpha=0.85, label=f"No hedge (SD {h['sdN']:.2f}%)", linewidth=0)
ax.bar(xb, h["hedged"], 0.92, color=HEDGED, alpha=0.85, label=f"Delta hedged (SD {h['sdH']:.2f}%)", linewidth=0)
edges = [int(e) for e in h["edges"]]
ticks = [i for i, e in enumerate(edges) if e % 20 == 0]
ax.set_xticks(ticks, [minus(f"{edges[i]:+d}%") if edges[i] else "0%" for i in ticks])
ax.set_xlabel(f"P&L per note, % of notional ({h['step']}% buckets)", fontsize=14)
ax.set_ylabel("Number of notes", fontsize=14)
ax.legend(loc="upper right")
save(fig, "histogram")
