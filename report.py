# report.py
# Step 5: turn the notes in table D into materials for the report:
#   output/tables/*.csv   -> numbers (open in Excel or paste into Word)
#   output/charts/*       -> pictures (PNG, or SVG if matplotlib is blocked)
#   output/findings.md    -> the results written as sentences, numbers filled in
# Run backtest.py first (it makes output/tables/D_every_note.csv).

import numpy as np
import pandas as pd

import config as C
from load_data import get_data, warn, save_csv, PLACEHOLDER, WARNING, DATA_SOURCE
from one_note import prepare, run_note

T = C.TABLE_DIR
SMALL_SAMPLE = 5          # warn when fewer independent (non-overlapping) notes than this


# ------------------------------------------------------------------
# Load
# ------------------------------------------------------------------
def load_notes():
    D = pd.read_csv(T / "D_every_note.csv", parse_dates=["Start", "Maturity"])
    D = D.drop(columns=["DATA_WARNING"], errors="ignore")
    D["VolGap"] = D["VolRealised"] - D["VolPriced"]
    return D


def main_view(D):
    """'Do we make money today?' notes: windows + daily starts (all mature today)."""
    m = D[D["Kind"].isin(["Window", "Daily"])]
    return m.sort_values("Kind").drop_duplicates(["Start", "StrikePct"], keep="first")


# ------------------------------------------------------------------
# Tables
# ------------------------------------------------------------------
def table_a(df):
    """By tenor and strike: count, win rate, average / worst / best, SD hedged vs unhedged."""
    g = df.groupby(["TenorM", "StrikePct"])
    A = g.agg(Notes=("PnLPct", "size"), WinRate=("Win", "mean"),
              AvgPnLTHB=("HedgedPnL", "mean"), WorstTHB=("HedgedPnL", "min"), BestTHB=("HedgedPnL", "max"),
              AvgPnLPct=("PnLPct", "mean"), WorstPct=("PnLPct", "min"), BestPct=("PnLPct", "max"),
              SDHedgedPct=("PnLPct", "std"), SDNoHedgePct=("NoHedgePct", "std"),
              WinRateNoHedge=("WinNoHedge", "mean"), AvgNoHedgePct=("NoHedgePct", "mean"))
    A["RiskCut"] = A["SDNoHedgePct"] / A["SDHedgedPct"]
    return A


def independent_notes(rob, X):
    """Rough number of NON-overlapping X-month notes that fit in the data."""
    g = rob[rob["TenorM"] == X]
    if g.empty:
        return 0
    span = (g["Maturity"].max() - g["Start"].min()).days
    return int(span // (X * 30.4375))


def table_b(D, rob):
    """One row per window x strike, with where it sits in the robustness distribution."""
    w = D[D["Kind"] == "Window"].sort_values(["TenorM", "StrikePct"]).copy()
    pct_rank, n_rob, n_ind, rob_avg = [], [], [], []
    for _, r in w.iterrows():
        g = rob[(rob["TenorM"] == r["TenorM"]) & (rob["StrikePct"] == r["StrikePct"])]
        pct_rank.append(100 * (g["PnLPct"] < r["PnLPct"]).mean() if len(g) else np.nan)
        n_rob.append(len(g)); rob_avg.append(g["PnLPct"].mean() if len(g) else np.nan)
        n_ind.append(independent_notes(rob, r["TenorM"]))
    w["BetterThanPctOfNotes"] = pct_rank
    w["RobustNotes"] = n_rob
    w["IndependentNotesApprox"] = n_ind
    w["RobustAvgPnLPct"] = rob_avg
    w["SmallSample"] = np.array(n_ind) < SMALL_SAMPLE
    w["RealProduct"] = w["TenorM"] <= C.REAL_MAX_M
    w = w.rename(columns={"Maturity": "Today", "S_T": "S_today"})
    cols = ["TenorM", "RealProduct", "StrikePct", "Start", "Today", "TenorDays", "S0", "K", "S_today",
            "ClientGetsShares", "IssuePct", "PutPremiumPct", "ClientYieldPA", "VolPriced", "VolRealised", "VolGap",
            "HedgedPnL", "PnLPct", "UnhedgedPnL", "NoHedgePct", "PremiumGiven", "PutPayoff", "HedgeTrading",
            "Gamma", "Theta", "BetterThanPctOfNotes", "RobustNotes", "IndependentNotesApprox",
            "RobustAvgPnLPct", "SmallSample"]
    return w[cols]


def table_c(D):
    c = D[D["Kind"] == "Daily"].sort_values(["StrikePct", "Start"])
    return c[["Start", "Maturity", "TenorDays", "TenorM", "StrikePct", "S0", "K", "S_T", "VolPriced",
              "VolRealised", "HedgedPnL", "PnLPct", "UnhedgedPnL", "NoHedgePct", "Win"]]


def table_e(rob):
    """Tenor answer: SD hedged vs unhedged, risk cut, win rate, average (robustness view)."""
    E = table_a(rob).reset_index()
    vg = rob.groupby(["TenorM", "StrikePct"]).agg(
        SDVolGapPts=("VolGap", lambda s: 100 * s.std()),
        AvgThetaBillPct=("Theta", lambda s: -100 * s.mean() / C.NOTIONAL),
        AvgPutPremiumPct=("PutPremiumPct", "mean")).reset_index()
    E = E.merge(vg, on=["TenorM", "StrikePct"])
    E["IndependentNotesApprox"] = E["TenorM"].map(lambda X: independent_notes(rob, X))
    E["SmallSample"] = E["IndependentNotesApprox"] < SMALL_SAMPLE
    return E[["TenorM", "StrikePct", "Notes", "IndependentNotesApprox", "SmallSample", "SDHedgedPct",
              "SDNoHedgePct", "RiskCut", "WinRate", "AvgPnLPct", "AvgPutPremiumPct", "AvgThetaBillPct",
              "SDVolGapPts"]]


def table_f(D_view, label):
    """Smallest MARGIN_PCT so that 90% of notes (and the average) make money.
    The margin is cash paid upfront, grown at r to today, so it adds the same
    amount to every piece of luck: P&L(m) = P&L without margin + m% x notional x growth."""
    d = D_view.copy()
    growth = np.exp(C.RATE * (d["TenorDays"] + d["CarryDaysToToday"]) / C.DAYS_YEAR)
    one_pct = C.NOTIONAL / 100 * growth                         # THB today per 1% margin
    base = d["HedgedPnL"] - d["MarginLeg"]                      # P&L with zero margin
    d["NeedPct"] = -base / one_pct                              # margin this note needs to break even
    d["OnePct"], d["Base"] = one_pct, base
    rows = []
    for (t, k), g in d.groupby(["TenorM", "StrikePct"]):
        m90 = max(float(np.quantile(g["NeedPct"], 0.9, method="higher")), 0.0)
        mavg = max(float(-g["Base"].mean() / g["OnePct"].mean()), 0.0)
        rows.append({"View": label, "TenorM": t, "StrikePct": k, "Notes": len(g),
                     "MarginFor90PctWin": m90, "MarginForAvgProfit": mavg,
                     "WinRateAtZeroMargin": (g["Base"] > 0).mean()})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------
# Findings (numbers written as sentences)
# ------------------------------------------------------------------
def thb(x):
    return f"{x:+,.0f} THB"


def pc(x, d=2):
    return f"{x:+.{d}f}%"


def made(x):
    return "made" if x > 0 else "lost"


def write_findings(px, D, A_main, A_rob, B, Cc, E, F, example, chart_files):
    today = px.index[-1]
    moves = 100 * px["Close"].pct_change()
    big_day = moves.abs().idxmax()
    big_move = moves[big_day]
    rob, main = D[D["Kind"] == "Robust"], main_view(D)
    k0 = C.CHART_STRIKE
    L = []
    if PLACEHOLDER:
        L += [f"> **{WARNING.strip('* ')}**", ""]
    L += [f"# Findings: Bull ELN delta-hedge backtest on {C.PRICE_COL}", "",
          f"Source: {DATA_SOURCE}. Data: {px.index[0]:%d/%m/%Y} to {today:%d/%m/%Y} ({len(px)} trading days). "
          f"**Today = last close = {today:%d/%m/%Y}** (price {px['Close'].iloc[-1]:.2f}).", "",
          f"Settings: notional {C.NOTIONAL:,.0f} THB; strikes {', '.join(f'{k:.0%}' for k in C.STRIKES)}; "
          f"rate {C.RATE:.3%} (continuous); vol = SD of last {C.VOL_WINDOW} daily log returns x sqrt({C.DAYS_YEAR}), "
          f"mode '{C.VOL_MODE}'; margin {C.MARGIN_PCT}%; vol markup {C.VOL_MARKUP:+.2%}; costs {C.COST_BPS} bps; "
          f"dividend yield {C.DIV_YIELD:.1%}; hedge rounded to {C.BOARD_LOT}-share lots: {C.ROUND_LOTS}.", "",
          f"Notes simulated: {(D['Kind'] == 'Window').sum()} window notes, {(D['Kind'] == 'Daily').sum()} daily-start notes, "
          f"{len(rob):,} robustness notes. For every note the P&L pieces add up exactly to the total (checked).", ""]

    # ---- 1. main answer ----
    L += ["## 1. Do we make money today? (sliding windows, all ending today)", "",
          "Each window = one note sold X months ago that matures today. "
          f"Real Bull ELN = up to {C.REAL_MAX_M} months; longer windows are the stress test.", ""]
    for X, g in B.groupby("TenorM"):
        g = g.set_index("StrikePct")
        r0 = g.iloc[0]
        parts = "; ".join(f"strike {k:.0%}: {thb(r['HedgedPnL'])} ({pc(r['PnLPct'])}), no hedge {pc(r['NoHedgePct'])}"
                          for k, r in g.iterrows())
        tag = "real product" if X <= C.REAL_MAX_M else "stress test"
        L.append(f"- **{X}-month window** ({tag}), sold {r0['Start']:%d/%m/%Y}, spot {r0['S0']:.2f} -> {r0['S_today']:.2f}, "
                 f"priced vol {r0['VolPriced']:.1%}, realised {r0['VolRealised']:.1%}. Hedged: {parts}.")
    w = B
    L += ["", f"Total: Maybank made money on {int((w['HedgedPnL'] > 0).sum())} of {len(w)} window notes hedged, "
          f"and on {int((w['UnhedgedPnL'] > 0).sum())} of {len(w)} with no hedge. "
          f"Average hedged {pc(w['PnLPct'].mean())}, average no hedge {pc(w['NoHedgePct'].mean())}.", "",
          ("Reading: with the delta hedge, the result of each window is much closer to zero than without it. "
           if w["PnLPct"].abs().mean() < 0.5 * w["NoHedgePct"].abs().mean() else
           "Reading: here the hedged results are NOT much smaller than the unhedged ones: most windows contain very big "
           f"one-day price jumps (largest {big_move:+.1f}% on {big_day:%d/%m/%Y}), and a daily hedge cannot follow a jump (gap risk). ") +
          "The hedged result is positive when the stock moved MORE than the vol we priced with, and negative when it moved LESS. "
          "With zero margin there is no built-in profit, so 'do we make money' depends on that vol gap, not on luck in direction.", ""]

    # ---- 2. covered bond and premium? ----
    r = example
    back = r["PutPayoff"] + r["HedgeTrading"] + r["Dividends"] + r["Costs"]
    L += [f"## 2. Did Maybank cover the bond and the premium? (example: {int(r['TenorM'])}-month window, strike {r['StrikePct']:.0%})", "",
          f"- Client paid {r['IssuePrice']:,.0f} THB = {r['IssuePct']:.3f}% of notional "
          f"(bond PV {r['BondPV']:,.0f} minus put {r['PutPremium']:,.0f}). If paid in full, the client earns "
          f"{r['ClientYieldPA']:.2f}% per year (ACT/365).",
          f"- (1) Bond: the bond part grown at {C.RATE:.3%} gives exactly the notional back: bond leg {thb(r['BondLeg'])}. Covered.",
          f"- (2) Premium: Maybank gave the client a discount (put premium) worth {thb(r['PremiumGiven'])} today. "
          f"The put payoff ({thb(r['PutPayoff'])}) plus the hedge trading ({thb(r['HedgeTrading'])}) plus costs/dividends "
          f"brought back {thb(back)}. Premium {'covered' if back + r['PremiumGiven'] >= 0 else 'NOT fully covered'}.",
          f"- (3) Profit left: margin {thb(r['MarginLeg'])} + premium result {thb(back + r['PremiumGiven'])} "
          f"= **{thb(r['HedgedPnL'])} ({pc(r['PnLPct'])})**. Without the hedge it would be {thb(r['UnhedgedPnL'])}.",
          f"- Why: re-hedging earned gamma gains of {thb(r['Gamma'])}, time decay cost {thb(r['Theta'])}, "
          f"vol re-marking and other effects {thb(r['VolRemark'] + r['LotRounding'] + r['Residual'])}.", ""]
    cov = (B["PutPayoff"] + B["HedgeTrading"] + B["PremiumGiven"] >= 0)
    L += [f"Across all {len(B)} window notes, the premium was fully covered by put payoff + hedge in {int(cov.sum())} cases. "
          "The bond is always covered (its PV grows at r to exactly the notional).", "",
          "Reading: the bond is never the problem. The real question is whether the hedge earns back the put premium "
          "Maybank gave as the discount; that happens when realised vol is at least the vol used to price the put.", ""]

    # ---- 3. daily curve ----
    if len(Cc):
        L += ["## 3. P&L today vs the day the note was sold (daily starts)", ""]
        for k, g in Cc.groupby("StrikePct"):
            best, worst = g.loc[g["PnLPct"].idxmax()], g.loc[g["PnLPct"].idxmin()]
            L.append(f"- Strike {k:.0%}: {len(g)} sale dates from {g['Start'].min():%d/%m/%Y} to {g['Start'].max():%d/%m/%Y}; "
                     f"Maybank made money on {g['Win'].mean():.0%} of them (no hedge: {(g['UnhedgedPnL'] > 0).mean():.0%}). "
                     f"Average {pc(g['PnLPct'].mean())}; best {pc(best['PnLPct'])} (sold {best['Start']:%d/%m/%Y}), "
                     f"worst {pc(worst['PnLPct'])} (sold {worst['Start']:%d/%m/%Y}). "
                     f"SD hedged {g['PnLPct'].std():.2f}% vs no hedge {g['NoHedgePct'].std():.2f}%.")
        L += ["", "Reading: neighbouring sale dates share most of their life, so the curve is smooth; "
              "a run of red days means the stock was calmer than the vol priced at that time.", ""]

    # ---- 4. robustness ----
    L += ["## 4. Is today's answer luck? (robustness: every start date in the data)", ""]
    for _, r in B[B["StrikePct"] == k0].iterrows():
        warn_txt = (f" **Warning: only about {r['IndependentNotesApprox']} non-overlapping {r['TenorM']}-month period(s) in the data, "
                    "so this distribution is thin.**" if r["SmallSample"] else "")
        L.append(f"- {r['TenorM']}-month window, strike {k0:.0%}: made {pc(r['PnLPct'])}, better than "
                 f"{r['BetterThanPctOfNotes']:.0f}% of all {r['RobustNotes']} {r['TenorM']}-month notes in the data "
                 f"(their average: {pc(r['RobustAvgPnLPct'])}).{warn_txt}")
    L += ["", "Reading: a window near 50% is a normal result; near 0% or 100% means today's window was unusually "
          "bad or good compared with history. Long tenors have many start dates but few NON-overlapping ones, "
          "so their distributions are much less reliable (all other strikes are in table B).", ""]

    # ---- 5. tenor answer ----
    e = E[E["StrikePct"] == k0].set_index("TenorM")
    short = e[e.index <= C.REAL_MAX_M]
    long = e[e.index > C.REAL_MAX_M]
    L += [f"## 5. Does delta hedging still work for 3 to 12-month notes? (strike {k0:.0%}, robustness view)", "",
          "| Tenor | Notes | Indep. | SD hedged | SD no hedge | Risk cut | Win rate | Avg P&L |",
          "|---|---|---|---|---|---|---|---|"]
    for X, r in e.iterrows():
        L.append(f"| {X}m | {r['Notes']} | {r['IndependentNotesApprox']} | {r['SDHedgedPct']:.2f}% | {r['SDNoHedgePct']:.2f}% | "
                 f"{r['RiskCut']:.1f}x | {r['WinRate']:.0%} | {pc(r['AvgPnLPct'])} |")
    works = (long["RiskCut"] > 2).all() if len(long) else True
    L += ["",
          f"- Real tenors (<= {C.REAL_MAX_M}m): hedged SD {short['SDHedgedPct'].mean():.2f}% vs no hedge "
          f"{short['SDNoHedgePct'].mean():.2f}% (risk cut {short['RiskCut'].mean():.1f}x)." if len(short) else "",
          f"- Stress tenors (3-12m): hedged SD from {long['SDHedgedPct'].min():.2f}% to {long['SDHedgedPct'].max():.2f}%, "
          f"no hedge from {long['SDNoHedgePct'].min():.2f}% to {long['SDNoHedgePct'].max():.2f}%; risk cut "
          f"{long['RiskCut'].min():.1f}x to {long['RiskCut'].max():.1f}x." if len(long) else "",
          f"- The put premium (the discount) grows from {e['AvgPutPremiumPct'].iloc[0]:.2f}% ({e.index[0]}m) to "
          f"{e['AvgPutPremiumPct'].iloc[-1]:.2f}% ({e.index[-1]}m) of notional, and the theta bill the hedge must earn back "
          f"grows from {e['AvgThetaBillPct'].iloc[0]:.2f}% to {e['AvgThetaBillPct'].iloc[-1]:.2f}%.", "",
          ("Reading: YES, delta hedging still works for 3-12 month notes in the sense that it removes most of the risk "
           "(the hedged spread is always much smaller than the unhedged one). " if works else
           ("Reading: for " + ", ".join(f"{x}m" for x in long.index[long["RiskCut"] < 1]) + " notes the hedged spread is even "
            "LARGER than with no hedge. In this period the stock rose so much that long notes with no hedge almost always ended "
            "far above the strike and just lost the discount: a steady, predictable loss. The hedged notes instead carried "
            "the full bet on vol. So for long notes the hedge did not reduce the spread here. "
            if (long["RiskCut"] < 1).any() else
            "Reading: for some long tenors the hedge removes LESS than half of the risk, so it does not work well there. ")) +
          "But the hedged spread gets WIDER as the note gets longer, because: (a) there is more time for realised vol to "
          "drift away from the vol priced on day 1, and the P&L is roughly 'gamma x (realised vol^2 - priced vol^2) x time', "
          "so a bigger and longer bet on vol; (b) more vega risk: the put is re-marked every day with a new rolling vol, "
          "and a longer put is more sensitive to vol (bigger vega); (c) more money at stake and more carry: the put premium and "
          "the theta bill are several times bigger, and the cash and hedge shares earn or pay interest for longer, so the rate "
          "assumption matters more. Also, the long-tenor results rest on very few non-overlapping periods.", ""]

    # ---- 6. why ----
    corr = rob["VolGap"].corr(rob["PnLPct"])
    up, dn = rob[rob["VolGap"] > 0], rob[rob["VolGap"] <= 0]
    L += ["## 6. Why Maybank wins or loses", "",
          f"- Correlation between hedged P&L and (realised vol - priced vol), all robustness notes: {corr:.2f}.",
          f"- Stock moved MORE than priced ({len(up):,} notes): Maybank made money on {up['Win'].mean():.0%}, average {pc(up['PnLPct'].mean())}.",
          f"- Stock moved LESS than priced ({len(dn):,} notes): made money on {dn['Win'].mean():.0%}, average {pc(dn['PnLPct'].mean())}.", "",
          "Reading: Maybank is long the put (the client sold it inside the note), so Maybank is long gamma. "
          "Re-hedging every day buys low and sells high, which earns money when the stock moves a lot, while the put "
          "loses time value (theta) every day. So the result is driven by volatility, not by direction.", ""]

    # ---- 7. margin ----
    fr = F[(F["View"] == "Robust")]
    L += ["## 7. How much margin does Maybank need?", "",
          "Smallest MARGIN_PCT (upfront, % of notional) so that 90% of notes make money, and so that the average makes money "
          "(robustness view; main view in table F).", "",
          "| Tenor | " + " | ".join(f"Strike {k:.0%}: 90% win / avg" for k in C.STRIKES) + " |",
          "|---|" + "---|" * len(C.STRIKES)]
    for X, g in fr.groupby("TenorM"):
        g = g.set_index("StrikePct")
        L.append(f"| {X}m | " + " | ".join(f"{g.loc[k, 'MarginFor90PctWin']:.2f}% / {g.loc[k, 'MarginForAvgProfit']:.2f}%"
                                            if k in g.index else "-" for k in C.STRIKES) + " |")
    L += ["", "Reading: the '90% win' margin is what protects Maybank against bad vol periods; it rises with tenor "
          "because the hedged spread widens. A margin for 'average profit' near 0 means the hedge is fair on average.", ""]

    # ---- 8. limits ----
    L += ["## 8. Limits", "",
          "- Hedging once a day at the close; no intraday moves, no gaps between close and the next trade. "
          f"Big one-day jumps cannot be hedged this way (largest in the data: {big_move:+.1f}% on {big_day:%d/%m/%Y}).",
          "- Vol comes from past prices (historical 25-day vol), not from market option prices (implied vol). "
          "A real desk prices with implied vol and a bid/ask.",
          f"- No trading costs unless COST_BPS is set (now {C.COST_BPS} bps); no stamp duty, no borrow, no bid/ask on shares.",
          f"- Dividend yield {C.DIV_YIELD:.1%}; rate {C.RATE:.3%} flat for the whole period.",
          "- N = Notional / K is kept fractional (the fraction would be paid in cash); hedge is rounded to board lots.",
          "- Windows overlap: neighbouring start dates share most of their life, so the notes are not independent.",
          ("- **PLACEHOLDER DATA: the prices are simulated. None of these numbers describe real INTC.**" if PLACEHOLDER
           else f"- Data: {DATA_SOURCE}." + (" Prices are in USD while the notional is in THB; no FX is modelled." if "USD" in DATA_SOURCE else "")), "",
          "## Files", "",
          "- tables/A_by_tenor_strike.csv: count, win rate, average/worst/best, SD hedged vs no hedge (both views).",
          "- tables/B_windows.csv: one row per window x strike (start, today, S0, S today, vols, P&L, percentile).",
          "- tables/C_daily_start_curve.csv: the daily-start curve.",
          "- tables/D_every_note.csv: one row per note with every piece of the P&L breakdown.",
          "- tables/E_tenor_answer.csv: SD hedged vs unhedged, risk cut, win rate, average per tenor.",
          "- tables/F_margin_needed.csv: margin for 90% win rate and for average profit.",
          *[f"- charts/{p.name}" for p in chart_files]]
    if PLACEHOLDER:
        L += ["", f"> **{WARNING.strip('* ')}**"]
    (C.OUT_DIR / "findings.md").write_text("\n".join(x for x in L if x is not None), encoding="utf-8")


# ------------------------------------------------------------------
# Main
# ------------------------------------------------------------------
if __name__ == "__main__":
    warn()
    px = get_data()
    D = load_notes()
    rob, main = D[D["Kind"] == "Robust"], main_view(D)

    A_main, A_rob = table_a(main), table_a(rob)
    A = pd.concat({"Main": A_main, "Robust": A_rob}, names=["View"]).reset_index()
    B, Cc, E = table_b(D, rob), table_c(D), table_e(rob)
    F = pd.concat([table_f(main, "Main"), table_f(rob, "Robust")], ignore_index=True)
    save_csv(A.round(4), T / "A_by_tenor_strike.csv")
    save_csv(B, T / "B_windows.csv")
    save_csv(Cc, T / "C_daily_start_curve.csv")
    save_csv(E.round(4), T / "E_tenor_answer.csv")
    save_csv(F.round(4), T / "F_margin_needed.csv")
    print("Saved tables A, B, C, E, F in output/tables/ (D comes from backtest.py)")

    # example note for the waterfall and the day-by-day chart
    ex = B[(B["TenorM"] == C.EXAMPLE_WINDOW) & (B["StrikePct"] == C.CHART_STRIKE)]
    ex_row = D[(D["Kind"] == "Window") & (D["TenorM"] == C.EXAMPLE_WINDOW) & (D["StrikePct"] == C.CHART_STRIKE)].iloc[0]
    mk = prepare(px)
    i0 = int(px.index.get_loc(ex_row["Start"]))
    _, daily = run_note(mk, i0, len(px) - 1, C.CHART_STRIKE, detail=True)

    import charts as G
    files = []
    try:
        tenors_shown = [t for t in (2, 3, 6, 12) if t in C.WINDOWS_M] or C.WINDOWS_M[:4]
        files.append(G.chart1_price_pnl(px, rob, C.CHART_STRIKE, tenors_shown))
        files.append(G.chart2_waterfall(ex_row))
        files.append(G.chart3_histogram(rob, C.CHART_STRIKE))
        files.append(G.chart4_vol_gap(rob, C.CHART_STRIKE))
        if len(Cc):
            files.append(G.chart5_daily_curve(Cc, D[D["Kind"] == "Window"]))
        files.append(G.chart6_winrate(A_main, A_rob))
        files.append(G.chart7_tenor(E))
        files.append(G.chart8_one_note(daily, ex_row["K"], f"One note day by day: {C.EXAMPLE_WINDOW}-month window, "
                                       f"strike {C.CHART_STRIKE:.0%}"))
        print(f"Saved {len(files)} charts in output/charts/ ({G.EXT.upper()})")
    except Exception as e:                       # charts must never stop the tables / findings
        print(f"Chart error ({e}); tables and findings are still saved.")

    write_findings(px, D, A_main, A_rob, B, Cc, E, F, ex_row, files)
    print("Saved output/findings.md")

    print("\nTenor answer (strike {:.0%}, robustness view):".format(C.CHART_STRIKE))
    print(E[E["StrikePct"] == C.CHART_STRIKE][["TenorM", "Notes", "IndependentNotesApprox", "SDHedgedPct",
                                                "SDNoHedgePct", "RiskCut", "WinRate", "AvgPnLPct"]].round(3).to_string(index=False))
    warn()
