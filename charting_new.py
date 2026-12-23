import pandas as pd
import matplotlib.pyplot as plt

# Chart: Vol (x axis) vs Coupon p.a. (y axis), one dot per stock
#  - blue dots   = stocks whose New UF is above the min UF
#  - orange dots = stocks whose New UF sits at the min UF (the limit)
FILE = "new_coupon_test.xlsx"     # change to your file name
SHEET = 0                    # 0 = first sheet, or write the sheet name in quotes
UF_MIN = -1.0                # the min UF used in your sheet
SHOW_NAMES = True            # write the ticker next to each dot

BLUE, ORANGE = "#257de0", "#f47230"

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
ax.scatter(df.loc[~at_min, vol_col], df.loc[~at_min, "Coupon (p.a.)"], s=70, color=BLUE,
           edgecolor="white", lw=2, zorder=3, label=f"New UF above {UF_MIN:g}")
ax.scatter(df.loc[at_min, vol_col], df.loc[at_min, "Coupon (p.a.)"], s=70, color=ORANGE,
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
ax.legend(frameon=False, fontsize=9, loc="lower left")
fig.tight_layout()
fig.savefig("coupon_vol_chart.png", dpi=150)
print("Saved coupon_vol_chart.png")
plt.show()
