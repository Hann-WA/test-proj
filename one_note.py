# one_note.py
# Step 3: follow ONE Bull ELN from trade date to maturity, day by day.
# Maybank is LONG the put (the client sold it to us inside the note),
# so Maybank BUYS shares to hedge it:  hedge shares = -delta x N.

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")                     # save charts to files, no pop-up window
import matplotlib.pyplot as plt

import config as C
from black_scholes import bs_put


def maturity_date(px, start, tenor_m):
    """Trade date + N months, moved to the next trading day in the data.
    If that day is after our last price, the note is still LIVE today."""
    target = start + pd.DateOffset(months=tenor_m)
    later = px.index[px.index >= target]
    if len(later) > 0:
        return later[0], False
    return target, True


def run_one_note(px, start, tenor_m, strike_pct):
    """Return (daily table, one-line summary) for one note."""
    maturity, live = maturity_date(px, start, tenor_m)
    life = px.loc[start:maturity].copy()          # the days the note is alive
    n = len(life)

    # --- time left, in trading days and in years ---
    extra = np.busday_count(px.index[-1].date(), maturity.date()) if live else 0
    life["DaysLeft"] = np.arange(n - 1, -1, -1) + extra
    life["T"] = life["DaysLeft"] / C.DAYS_YEAR

    # --- note terms fixed on trade date ---
    S0 = life["Close"].iloc[0]
    K = strike_pct * S0                            # strike price
    N = C.NOTIONAL / K                             # shares the client may get

    # --- volatility used by Black-Scholes ---
    if C.VOL_MODE == "fixed":
        life["Sigma"] = life["Vol"].iloc[0]
    else:
        life["Sigma"] = life["Vol"]

    # --- Black-Scholes every day ---
    put, delta = bs_put(life["Close"], K, life["T"], C.RATE, life["Sigma"], C.DIV_YIELD)
    life["Put"] = put
    life["Delta"] = delta
    life["Shares"] = np.round(-delta * N / C.BOARD_LOT) * C.BOARD_LOT

    # --- daily P&L of Maybank (THB) ---
    S, P, H = life["Close"], life["Put"], life["Shares"]
    grow = np.exp(C.RATE / C.DAYS_YEAR) - 1        # one day of interest
    life["PutPnL"]   = N * P.diff()                               # value change of our put
    life["HedgePnL"] = H.shift() * S.diff()                       # gain on shares we held
    life["Dividend"] = H.shift() * S.shift() * C.DIV_YIELD / C.DAYS_YEAR
    life["Funding"]  = -(N * P.shift() + H.shift() * S.shift()) * grow   # interest we pay
    life["Cost"]     = -H.diff().fillna(H).abs() * S * C.COST_BPS / 1e4
    parts = ["PutPnL", "HedgePnL", "Dividend", "Funding", "Cost"]
    life["DailyPnL"] = life[parts].sum(axis=1)
    life.loc[life.index[0], "DailyPnL"] += C.MARGIN_PCT / 100 * C.NOTIONAL
    life["CumPnL"] = life["DailyPnL"].cumsum()

    # --- the same note with NO hedge, for comparison ---
    no_hedge = N * P.diff() - N * P.shift() * grow
    life["CumNoHedge"] = no_hedge.fillna(0).cumsum() + C.MARGIN_PCT / 100 * C.NOTIONAL

    summary = {
        "Start": start, "Maturity": maturity, "Status": "live" if live else "matured",
        "TenorM": tenor_m, "StrikePct": strike_pct, "Days": n - 1,
        "S0": S0, "K": K, "N": N, "S_end": S.iloc[-1],
        "PutCostPct": 100 * N * P.iloc[0] / C.NOTIONAL,          # discount given to client
        "VolPriced": life["Sigma"].iloc[0],
        "VolRealised": life["LogRet"].iloc[1:].std() * np.sqrt(C.DAYS_YEAR),
        "ClientGetsShares": bool(S.iloc[-1] < K),
        "HedgedPnL": life["CumPnL"].iloc[-1],
        "UnhedgedPnL": life["CumNoHedge"].iloc[-1],
    }
    return life, summary


if __name__ == "__main__":
    from load_data import load_prices, add_vol
    px = add_vol(load_prices())

    first_ok = px["Vol"].first_valid_index()
    start = px.loc[first_ok:].index[0]            # try another date, e.g. pd.Timestamp("2025-06-02")
    life, s = run_one_note(px, start, tenor_m=2, strike_pct=0.90)

    cols = ["Close", "DaysLeft", "Sigma", "Put", "Delta", "Shares", "DailyPnL", "CumPnL", "CumNoHedge"]
    print(life[cols].round(4).to_string())
    print()
    for k, v in s.items():
        print(f"{k:>16}: {v}")
    life.to_csv(C.OUT_DIR / "one_note.csv")

    # small picture: price vs strike, hedge shares, cumulative P&L
    fig, ax = plt.subplots(3, 1, figsize=(9, 8), sharex=True)
    ax[0].plot(life.index, life["Close"], label="Close")
    ax[0].axhline(s["K"], color="red", ls="--", label="Strike")
    ax[0].legend(); ax[0].set_title("One Bull ELN: price, hedge, P&L")
    ax[1].step(life.index, life["Shares"], where="post", color="green")
    ax[1].set_ylabel("Hedge shares")
    ax[2].plot(life.index, life["CumPnL"], label="Hedged")
    ax[2].plot(life.index, life["CumNoHedge"], label="No hedge", ls="--")
    ax[2].axhline(0, color="grey", lw=0.8); ax[2].legend(); ax[2].set_ylabel("THB")
    fig.tight_layout(); fig.savefig(C.OUT_DIR / "one_note.png", dpi=120)
    print("\nSaved output/one_note.csv and output/one_note.png")
