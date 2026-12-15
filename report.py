# report.py
# Step 5: turn thousands of notes into answers + pictures.

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

import config as C
from load_data import load_prices, add_vol
from one_note import run_one_note

CHART_STRIKE = C.STRIKES[0]          # which strike to show in the sliding chart

px = add_vol(load_prices())
today = px.index[-1]
res = pd.read_csv(C.OUT_DIR / "all_notes.csv", parse_dates=["Start", "Maturity"])
res["PnLPct"] = 100 * res["HedgedPnL"] / C.NOTIONAL
res["NoHedgePct"] = 100 * res["UnhedgedPnL"] / C.NOTIONAL
done = res[res["Status"] == "matured"]


# ---------- Table A: does hedging work? (finished notes only) ----------
def table_a(df):
    g = df.groupby(["TenorM", "StrikePct"])
    return g.agg(Notes=("PnLPct", "size"),
                 WinRate=("Win", "mean"),
                 AvgPnLPct=("PnLPct", "mean"),
                 WorstPct=("PnLPct", "min"),
                 BestPct=("PnLPct", "max"),
                 SpreadHedged=("PnLPct", "std"),
                 SpreadNoHedge=("NoHedgePct", "std")).round(3)


# ---------- Table B: the supervisor's question ----------
# "If we sold a note X months ago, for X months, do we make money today?"
def table_b():
    rows = []
    for m in C.LOOKBACKS_M:
        start = px.index[px.index <= today - pd.DateOffset(months=m)][-1]
        for k in C.STRIKES:
            _, s = run_one_note(px, start, m, k)
            rows.append({"SoldMonthsAgo": m, "Start": s["Start"].date(),
                         "Maturity": s["Maturity"].date(), "StrikePct": k,
                         "S0": s["S0"], "S_end": s["S_end"],
                         "VolPriced": s["VolPriced"], "VolRealised": s["VolRealised"],
                         "HedgedPnL": s["HedgedPnL"], "UnhedgedPnL": s["UnhedgedPnL"]})
    return pd.DataFrame(rows).round(4)


# ---------- Table C: every note sold in the last X months (sliding) ----------
def table_c(df):
    rows = []
    for m in C.LOOKBACKS_M:
        sub = df[df["Start"] >= today - pd.DateOffset(months=m)]
        for (t, k), g in sub.groupby(["TenorM", "StrikePct"]):
            rows.append({"SoldInLastM": m, "TenorM": t, "StrikePct": k,
                         "Notes": len(g), "StillLive": (g["Status"] == "live").sum(),
                         "WinRate": g["Win"].mean(), "AvgPnLPct": g["PnLPct"].mean(),
                         "TotalPnL": g["HedgedPnL"].sum()})
    return pd.DataFrame(rows).round(3)


A, B, Cc = table_a(done), table_b(), table_c(res)
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", None)
print("\nTABLE A - finished notes, P&L in % of notional\n", A)
print("\nTABLE B - sold X months ago, for X months\n", B.to_string(index=False))
print("\nTABLE C - all notes sold in the last X months\n", Cc.to_string(index=False))


# ---------- Chart 1: the sliding picture ----------
tenors = sorted(res["TenorM"].unique())
fig, ax = plt.subplots(len(tenors) + 1, 1, figsize=(11, 2.2 * (len(tenors) + 1)), sharex=True)
ax[0].plot(px.index, px["Close"], color="black")
ax[0].set_title(f"Stock price, and P&L of each note by its start date (strike {CHART_STRIKE:.0%})")
for a, t in zip(ax[1:], tenors):
    d = res[(res["TenorM"] == t) & (res["StrikePct"] == CHART_STRIKE)]
    colors = ["seagreen" if w else "crimson" for w in d["Win"]]
    a.bar(d["Start"], d["PnLPct"], color=colors, width=1.5)
    a.axhline(0, color="grey", lw=0.8)
    a.set_ylabel(f"{t}m note\n% notional")
fig.tight_layout(); fig.savefig(C.OUT_DIR / "chart1_sliding.png", dpi=120)

# ---------- Chart 2: win-rate heatmap ----------
plt.figure(figsize=(6, 4))
sns.heatmap(A["WinRate"].unstack(), annot=True, fmt=".0%", cmap="RdYlGn", vmin=0, vmax=1)
plt.title("Share of finished notes where Maybank made money")
plt.tight_layout(); plt.savefig(C.OUT_DIR / "chart2_winrate.png", dpi=120)

# ---------- Chart 3: hedged vs no hedge ----------
plt.figure(figsize=(8, 4))
sns.histplot(done["NoHedgePct"], color="orange", label="No hedge", bins=60, stat="density")
sns.histplot(done["PnLPct"], color="steelblue", label="Delta hedged", bins=60, stat="density")
plt.xlabel("P&L per note, % of notional"); plt.legend()
plt.title("Hedging makes the result narrow and close to zero")
plt.tight_layout(); plt.savefig(C.OUT_DIR / "chart3_hedge_vs_nohedge.png", dpi=120)

# ---------- Chart 4: why we win or lose ----------
done = done.assign(VolGap=done["VolRealised"] - done["VolPriced"])
plt.figure(figsize=(7, 5))
sns.scatterplot(data=done, x="VolGap", y="PnLPct", hue="TenorM", palette="viridis", s=12)
plt.axhline(0, color="grey", lw=0.8); plt.axvline(0, color="grey", lw=0.8)
plt.xlabel("Realised vol - priced vol"); plt.ylabel("Hedged P&L, % of notional")
plt.title("Maybank is long the put: it wins when the stock moves MORE than priced")
plt.tight_layout(); plt.savefig(C.OUT_DIR / "chart4_vol_gap.png", dpi=120)

# ---------- Save the tables ----------
try:
    with pd.ExcelWriter(C.OUT_DIR / "report.xlsx") as xl:
        A.to_excel(xl, sheet_name="A_by_tenor_strike")
        B.to_excel(xl, sheet_name="B_sold_X_months_ago", index=False)
        Cc.to_excel(xl, sheet_name="C_last_X_months", index=False)
        res.to_excel(xl, sheet_name="all_notes", index=False)
    print("\nSaved output/report.xlsx and 4 charts")
except ImportError:                       # openpyxl not installed
    A.to_csv(C.OUT_DIR / "table_a.csv"); B.to_csv(C.OUT_DIR / "table_b.csv", index=False)
    Cc.to_csv(C.OUT_DIR / "table_c.csv", index=False)
    print("\nSaved CSV tables and 4 charts (install openpyxl for Excel)")
