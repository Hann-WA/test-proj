# presentation/deck_charts.py
# Draws the 3 simple chart pictures for the slide deck (PNG).
# Reads presentation/deck_data.json (run make_deck_data.py first).
#   python presentation/deck_charts.py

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
HEDGED, NOHEDGE, GREEN, RED, NAVY = "#257DE0", "#F47230", "#0AAC23", "#DC3C3D", "#14213D"

plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"], "font.size": 15,
    "axes.edgecolor": MUTED, "axes.labelcolor": MUTED, "xtick.color": INK, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.grid": False, "legend.frameon": False, "legend.fontsize": 15, "savefig.dpi": 220,
})
K = d["strike"]
ex = d["example"]


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", bbox_inches="tight", pad_inches=0.08, facecolor="white")
    plt.close(fig)
    print("saved", name)


def label(ax, x, v, txt, color=INK, size=16):
    """Value label just above (or below) the end of a bar."""
    ax.annotate(txt, (x, v), xytext=(0, 6 if v >= 0 else -6), textcoords="offset points", ha="center",
                va="bottom" if v >= 0 else "top", fontsize=size, fontweight="bold", color=color)


# ---- 1. one note: discount given -> earned back -> profit (3 bars) ----
given = ex["PremiumGiven"]
back = ex["PutPayoff"] + ex["HedgeTrading"] + ex["Dividends"] + ex["Costs"]
profit = ex["HedgedPnL"]
fig, ax = plt.subplots(figsize=(7.6, 4.6))
ax.bar(0, given, 0.55, color=RED)                       # from 0 down
ax.bar(1, back, 0.55, bottom=given, color=GREEN)        # from the bottom of bar 1 back up
ax.bar(2, profit, 0.55, color=NAVY if profit >= 0 else RED)
label(ax, 0, given, f"−{abs(given):,.0f}")
label(ax, 1, given + back, f"+{back:,.0f}" if back >= 0 else f"−{abs(back):,.0f}")
label(ax, 2, profit, f"{'+' if profit >= 0 else '−'}{abs(profit):,.0f}")
ax.plot([0.275, 0.725], [given, given], color=MUTED, lw=1, ls=":")
ax.plot([1.275, 1.725], [given + back, given + back], color=MUTED, lw=1, ls=":")
ax.axhline(0, color=MUTED, lw=1.2)
ax.set_xticks([0, 1, 2], ["Discount given\nto the client", "Earned back\n(put + hedge)", "Left over\n= profit"])
ax.set_yticks([])
top = max(0, given + back, profit)
lo = min(0, given, given + back, profit); hi = max(0, given + back, profit)
ax.set_ylim(lo - 0.25 * (hi - lo), hi + 0.25 * (hi - lo))
ax.text(-0.45, 0, "0 THB ", ha="right", va="center", color=MUTED, fontsize=13)
ax.spines["bottom"].set_visible(False); ax.tick_params(bottom=False)
save(fig, "simple_example")

# ---- 2. every window ending today: hedged result only, green = made money ----
w = [r for r in d["windowsTable"] if abs(r["k"] - K) < 1e-9]
m = [r["m"] for r in w]
v = [r["pnl"] for r in w]
fig, ax = plt.subplots(figsize=(8.4, 4.6))
ax.bar(range(len(m)), v, 0.6, color=[GREEN if x > 0 else RED for x in v])
for i, x in enumerate(v):
    label(ax, i, x, f"{x:+.1f}".replace("-", "−"), size=14)
ax.axhline(0, color=MUTED, lw=1.2)
ax.set_xticks(range(len(m)), [f"{x}m" for x in m])
ax.set_yticks([])
span = max(v) - min(v)
ax.set_ylim(min(v) - 0.25 * span, max(v) + 0.25 * span)
ax.set_xlabel("Note sold this many months ago, ends today  ·  numbers = % of the note", fontsize=14)
ax.get_xticklabels()[0].set_fontweight("bold")
ax.spines["bottom"].set_visible(False); ax.tick_params(bottom=False)
save(fig, "simple_today")

# ---- 3. how much the result can swing: no hedge vs hedge, short vs long notes ----
t = d["tenor"]
groups = [f"{t['TenorM'][0]}-month notes\n(real product)", f"{t['TenorM'][-1]}-month notes\n(stress test)"]
noh = [t["SDNoHedgePct"][0], t["SDNoHedgePct"][-1]]
hed = [t["SDHedgedPct"][0], t["SDHedgedPct"][-1]]
fig, ax = plt.subplots(figsize=(7.6, 4.6))
x = np.arange(2)
ax.bar(x - 0.2, noh, 0.38, color=NOHEDGE, label="No hedge")
ax.bar(x + 0.2, hed, 0.38, color=HEDGED, label="With delta hedge")
for i in range(2):
    label(ax, i - 0.2, noh[i], f"±{noh[i]:.1f}%")
    label(ax, i + 0.2, hed[i], f"±{hed[i]:.1f}%")
ax.axhline(0, color=MUTED, lw=1.2)
ax.set_xticks(x, groups)
ax.set_yticks([])
ax.set_ylim(0, max(noh) * 1.3)
ax.legend(loc="upper left", ncol=2)
save(fig, "simple_swing")
