# checks.py
# All the checks my supervisor asked for, in one place.
#   python checks.py            -> runs every check and prints the numbers
#   python -m pytest checks.py  -> same checks as unit tests
#
# 1. Black-Scholes: S 100, K 95, T 42/252, r 1.673%, vol 35% -> put 3.3051, delta -0.3264; parity
# 2. Identity: fair price + put = bond PV; P&L pieces add up for every note (also with costs,
#    margin, markup, dividends and fixed vol switched on)
# 3. Loader: a messy CSV (text dates dd/mm/yyyy, unsorted, empty rows) is read correctly
# 4. Sanity test: GBM with a KNOWN vol, priced and hedged with that same vol ->
#    average hedged P&L close to 0, and its spread shrinks when hedging is more frequent

import math
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

import config as C
from black_scholes import bs_greeks
from one_note import hedge_note, prepare, run_note, check_row, LEVEL1, LEVEL2


# ---------- 1. Black-Scholes ----------
def test_bs_check():
    g = bs_greeks(100.0, 95.0, 42 / 252, 0.01673, 0.35)
    put, delta = float(g["put"]), float(g["delta"])
    parity = float(g["call"] - g["put"]) - (100 - 95 * math.exp(-0.01673 * 42 / 252))
    print(f"[1] BS put {put:.4f} (target 3.3051), delta {delta:.4f} (target -0.3264), parity error {parity:.1e}")
    assert abs(put - 3.3051) < 5e-4
    assert abs(delta + 0.3264) < 5e-4
    assert abs(parity) < 1e-10


# ---------- 2. Identities ----------
def _check_engine(res, tol=1e-6):
    assert abs(res["FairPrice"] + res["PutPremium"] - res["BondPV"]) < tol
    assert abs(sum(res[k] for k in LEVEL1) - res["HedgedPnL"]) < tol
    book = res["PremiumGiven"] + res["PutPayoff"] + res["HedgeTrading"] + res["Dividends"]
    assert abs(sum(res[k] for k in LEVEL2) - book) < tol
    assert abs(res["FinalCash"] - res["HedgedPnL"]) < tol


def test_identity():
    from load_data import get_data
    px = get_data()
    mk = prepare(px)
    first = int(px["Vol"].notna().to_numpy().argmax())
    today = len(px) - 1

    # (a) with the settings in config.py: all window notes + every 7th start date, 3-month
    n = 0
    for i0 in range(first, today - 63, 7):
        for k in C.STRIKES:
            check_row(run_note(mk, i0, i0 + 63, k)); n += 1
    print(f"[2a] fair price + put = bond PV and all pieces add up for {n} notes (config settings)")

    # (b) everything switched on: costs, margin, negative markup, dividends, fixed vol, no rounding
    S = mk["close"][first:first + 64]
    tau = np.arange(63, -1, -1) / C.DAYS_YEAR
    worst = 0.0
    for k in (0.85, 0.95, 1.10):                    # 1.10 = deep in the money: client gets shares
        res = hedge_note(S, tau, mk["vol"][first], mk["vol"][first] - 0.02, k * S[0],
                         q=0.03, margin_pct=0.5, cost_bps=10, round_lots=False)
        _check_engine(res)
        res2 = hedge_note(S, tau, mk["vol"][first:first + 64], mk["vol"][first], k * S[0], cost_bps=10)
        _check_engine(res2)
        worst = max(worst, abs(sum(res[x] for x in LEVEL1) - res["HedgedPnL"]))
    print(f"[2b] pieces still add up with costs 10 bps, margin 0.5%, markup -2 vol, div 3%, both vol modes "
          f"(largest gap {worst:.1e} THB)")


# ---------- 3. Loader ----------
def test_loader_csv():
    from load_data import load_prices
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "messy.csv"
        f.write_text("Date,INTC\n03/01/2025,20.56\n02/01/2025,20.22\n,\n06/01/2025,19.87\n13/01/2025,\n")
        px = load_prices(f)
    print(f"[3] messy CSV read as: {[f'{d:%d %b %Y}' for d in px.index]} -> {px['Close'].tolist()}")
    assert list(px.index.day) == [2, 3, 6] and list(px.index.month) == [1, 1, 1]
    assert px["Close"].tolist() == [20.22, 20.56, 19.87]


# ---------- 4. Sanity test on simulated GBM ----------
def gbm_hedge_test(vol=0.30, days=63, paths=2000, fine=4, seed=7):
    """Simulate GBM with a KNOWN vol on a fine grid (4 steps per day), then hedge
    every 5 days, every day, and 4 times a day, always with the true vol."""
    rng = np.random.default_rng(seed)
    n = days * fine
    dt = 1 / (C.DAYS_YEAR * fine)
    z = rng.standard_normal((paths, n))
    logS = np.cumsum((C.RATE - 0.5 * vol**2) * dt + vol * np.sqrt(dt) * z, axis=1)
    S = 100 * np.exp(np.hstack([np.zeros((paths, 1)), logS]))
    tau = np.arange(n, -1, -1) * dt
    out = []
    for label, every in (("every 5 days", 5 * fine), ("every day", fine), ("4 times a day", 1)):
        idx = np.unique(np.append(np.arange(0, n + 1, every), n))   # always end ON maturity
        pnl = np.array([hedge_note(S[p, idx], tau[idx], vol, vol, 95.0, margin_pct=0, cost_bps=0,
                                   round_lots=False)["HedgedPnL"] for p in range(paths)])
        pct = 100 * pnl / C.NOTIONAL
        out.append({"Hedge": label, "Rebalances": len(idx) - 1, "AvgPct": pct.mean(),
                    "StdErr": pct.std(ddof=1) / np.sqrt(paths), "SDPct": pct.std(ddof=1)})
    return pd.DataFrame(out)


def test_sanity_gbm():
    t = gbm_hedge_test()
    print("[4] GBM, true vol 30%, 3-month note, strike 95%, priced and hedged with 30% (2,000 paths):")
    print(t.round(4).to_string(index=False))
    assert (t["AvgPct"].abs() < 4 * t["StdErr"] + 0.02).all(), "average hedged P&L is not close to 0"
    assert t["SDPct"].is_monotonic_decreasing, "spread does not shrink with more frequent hedging"
    print("    Why: if the stock really moves with the vol we priced, the gamma gains from re-hedging pay")
    print("    exactly for the theta we lose, so on average Maybank ends at 0 (before margin). The spread left")
    print("    comes from hedging only at discrete times; more often = smaller gaps, SD falls about 1/sqrt(freq).")


if __name__ == "__main__":
    from load_data import warn
    warn()
    test_bs_check()
    test_identity()
    test_loader_csv()
    test_sanity_gbm()
    print("\nALL CHECKS PASSED")
    warn()
