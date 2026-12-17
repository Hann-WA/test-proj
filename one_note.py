# one_note.py
# Step 3: follow ONE Bull ELN from trade date to maturity, day by day.
#
# The product:  note = discount bond + client SHORT put.
#   Client pays a DISCOUNTED price today.
#   At maturity: S_T >= K -> client gets 100% notional in cash
#                S_T <  K -> client gets N shares, N = Notional / K
# So Maybank is LONG the put. Put delta is between 0 and -1, so Maybank
# hedges by BUYING shares:  hedge shares = -delta x N  (board lots of 100).
#
# Maybank's cash account:
#   day 0: receives the issue price, buys the first hedge shares
#   every day: cash grows at exp(r x dt), re-price with Black-Scholes, rebalance
#   maturity: pay notional in cash (and sell the hedge) OR deliver N shares
#   final P&L = cash left (no shares, no debt left)
#
# The P&L is split into pieces that add up EXACTLY (checked with assert).

import numpy as np
import pandas as pd

import config as C
from black_scholes import bs_greeks


# ------------------------------------------------------------------
# 1. The engine: works on plain arrays (real data OR simulated paths)
# ------------------------------------------------------------------
def hedge_note(S, tau, sigma_hedge, sigma_price, K, notional=C.NOTIONAL, r=C.RATE,
               q=C.DIV_YIELD, margin_pct=C.MARGIN_PCT, cost_bps=C.COST_BPS,
               lot=C.BOARD_LOT, round_lots=C.ROUND_LOTS, detail=False):
    """One note, from day 0 to maturity.
    S           : prices on each hedge date, S[0] = trade date, S[-1] = maturity
    tau         : time left in years on each date (tau[-1] must be 0)
    sigma_hedge : vol used to re-price and hedge on each date
    sigma_price : vol used to price the put on day 0 (market vol + markup)
    Returns a dict of results (all THB, valued at maturity)."""
    S, tau = np.asarray(S, float), np.asarray(tau, float)
    sig = np.broadcast_to(np.asarray(sigma_hedge, float), S.shape)
    n = len(S) - 1                                  # number of steps
    assert abs(tau[-1]) < 1e-12, "the last date must be the maturity (time left = 0)"
    N = notional / K                                # shares the client may get
    c = cost_bps / 1e4

    # --- growth of 1 THB of cash from day 0 to each day ---
    G = np.exp(r * (tau[0] - tau))                  # G[0] = 1
    dt = np.diff(tau) * -1                          # year fraction of each step
    g = np.exp(r * dt)                              # one-step growth
    carry = G[-1] / G                               # carry a THB from day i to maturity

    # --- day 0 pricing ---
    bond_pv = notional * np.exp(-r * tau[0])
    put_priced = float(bs_greeks(S[0], K, tau[0], r, sigma_price, q)["put"])
    fair_price = bond_pv - N * put_priced
    margin = margin_pct / 100 * notional
    issue = fair_price + margin

    # --- Black-Scholes every day with the hedge vol ---
    gk = bs_greeks(S, K, tau, r, sig, q)
    P, delta, gamma = gk["put"], gk["delta"], gk["gamma"]

    # --- hedge shares held AFTER rebalancing on days 0..n-1 ---
    h_exact = -delta[:-1] * N
    h = np.round(h_exact / lot) * lot if round_lots else h_exact.copy()
    trade = np.diff(np.concatenate([[0.0], h]))     # shares bought (+) / sold (-) each day

    # --- maturity settlement ---
    S_T = S[-1]
    gets_shares = S_T < K
    payout = N * S_T if gets_shares else notional   # value given to the client
    settle_qty = abs(N - h[-1]) if gets_shares else abs(h[-1])

    # --- the cash account, day by day (vectorised) ---
    div = np.zeros(n + 1)
    div[1:] = h * S[:-1] * q * dt                   # dividends on shares held
    cost = np.zeros(n + 1)
    cost[:-1] = c * np.abs(trade) * S[:-1]
    cost[-1] = c * settle_qty * S_T
    flow = np.zeros(n + 1)
    flow[0] = issue
    flow[:-1] += -trade * S[:-1]
    flow += div - cost
    if gets_shares:
        flow[-1] += -(N - h[-1]) * S_T              # buy the missing shares, deliver N
    else:
        flow[-1] += h[-1] * S_T - notional          # sell the hedge, pay notional
    cash = G * np.cumsum(flow / G)                  # cash after each day's trades
    final_cash = cash[-1]

    # --- LEVEL 1 breakdown: "did Maybank cover the bond and the premium?" ---
    dS_fund = S[1:] - S[:-1] * g                    # share gain after paying interest
    pieces = {
        "BondLeg":      bond_pv * G[-1] - notional,               # bond part grown at r vs notional repaid
        "MarginLeg":    margin * G[-1],                            # Maybank's margin, grown at r
        "PremiumGiven": -N * put_priced * G[-1],                   # discount given to client, grown at r
        "PutPayoff":    N * max(K - S_T, 0.0),                     # what the put pays Maybank
        "HedgeTrading": float(np.sum(h * dS_fund * carry[1:])),   # result of the hedge shares
        "Dividends":    float(np.sum(div * carry)),
        "Costs":        -float(np.sum(cost * carry)),
    }
    total = sum(pieces.values())

    # --- LEVEL 2 breakdown: put + hedge = gamma - theta + other ---
    P_old_vol = bs_greeks(S[1:], K, tau[1:], r, sig[:-1], q)["put"]  # today's S, yesterday's vol
    book = N * (P[1:] - P[:-1] * g) + h * (dS_fund + S[:-1] * q * dt)
    gam = 0.5 * N * gamma[:-1] * (S[1:] - S[:-1]) ** 2              # re-hedge gains (long gamma)
    the = -0.5 * N * gamma[:-1] * sig[:-1] ** 2 * S[:-1] ** 2 * dt   # time decay, net of funding
    veg = N * (P[1:] - P_old_vol)                                   # put re-marked with new vol
    lots = (h - h_exact) * (dS_fund + S[:-1] * q * dt)              # error from board-lot rounding
    res = book - gam - the - veg - lots                             # discrete-time / higher order
    pieces2 = {
        "MarkupEdge": -N * (put_priced - P[0]) * G[-1],             # from VOL_MARKUP (0 if markup = 0)
        "Gamma":      float(np.sum(gam * carry[1:])),
        "Theta":      float(np.sum(the * carry[1:])),
        "VolRemark":  float(np.sum(veg * carry[1:])),
        "LotRounding": float(np.sum(lots * carry[1:])),
        "Residual":   float(np.sum(res * carry[1:])),
    }

    # --- the same note with NO hedge (control) ---
    no_hedge = issue * G[-1] - payout - (c * N * S_T if gets_shares else 0.0)

    out = {
        "S0": S[0], "K": K, "N": N, "S_T": S_T, "Steps": n,
        "BondPV": bond_pv, "PutPrice0": put_priced, "PutPremium": N * put_priced,
        "FairPrice": fair_price, "IssuePrice": issue, "Payout": payout,
        "ClientGetsShares": bool(gets_shares),
        **pieces, "HedgedPnL": total, **pieces2,
        "UnhedgedPnL": no_hedge, "FinalCash": final_cash,
    }

    if detail:
        liab = notional * np.exp(-r * tau) - N * P          # value of what Maybank owes the client
        shares = np.concatenate([h, [0.0]])                 # all shares gone after settlement
        mtm = cash + shares * S - np.where(np.arange(n + 1) < n, liab, 0.0)
        out["daily"] = pd.DataFrame({
            "Close": S, "T": tau, "SigmaHedge": sig, "Put": P, "Delta": delta, "Gamma": gamma,
            "Shares": shares, "Cash": cash, "NoteLiability": np.where(np.arange(n + 1) < n, liab, 0.0),
            "MTM_Hedged": mtm, "MTM_NoHedge": issue * G - np.where(np.arange(n + 1) < n, liab, payout),
            "GammaPnL": np.concatenate([[0.0], gam]), "ThetaPnL": np.concatenate([[0.0], the]),
        })
    return out


# ------------------------------------------------------------------
# 2. Real data: prepare arrays once, then run notes by date position
# ------------------------------------------------------------------
def prepare(px):
    """Turn the price table into plain arrays (fast)."""
    return {"dates": px.index, "close": px["Close"].to_numpy(float),
            "vol": px["Vol"].to_numpy(float), "logret": px["LogRet"].to_numpy(float)}


def maturity_index(mk, i0, tenor_m):
    """Trade date + tenor months, moved to the next trading day. None if after today."""
    target = mk["dates"][i0] + pd.DateOffset(months=tenor_m)
    j = mk["dates"].searchsorted(target)            # first date >= target
    return int(j) if j < len(mk["dates"]) else None


def run_note(mk, i0, i1, strike_pct, detail=False, **extra):
    """Note sold on date position i0, maturing on position i1. Returns a one-row dict."""
    today = len(mk["close"]) - 1
    S = mk["close"][i0:i1 + 1]
    n = i1 - i0
    tau = np.arange(n, -1, -1) / C.DAYS_YEAR        # trading days left / 252
    vol0 = mk["vol"][i0]
    if np.isnan(vol0):
        raise ValueError(f"No {C.VOL_WINDOW}-day vol yet on {mk['dates'][i0]:%d/%m/%Y}")
    sig = np.full(n + 1, vol0) if C.VOL_MODE == "fixed" else mk["vol"][i0:i1 + 1]
    K = strike_pct * S[0]

    res = hedge_note(S, tau, sig, vol0 + C.VOL_MARKUP, K, detail=detail)

    # carry the P&L from maturity to today at the rate, so all notes compare "today"
    carry_days = today - i1
    f = np.exp(C.RATE * carry_days / C.DAYS_YEAR)
    money = ["BondLeg", "MarginLeg", "PremiumGiven", "PutPayoff", "HedgeTrading", "Dividends",
             "Costs", "HedgedPnL", "MarkupEdge", "Gamma", "Theta", "VolRemark", "LotRounding",
             "Residual", "UnhedgedPnL"]
    row = {k: (v * f if k in money else v) for k, v in res.items() if k != "daily"}

    start, mat = mk["dates"][i0], mk["dates"][i1]
    cal_days = (mat - start).days
    row.update(extra)
    row.update({
        "Start": start, "Maturity": mat, "TenorDays": n, "CalDays": cal_days,
        "StrikePct": strike_pct, "CarryDaysToToday": carry_days,
        "VolPriced": vol0 + C.VOL_MARKUP, "VolMarket0": vol0,
        "VolRealised": float(np.std(mk["logret"][i0 + 1:i1 + 1], ddof=1) * np.sqrt(C.DAYS_YEAR)) if n > 1 else np.nan,
        "IssuePct": 100 * res["IssuePrice"] / C.NOTIONAL,
        "PutPremiumPct": 100 * res["PutPremium"] / C.NOTIONAL,
        # client's yield if paid in full, simple per year on ACT/365
        "ClientYieldPA": 100 * (C.NOTIONAL / res["IssuePrice"] - 1) * 365 / cal_days,
        "PnLPct": 100 * row["HedgedPnL"] / C.NOTIONAL,
        "NoHedgePct": 100 * row["UnhedgedPnL"] / C.NOTIONAL,
        "PnLAtMaturity": res["HedgedPnL"],
    })
    if detail:
        d = res["daily"]
        d.index = mk["dates"][i0:i1 + 1]
        d.index.name = "Date"
        return row, d
    return row


# The pieces that must add up, used by checks and the report
LEVEL1 = ["BondLeg", "MarginLeg", "PremiumGiven", "PutPayoff", "HedgeTrading", "Dividends", "Costs"]
LEVEL2 = ["MarkupEdge", "Gamma", "Theta", "VolRemark", "LotRounding", "Residual"]


def check_row(r, tol=1e-6):
    """Assert: level-1 pieces = total; level-2 pieces = put + hedge part; cash = total."""
    tot = sum(r[k] for k in LEVEL1)
    assert abs(tot - r["HedgedPnL"]) < tol, "level 1 does not add up"
    book = r["PremiumGiven"] + r["PutPayoff"] + r["HedgeTrading"] + r["Dividends"]
    assert abs(sum(r[k] for k in LEVEL2) - book) < tol, "level 2 does not add up"
    f = np.exp(C.RATE * r["CarryDaysToToday"] / C.DAYS_YEAR)
    assert abs(r["FinalCash"] * f - r["HedgedPnL"]) < tol, "cash account does not match"
    assert abs(r["FairPrice"] + r["PutPremium"] - r["BondPV"]) < tol, "fair + put != bond PV"


if __name__ == "__main__":
    from load_data import get_data, warn
    warn()
    mk = prepare(get_data())
    today = len(mk["close"]) - 1
    start = mk["dates"].searchsorted(mk["dates"][-1] - pd.DateOffset(months=2), side="right") - 1
    row, daily = run_note(mk, start, today, 0.90, detail=True, Kind="Window", TenorM=2)

    cols = ["Close", "SigmaHedge", "Put", "Delta", "Shares", "Cash", "MTM_Hedged", "MTM_NoHedge"]
    print(daily[cols].iloc[[0, 1, 2, -3, -2, -1]].round(4).to_string())
    print(f"\n2-month window, strike 90%: {row['Start']:%d/%m/%Y} -> {row['Maturity']:%d/%m/%Y}, "
          f"{row['TenorDays']} trading days")
    print(f"S0 {row['S0']:.2f}, K {row['K']:.3f}, N {row['N']:,.1f} shares, S_T {row['S_T']:.2f}, "
          f"client gets shares: {row['ClientGetsShares']}")
    print(f"Issue price {row['IssuePrice']:,.0f} THB = {row['IssuePct']:.3f}% "
          f"(bond PV {row['BondPV']:,.0f} - put {row['PutPremium']:,.0f}); "
          f"client yield if paid in full {row['ClientYieldPA']:.2f}% p.a.")
    print("\nLevel 1 (THB):  " + "  ".join(f"{k} {row[k]:+,.0f}" for k in LEVEL1))
    print("Level 2 (THB):  " + "  ".join(f"{k} {row[k]:+,.0f}" for k in LEVEL2))
    print(f"Hedged P&L {row['HedgedPnL']:+,.0f} THB ({row['PnLPct']:+.3f}%)   "
          f"No hedge {row['UnhedgedPnL']:+,.0f} THB ({row['NoHedgePct']:+.3f}%)")
    check_row(row)
    print("Check OK: fair price + put = bond PV; pieces add up; cash account = total.")
    daily.to_csv(C.OUT_DIR / "one_note_daily.csv")
    print("Saved output/one_note_daily.csv")
    warn()
