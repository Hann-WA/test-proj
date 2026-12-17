# presentation/make_deck_data.py
# Collects the numbers the slide deck needs into ONE file: presentation/deck_data.json
# Run from the project folder AFTER run_all.py:
#   python presentation/make_deck_data.py
# Then build the deck with Node:  node presentation/build_deck.js

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import config as C                                     # noqa: E402
from black_scholes import bs_greeks                    # noqa: E402
from load_data import get_data, PLACEHOLDER, DATA_SOURCE   # noqa: E402
from one_note import prepare, run_note                 # noqa: E402
from checks import gbm_hedge_test                      # noqa: E402

T = ROOT / C.TABLE_DIR
K0 = C.CHART_STRIKE


def read(name):
    df = pd.read_csv(T / name)
    return df.drop(columns=["DATA_WARNING"], errors="ignore")


def r(x, d=4):
    return None if pd.isna(x) else round(float(x), d)


px = get_data()
D = read("D_every_note.csv")
B, Cc, E, F = read("B_windows.csv"), read("C_daily_start_curve.csv"), read("E_tenor_answer.csv"), read("F_margin_needed.csv")
A = read("A_by_tenor_strike.csv")
rob = D[D["Kind"] == "Robust"]
out = {"placeholder": bool(PLACEHOLDER), "source": DATA_SOURCE, "strike": K0, "strikes": C.STRIKES,
       "today": f"{px.index[-1]:%d/%m/%Y}", "first": f"{px.index[0]:%d/%m/%Y}", "nDays": len(px),
       "rate": C.RATE, "notional": C.NOTIONAL, "volWindow": C.VOL_WINDOW, "windows": C.WINDOWS_M}

# ---- example note (waterfalls, day by day) ----
ex = D[(D["Kind"] == "Window") & (D["TenorM"] == C.EXAMPLE_WINDOW) & (D["StrikePct"] == K0)].iloc[0]
out["example"] = {k: (r(ex[k], 6) if isinstance(ex[k], (int, float, np.number)) else str(ex[k]))
                  for k in ex.index if k not in ("Kind",)}
mk = prepare(px)
i0 = int(px.index.get_loc(pd.Timestamp(ex["Start"])))
_, daily = run_note(mk, i0, len(px) - 1, K0, detail=True)
out["daily"] = {"dates": [f"{d:%d %b}" for d in daily.index], "close": daily["Close"].round(2).tolist(),
                "shares": daily["Shares"].round(0).tolist(),
                "hedged": daily["MTM_Hedged"].round(0).tolist(), "nohedge": daily["MTM_NoHedge"].round(0).tolist()}

# ---- biggest one-day moves (simple %): inside the example note, and in the last 12 months ----
mv = 100 * px["Close"].pct_change()
def biggest(a, b):
    m = mv.loc[a:b].iloc[1:]
    day = m.abs().idxmax()
    return {"date": f"{day:%d/%m/%Y}", "pct": r(m[day], 1)}
out["bigExample"] = biggest(pd.Timestamp(ex["Start"]), px.index[-1])
out["bigYear"] = biggest(px.index[-1] - pd.DateOffset(months=12), px.index[-1])

# ---- product pictures: payoff and hedge ratio (strike 90%, 2 months, 35% vol) ----
s = np.round(np.arange(0.60, 1.31, 0.05), 2)
out["payoff"] = {"s": [f"{v:.0%}" for v in s], "client": [round(100 * min(1.0, v / K0), 2) for v in s],
                 "bond": [100.0] * len(s)}
g = bs_greeks(s * 100, K0 * 100, 42 / 252, C.RATE, 0.35)
out["delta"] = {"s": [f"{v:.0%}" for v in s], "hedgePct": [round(float(-d * 100), 1) for d in g["delta"]]}

# ---- main view ----
b = B.sort_values(["TenorM", "StrikePct"])
out["windowsTable"] = [{"m": int(x.TenorM), "k": x.StrikePct, "pnl": r(x.PnLPct, 3), "noh": r(x.NoHedgePct, 3),
                        "volP": r(100 * x.VolPriced, 1), "volR": r(100 * x.VolRealised, 1),
                        "better": r(x.BetterThanPctOfNotes, 0), "indep": int(x.IndependentNotesApprox),
                        "start": x.Start} for x in b.itertuples()]
cur = {}
for k, gk in Cc.groupby("StrikePct"):
    gk = gk.sort_values("Start")
    cur[str(k)] = gk["PnLPct"].round(3).tolist()
    cur["dates"] = [pd.Timestamp(d).strftime("%d %b %y") for d in gk["Start"]]
out["curve"] = cur
out["curveStats"] = [{"k": k, "n": len(gk), "win": r(gk["Win"].mean(), 3), "winNoH": r((gk["UnhedgedPnL"] > 0).mean(), 3),
                      "avg": r(gk["PnLPct"].mean(), 3), "sd": r(gk["PnLPct"].std(), 3), "sdNoH": r(gk["NoHedgePct"].std(), 3)}
                     for k, gk in Cc.groupby("StrikePct")]

# ---- robustness ----
r9 = rob[rob["StrikePct"] == K0].copy()
r9["Gap"] = 100 * (r9["VolRealised"] - r9["VolPriced"])
grp = {"2-3 months": r9[r9["TenorM"] <= 3], "4-7 months": r9[(r9["TenorM"] >= 4) & (r9["TenorM"] <= 7)],
       "8-12 months": r9[r9["TenorM"] >= 8]}
out["scatter"] = {k: {"x": v["Gap"].round(2).tolist()[::3], "y": v["PnLPct"].round(3).tolist()[::3]} for k, v in grp.items()}
up, dn = rob[rob["VolRealised"] > rob["VolPriced"]], rob[rob["VolRealised"] <= rob["VolPriced"]]
out["volGapStats"] = {"corr": r((rob["VolRealised"] - rob["VolPriced"]).corr(rob["PnLPct"]), 2),
                      "upN": len(up), "upWin": r(up["Win"].mean(), 3), "upAvg": r(up["PnLPct"].mean(), 3),
                      "dnN": len(dn), "dnWin": r(dn["Win"].mean(), 3), "dnAvg": r(dn["PnLPct"].mean(), 3)}
lo_b = min(r9["PnLPct"].min(), r9["NoHedgePct"].min()); hi_b = max(r9["PnLPct"].max(), r9["NoHedgePct"].max())
step = 2 if hi_b - lo_b <= 60 else 4                         # bucket width in % of notional
edges = np.arange(np.floor(lo_b / step) * step, np.ceil(hi_b / step) * step + step, step)
h1, _ = np.histogram(r9["PnLPct"], edges)
h2, _ = np.histogram(r9["NoHedgePct"], edges)
out["hist"] = {"bins": [f"{a:+.0f}%" if a else "0%" for a in edges[:-1]], "edges": edges[:-1].tolist(), "step": step,
               "hedged": h1.tolist(), "nohedge": h2.tolist(),
               "n": len(r9), "sdH": r(r9["PnLPct"].std(), 2), "sdN": r(r9["NoHedgePct"].std(), 2)}
e9 = E[E["StrikePct"] == K0].sort_values("TenorM")
out["tenor"] = {c: e9[c].round(4).tolist() for c in ["TenorM", "Notes", "IndependentNotesApprox", "SDHedgedPct",
                                                    "SDNoHedgePct", "RiskCut", "WinRate", "AvgPnLPct",
                                                    "AvgPutPremiumPct", "AvgThetaBillPct", "SDVolGapPts"]}
ar = A[A["View"] == "Robust"]
out["winGrid"] = {"tenors": sorted(ar["TenorM"].unique().tolist()), "strikes": sorted(ar["StrikePct"].unique().tolist(), reverse=True),
                  "win": {f"{int(x.TenorM)}_{x.StrikePct}": r(x.WinRate, 3) for x in ar.itertuples()}}
f9 = F[F["View"] == "Robust"]
out["margin"] = {str(k): {"tenor": gk.sort_values("TenorM")["TenorM"].tolist(),
                          "m90": gk.sort_values("TenorM")["MarginFor90PctWin"].round(2).tolist(),
                          "mavg": gk.sort_values("TenorM")["MarginForAvgProfit"].round(2).tolist()}
                 for k, gk in f9.groupby("StrikePct")}

# ---- model check: GBM with known vol ----
gt = gbm_hedge_test()
out["gbm"] = {"label": gt["Hedge"].tolist(), "avg": gt["AvgPct"].round(3).tolist(), "sd": gt["SDPct"].round(3).tolist(),
              "n": gt["Rebalances"].tolist()}

path = Path(__file__).resolve().parent / "deck_data.json"
path.write_text(json.dumps(out, indent=1, default=str))
print(f"Saved {path} ({path.stat().st_size / 1024:.0f} KB). Placeholder data: {PLACEHOLDER}")
