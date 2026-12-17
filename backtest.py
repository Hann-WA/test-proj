# backtest.py
# Step 4: run ALL the notes and save one row per note (table D).
#
# Three groups of notes ("Kind"):
#   Window : the sliding windows. One note per window length X (2m, 3m, ... 12m),
#            sold X months before today and maturing TODAY. Main answer.
#   Daily  : one note for EVERY trading day from 12 months ago to 2 months ago,
#            all maturing today (smooth curve "P&L today vs sale date").
#   Robust : for each X, a note of tenor X for EVERY older start date whose full
#            life fits inside the data (maturity = start + X months, next trading
#            day). Shows if today's answer is luck.
# Every note is valued "today" (P&L at maturity carried to today at the rate).

import time
import pandas as pd

import config as C
from load_data import get_data, warn, save_csv
from one_note import prepare, run_note, maturity_index, check_row, LEVEL1, LEVEL2

D_FILE = C.TABLE_DIR / "D_every_note.csv"


def start_index(mk, months):
    """Position of the last trading day on or before (today - months)."""
    target = mk["dates"][-1] - pd.DateOffset(months=months)
    return int(mk["dates"].searchsorted(target, side="right")) - 1


def window_notes(mk, first_ok):
    rows, today = [], len(mk["close"]) - 1
    for X in C.WINDOWS_M:
        i0 = start_index(mk, X)
        if i0 < first_ok:
            print(f"  skip {X}m window: starts before the {C.VOL_WINDOW}-day vol warm-up")
            continue
        for k in C.STRIKES:
            rows.append(run_note(mk, i0, today, k, Kind="Window", TenorM=X))
    return rows


def daily_notes(mk, first_ok):
    rows, today = [], len(mk["close"]) - 1
    lo = max(start_index(mk, C.DAILY_FROM_M), first_ok)
    hi = start_index(mk, C.DAILY_TO_M)
    for i0 in range(lo, hi + 1):
        months = round((mk["dates"][-1] - mk["dates"][i0]).days / 30.4375)   # tenor bucket
        for k in C.STRIKES:
            rows.append(run_note(mk, i0, today, k, Kind="Daily", TenorM=months))
    return rows


def robust_notes(mk, first_ok):
    rows = []
    for X in C.WINDOWS_M:
        i0 = first_ok
        while True:
            i1 = maturity_index(mk, i0, X)
            if i1 is None:                     # life does not fit inside the data
                break
            for k in C.STRIKES:
                rows.append(run_note(mk, i0, i1, k, Kind="Robust", TenorM=X))
            i0 += 1
    return rows


ORDER = ["Kind", "TenorM", "StrikePct", "Start", "Maturity", "TenorDays", "CalDays",
         "S0", "K", "N", "S_T", "VolMarket0", "VolPriced", "VolRealised",
         "BondPV", "PutPrice0", "PutPremium", "PutPremiumPct", "FairPrice", "IssuePrice",
         "IssuePct", "ClientYieldPA", "ClientGetsShares", "Payout",
         *LEVEL1, "HedgedPnL", "PnLPct", *LEVEL2, "UnhedgedPnL", "NoHedgePct",
         "PnLAtMaturity", "CarryDaysToToday", "FinalCash", "Steps"]


def run_all(px):
    mk = prepare(px)
    first_ok = int(px["Vol"].notna().to_numpy().argmax())       # first day with a vol
    rows = window_notes(mk, first_ok)
    print(f"  Window notes: {len(rows)}")
    if C.DAILY_STARTS:
        d = daily_notes(mk, first_ok); rows += d
        print(f"  Daily-start notes: {len(d)}")
    r = robust_notes(mk, first_ok); rows += r
    print(f"  Robustness notes: {len(r)}")
    for row in rows:
        check_row(row)                       # every note: pieces add up exactly
    res = pd.DataFrame(rows)[ORDER]
    res["Win"] = res["HedgedPnL"] > 0
    res["WinNoHedge"] = res["UnhedgedPnL"] > 0
    return res


if __name__ == "__main__":
    warn()
    t0 = time.time()
    px = get_data()
    print(f"Today (last close) = {px.index[-1]:%d/%m/%Y}")
    res = run_all(px)
    save_csv(res, D_FILE)
    print(f"\n{len(res):,} notes in {time.time() - t0:.1f} s. Saved {D_FILE}")
    print("Check OK: for every note the pieces add up to the total and match the cash account.")

    w = res[res["Kind"] == "Window"]
    print("\nMain view (sold X months ago, matures today), hedged P&L in % of notional:")
    print(w.pivot(index="TenorM", columns="StrikePct", values="PnLPct").round(3).to_string())
    warn()
