# report.py
# Step 5: turn thousands of notes into materials for YOUR report:
#   output/tables/*.csv   -> numbers (open in Excel or paste into Word)
#   output/charts/*.svg   -> pictures (insert in Word / PowerPoint)
#   output/findings.md    -> the results explained in words, numbers filled in

import numpy as np
import pandas as pd

import config as C
import svg_charts as S
from load_data import load_prices, add_vol
from one_note import run_one_note

CHART_STRIKE = C.STRIKES[0]                       # strike shown in the sliding chart
REAL_TENORS = [t for t in C.TENORS_M if t <= 2] or C.TENORS_M   # real Bull ELN = 1-2 months

px = add_vol(load_prices())
today = px.index[-1]
res = pd.read_csv(C.OUT_DIR / "all_notes.csv", parse_dates=["Start", "Maturity"])
res["PnLPct"] = 100 * res["HedgedPnL"] / C.NOTIONAL
res["NoHedgePct"] = 100 * res["UnhedgedPnL"] / C.NOTIONAL
res["VolGap"] = res["VolRealised"] - res["VolPriced"]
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


# ---------- Table B: "sold X months ago, for X months, money today?" ----------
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
                         "Notes": len(g), "StillLive": int((g["Status"] == "live").sum()),
                         "WinRate": g["Win"].mean(), "AvgPnLPct": g["PnLPct"].mean(),
                         "TotalPnL": g["HedgedPnL"].sum()})
    return pd.DataFrame(rows).round(3)


A, B, Cc = table_a(done), table_b(), table_c(res)
T = C.OUT_DIR / "tables"
A.to_csv(T / "A_by_tenor_strike.csv")
B.to_csv(T / "B_sold_X_months_ago.csv", index=False)
Cc.to_csv(T / "C_sold_in_last_X_months.csv", index=False)
print("Saved 3 tables in output/tables/")

# ---------- Charts (SVG, plain Python) ----------
G = C.OUT_DIR / "charts"
S.sliding_chart(G / "chart1_sliding.svg", px, res, CHART_STRIKE)
S.winrate_table(G / "chart2_winrate.svg", A)
S.histogram(G / "chart3_hedge_vs_nohedge.svg", done["PnLPct"], done["NoHedgePct"])
S.scatter(G / "chart4_vol_gap.svg", done)
print("Saved 4 charts in output/charts/")


# ---------- Findings: the numbers written as sentences ----------
def pct(x, d=2):
    return f"{x:+.{d}f}%"


lines = [f"# Findings: Bull ELN delta-hedge backtest on {C.PRICE_COL}", ""]
lines += [f"Data: {px.index[0]:%d %b %Y} to {today:%d %b %Y} ({len(px)} trading days). "
          f"Vol = SD of the last {C.VOL_WINDOW} daily log returns x sqrt({C.DAYS_YEAR}), mode '{C.VOL_MODE}'. "
          f"Rate {C.RATE:.3%}. Notional {C.NOTIONAL:,.0f} THB. "
          f"Strikes {', '.join(f'{k:.0%}' for k in C.STRIKES)}. Tenors {C.TENORS_M} months.", "",
          f"Notes simulated: {len(res):,} ({len(done):,} finished, {len(res) - len(done):,} still live and valued at today's price).", ""]

lines += ["## 1. Does delta hedging work?", ""]
for t, g in done.groupby("TenorM"):
    s_h, s_n = g["PnLPct"].std(), g["NoHedgePct"].std()
    lines.append(f"- {t}-month notes ({len(g):,} finished): without a hedge the P&L per note spreads "
                 f"{s_n:.2f}% of notional (1 SD); with the delta hedge only {s_h:.2f}%. "
                 f"Hedging cut the risk about {s_n / s_h:.0f} times. Average hedged P&L {pct(g['PnLPct'].mean())}, "
                 f"worst {pct(g['PnLPct'].min())}, best {pct(g['PnLPct'].max())}.")
ratio = done["NoHedgePct"].std() / done["PnLPct"].std()
lines += ["", ("Reading: YES, the hedge works. It removes most of the risk from the stock going up or down, "
               "and what is left is small." if ratio > 3 else
               "Reading: the hedge removes only part of the risk. Check the inputs (vol window, strike, N) before concluding."), ""]

corr = done["VolGap"].corr(done["PnLPct"])
up, dn = done[done["VolGap"] > 0], done[done["VolGap"] <= 0]
lines += ["## 2. Why Maybank wins or loses a little", "",
          f"- Correlation between hedged P&L and (realised vol - priced vol): {corr:.2f}.",
          f"- When the stock moved MORE than the vol we priced with ({len(up):,} notes), Maybank made money on {up['Win'].mean():.0%} of them, average {pct(up['PnLPct'].mean())}.",
          f"- When it moved LESS ({len(dn):,} notes), Maybank made money on only {dn['Win'].mean():.0%}, average {pct(dn['PnLPct'].mean())}.", "",
          "Reading: Maybank is long the put inside the note (the client sold it), so Maybank is long gamma. "
          "Re-hedging every day buys low and sells high, which earns money when the stock moves a lot, "
          "while the put loses time value (theta) every day. So the result is driven by volatility, not by direction, "
          "exactly as Black-Scholes says.", ""]

lines += ["## 3. Win rate and average P&L by tenor and strike (finished notes)", ""]
for (t, k), r in A.iterrows():
    lines.append(f"- {t}-month, strike {k:.0%}: {int(r['Notes']):,} notes, Maybank made money on {r['WinRate']:.0%}, "
                 f"average {pct(r['AvgPnLPct'])}, worst {pct(r['WorstPct'])}, best {pct(r['BestPct'])}.")
lines += ["", f"Reading: without any margin (MARGIN_PCT = {C.MARGIN_PCT}), a win rate near 50% and an average near 0 is what a fair hedge looks like. "
          "Maybank's real profit comes from the margin built into the coupon.", ""]

lines += ["## 4. The supervisor's question: one note sold X months ago, for X months", ""]
for _, r in B.iterrows():
    word = "made" if r["HedgedPnL"] > 0 else "lost"
    why = "the stock moved more than priced" if r["VolRealised"] > r["VolPriced"] else "the stock moved less than priced"
    lines.append(f"- Sold {r['Start']} for {r['SoldMonthsAgo']} months, strike {r['StrikePct']:.0%}: spot {r['S0']:g} -> {r['S_end']:g}. "
                 f"Hedged, Maybank {word} {abs(r['HedgedPnL']):,.0f} THB ({pct(100 * r['HedgedPnL'] / C.NOTIONAL)}); "
                 f"unhedged it would be {r['UnhedgedPnL']:+,.0f} THB. Priced vol {r['VolPriced']:.1%}, realised {r['VolRealised']:.1%}, so {why}.")
lines += [""]

lines += [f"## 5. All notes sold in the last X months (real tenors {REAL_TENORS})", ""]
for _, r in Cc[Cc["TenorM"].isin(REAL_TENORS)].iterrows():
    lines.append(f"- Last {r['SoldInLastM']} months, {r['TenorM']}-month notes, strike {r['StrikePct']:.0%}: "
                 f"{r['Notes']} notes ({r['StillLive']} still live), made money on {r['WinRate']:.0%}, "
                 f"average {pct(r['AvgPnLPct'])}, total {r['TotalPnL']:+,.0f} THB.")
lines += [""]

lines += ["## 6. Limits of this test", "",
          "- Hedge is rebalanced once a day at the close; real desks may trade more or less often.",
          f"- Trading cost {C.COST_BPS} bps, margin {C.MARGIN_PCT}%, dividend yield {C.DIV_YIELD:.1%} (change in config.py).",
          "- Vol comes from past prices, not from market option prices (implied vol).",
          f"- Number of shares N = Notional / Strike; hedge rounded to lots of {C.BOARD_LOT}.",
          "- Notes still live today are valued with Black-Scholes at today's price, so their P&L can still change.", "",
          "## Charts", "",
          "- charts/chart1_sliding.svg: stock price, and the P&L of each note at its start date (green = made money).",
          "- charts/chart2_winrate.svg: share of notes where Maybank made money, by tenor and strike.",
          "- charts/chart3_hedge_vs_nohedge.svg: hedged results are narrow, unhedged results are wide.",
          "- charts/chart4_vol_gap.svg: P&L follows realised minus priced vol.",
          "- charts/one_note.svg: one note traced day by day (from one_note.py)."]

(C.OUT_DIR / "findings.md").write_text("\n".join(lines), encoding="utf-8")
print("Saved output/findings.md  (open it in VS Code, then Ctrl+Shift+V for a nice view)")
