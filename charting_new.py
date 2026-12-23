import pandas as pd
import matplotlib.pyplot as plt

# Chart: Vol (x axis) vs Coupon p.a. (y axis), one dot per stock
#  - blue dots    = stocks whose New UF is above the min UF
#  - red dots     = stocks whose New UF sits at the min UF (the limit)
#  - orange line  = Thai benchmark coupon minus 5.5 (currency), lowest coupon at each vol
FILE = "new_coupon_test.xlsx"     # change to your file name
SHEET = 0                    # 0 = first sheet, or write the sheet name in quotes
UF_MIN = -1.0                # the min UF used in your sheet
CCY_ADJ = 5.5                # subtract this from the benchmark coupon
SHOW_NAMES = True            # write the ticker next to each dot

BLUE, ORANGE, RED = "#257de0", "#f47230", "#ec4647"

# ---------- benchmark (Thai, KI 80, UF 0) ----------
bench = pd.DataFrame({
    "Stock":  ["CBG TB", "CENTEL TB", "SAWAD TB", "DELTA TB", "TOP TB",
               "WHA TB", "IVL TB", "TTB TB", "TLI TB"],
    "Coupon": [53.2, 47.2, 40.8, 27.9, 25.7, 18.0, 17.3, 7.7, 7.3],
    "Vol":    [80, 70, 60, 40, 40, 30, 30, 20, 20],
})
bench["Coupon adj"] = bench["Coupon"] - CCY_ADJ
# one point per vol level: the lowest coupon (e.g. vol 40 -> TOP 25.7, not DELTA 27.9)
bench_line = bench.groupby("Vol")["Coupon adj"].min().sort_index()

# ---------- load ----------
df = pd.read_excel(FILE, sheet_name=SHEET)
df.columns = df.columns.str.strip()
vol_col = "Vol" if "Vol" in df.columns else "Vol."          # works with "Vol" or "Vol."
for col in ["Coupon (p.a.)", vol_col, "New UF"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")
df = df.dropna(subset=["Coupon (p.a.)", vol_col])

at_min = df["New UF"] <= UF_MIN + 1e-9

# ---------- draw ----------
fig, ax = plt.subplots(figsize=(11, 6.5))
ax.plot(bench_line.index, bench_line.values, color=ORANGE, lw=2, marker="D", ms=6,
        markeredgecolor="white", zorder=2, label=f"Benchmark coupon minus {CCY_ADJ:g}")
for v, c in bench_line.items():
    ax.annotate(f"{c:.1f}", (v, c), xytext=(-8, 8), textcoords="offset points",
                fontsize=8, color=ORANGE)
ax.scatter(df.loc[~at_min, vol_col], df.loc[~at_min, "Coupon (p.a.)"], s=70, color=BLUE,
           edgecolor="white", lw=2, zorder=3, label=f"New UF above {UF_MIN:g}")
ax.scatter(df.loc[at_min, vol_col], df.loc[at_min, "Coupon (p.a.)"], s=70, color=RED,
           edgecolor="white", lw=2, zorder=3, label=f"New UF at the min ({UF_MIN:g})")

if SHOW_NAMES:
    for _, r in df.iterrows():
        ax.annotate(str(r["BBG Code 1"]).replace(" US", ""), (r[vol_col], r["Coupon (p.a.)"]),
                    xytext=(5, 4), textcoords="offset points", fontsize=8, color="#666666")

ax.set_xlabel("Vol")
ax.set_ylabel("Coupon (p.a.)")
ax.set_title(f"Coupon vs vol  ({at_min.sum()} of {len(df)} stocks at the min UF)", loc="left")
ax.grid(color="#e6e6e6", lw=0.8)
ax.set_axisbelow(True)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
ax.legend(frameon=False, fontsize=9, loc="lower right")
fig.tight_layout()
fig.savefig("coupon_vol_chart.png", dpi=150)
print("Saved coupon_vol_chart.png")
plt.show()
