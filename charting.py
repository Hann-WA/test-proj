import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# Chart: Vol (x) vs Coupon p.a. (y)
#  - blue dots   = US stocks from the coupon sheet (their coupon today)
#  - orange dots = Thai benchmark stocks
#  - orange line = benchmark ladder with equal division (the target coupon)
#  - orange dashed = the same ladder minus the currency adjustment (6)
#  - aqua dashed   = peer line: straight-line fit through the US stocks
#  - blue rings    = the coupon each US stock gets with its NEW UF (from new_uf_v1.xlsx)
#                    coupon with new UF = (premium - new UF) x 12 / months
# Bottom chart: the new UF itself by vol, with the min UF line
BENCH_FILE = "benchmark.xlsx"     # change to your file name
SHEET_FILE = "coupon.xlsx"   # change to your file name
NEW_UF_FILE = "new_uf_v1.xlsx"    # your output file: Stock, UF
UF_MIN = -2.0                     # min UF line on the bottom chart
CCY_ADJ = 6.0                     # currency adjustment (coupon points p.a.)
STEP = 1.0                        # equal division step
SHOW_NAMES = True                 # write the ticker next to each US dot

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"

# ---------- load ----------
bench = pd.read_excel(BENCH_FILE)
sheet = pd.read_excel(SHEET_FILE)
bench.columns = bench.columns.str.strip()
sheet.columns = sheet.columns.str.strip()
sheet["Coupon (p.a.)"] = pd.to_numeric(sheet["Coupon (p.a.)"], errors="coerce")
sheet["Vol."] = pd.to_numeric(sheet["Vol."], errors="coerce")
sheet = sheet.dropna(subset=["Coupon (p.a.)", "Vol."]).reset_index(drop=True)

# ---------- new UF: match each stock to its new UF ----------
new_uf = pd.read_excel(NEW_UF_FILE)
new_uf.columns = new_uf.columns.str.strip()
if len(new_uf) == len(sheet) and (new_uf["Stock"].values == sheet["BBG Code 1"].values).all():
    sheet["New UF"] = new_uf["UF"].values              # same rows, same order
else:                                                  # match by ticker name
    first_uf = new_uf.drop_duplicates("Stock").set_index("Stock")["UF"]
    sheet["New UF"] = sheet["BBG Code 1"].map(first_uf)
missing = sheet[sheet["New UF"].isna()]["BBG Code 1"].tolist()
if missing:
    print("No new UF found for:", missing)
sheet["Premium"] = sheet["Coupon (p.a.)"] * sheet["Months"] / 12 + sheet["UF"]
sheet["Coupon with new UF"] = (sheet["Premium"] - sheet["New UF"]) * 12 / sheet["Months"]

# ---------- benchmark ladder (same rule as uf_benchmark_ladder.py) ----------
ladder = bench.groupby("Vol.")["Coupon (p.a.)"].min().sort_index()
vols, cpns = ladder.index.values, ladder.values

def target_coupon(vol):
    if vol >= vols[-1]:
        return cpns[-1]
    if vol < vols[0]:
        lo_v, hi_v, lo_c, hi_c = 0.0, vols[0], 0.0, cpns[0]
    else:
        i = np.searchsorted(vols, vol, side="right") - 1
        lo_v, hi_v, lo_c, hi_c = vols[i], vols[i + 1], cpns[i], cpns[i + 1]
    exact = lo_c + (vol - lo_v) / (hi_v - lo_v) * (hi_c - lo_c)
    return lo_c + np.floor((exact - lo_c) / STEP + 1e-9) * STEP

x_max = max(sheet["Vol."].max(), vols[-1]) + 5
xs = np.linspace(vols[0], x_max, 1500)
ladder_line = np.array([target_coupon(v) for v in xs])

# ---------- peer line (US stocks only) ----------
slope, intercept = np.polyfit(sheet["Vol."], sheet["Coupon (p.a.)"], 1)

# ---------- draw ----------
fig, (ax, ax2) = plt.subplots(2, 1, figsize=(11, 11), sharex=True,
                              gridspec_kw={"height_ratios": [2, 1]})
ax.plot(xs, ladder_line, color=ORANGE, lw=2, label="Benchmark ladder (target coupon)")
ax.plot(xs, ladder_line - CCY_ADJ, color=ORANGE, lw=2, ls="--",
        label=f"Ladder minus {CCY_ADJ:g} (currency)")
px = np.linspace(sheet["Vol."].min(), sheet["Vol."].max(), 50)   # only where US data is
ax.plot(px, intercept + slope * px, color=AQUA, lw=2, ls="--",
        label=f"Peer line, US stocks (slope {slope:+.2f} per vol point)")
ax.scatter(bench["Vol."], bench["Coupon (p.a.)"], s=70, color=ORANGE,
           edgecolor="white", lw=2, zorder=3, label="Benchmark stocks (Thai)")
ax.scatter(sheet["Vol."], sheet["Coupon (p.a.)"], s=60, color=BLUE,
           edgecolor="white", lw=2, zorder=4, label="US stocks: coupon today")
ax.scatter(sheet["Vol."], sheet["Coupon with new UF"], s=60, facecolor="white",
           edgecolor=BLUE, lw=2, zorder=4, label="US stocks: coupon with new UF")
for _, r in sheet.dropna(subset=["New UF"]).iterrows():   # thin arrow: today -> new
    ax.annotate("", xy=(r["Vol."], r["Coupon with new UF"]), xytext=(r["Vol."], r["Coupon (p.a.)"]),
                arrowprops=dict(arrowstyle="->", color="#9c9c9c", lw=1), zorder=2)

if SHOW_NAMES:
    for _, r in sheet.iterrows():
        ax.annotate(str(r["BBG Code 1"]).replace(" US", ""), (r["Vol."], r["Coupon (p.a.)"]),
                    xytext=(4, 4), textcoords="offset points", fontsize=7, color="#666666")

ax.set_ylabel("Coupon (p.a.)")
ax.set_title("Vol vs coupon: US coupon sheet against the Thai benchmark ladder", loc="left")
ax.grid(color="#e6e6e6", lw=0.8)
ax.set_axisbelow(True)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
ax.legend(frameon=False, fontsize=9, loc="lower right")
# ---------- bottom chart: new UF by vol ----------
ax2.axhline(UF_MIN, color="#666666", lw=1.5, ls=":", label=f"Min UF {UF_MIN:g}")
ax2.axhline(0, color="#cccccc", lw=1)
ax2.scatter(sheet["Vol."], sheet["New UF"], s=60, color=BLUE, edgecolor="white", lw=2,
            zorder=3, label="New UF")
if SHOW_NAMES:
    for _, r in sheet.dropna(subset=["New UF"]).iterrows():
        ax2.annotate(str(r["BBG Code 1"]).replace(" US", ""), (r["Vol."], r["New UF"]),
                     xytext=(4, 4), textcoords="offset points", fontsize=7, color="#666666")
hit = (sheet["New UF"] <= UF_MIN + 1e-9).sum()
ax2.set_title(f"New UF by vol  ({hit} of {sheet['New UF'].notna().sum()} stocks at the min UF)", loc="left")
ax2.set_xlabel("Vol.")
ax2.set_ylabel("New UF (% of notional)")
ax2.grid(color="#e6e6e6", lw=0.8)
ax2.set_axisbelow(True)
for side in ("top", "right"):
    ax2.spines[side].set_visible(False)
ax2.legend(frameon=False, fontsize=9, loc="upper left")
fig.tight_layout()
fig.savefig("vol_coupon_chart.png", dpi=150)
print("Saved vol_coupon_chart.png")
plt.show()
