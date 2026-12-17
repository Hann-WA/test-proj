# Bull ELN delta-hedge backtest (ECD desk)

**The question.** If Maybank sold a Bull ELN to a client 2, 3, … 12 months ago and delta hedged it every
day with Black-Scholes, do we make money **today**? In other words, is the money enough to (1) pay back
the full notional on the discount bond, (2) cover the put premium given to the client as the discount,
and (3) still keep a profit?

**The product.** Note = discount bond + client SHORT put. If S_T ≥ K, the client gets 100% of the notional
in cash. If S_T < K, the client gets N = Notional / K shares. So **Maybank is LONG the put**, and it hedges
by **buying** −delta × N shares, rounded to board lots.

---

## 1. Folder layout

```
proj-ecd/
├── config.py                 all inputs (the ONLY file you normally edit)
├── make_placeholder_data.py  builds a fake data/INTC.xlsx with the real file's format
├── get_public_intc.py        downloads PUBLIC Intel closes (Yahoo, NASDAQ: INTC, USD) into data/INTC.xlsx
├── load_data.py              reads .xlsx/.csv, dates day-first, 25-day vol, "today" = last date
├── black_scholes.py          put/call price, delta, gamma, theta, vega
├── one_note.py               one note day by day: cash account + exact P&L breakdown
├── backtest.py               all notes (windows, daily starts, robustness) -> table D
├── charts.py                 PNG charts (matplotlib); falls back to svg_charts.py if blocked
├── svg_charts.py             pure-Python SVG charts (no libraries needed)
├── report.py                 tables A–F, charts, findings.md
├── checks.py                 BS check, identities, loader test, GBM sanity test
├── run_all.py                runs checks -> backtest -> report
├── requirements.txt
├── data/INTC.xlsx            price file (placeholder here; the real file on the work laptop)
└── output/
    ├── findings.md           results as sentences, numbers filled in   <- read this first
    ├── tables/               A_by_tenor_strike, B_windows, C_daily_start_curve,
    │                         D_every_note, E_tenor_answer, F_margin_needed (.csv)
    └── charts/               chart1 … chart8 (.png, or .svg on the work laptop)
```

Every `.py` file also runs alone (`python file.py`) and prints a short check.

## 2. Setup

Mac (this laptop):
```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```
Windows work laptop (PowerShell):
```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install numpy pandas scipy openpyxl
```
matplotlib and seaborn are optional. If they are blocked, the charts are saved as SVG automatically. If
scipy is also blocked, `black_scholes.py` uses a pure-Python normal CDF instead.

## 3. Run order

```bash
python make_placeholder_data.py   # ONLY on this laptop (never on the work laptop)
python checks.py                  # 1. all checks must say PASSED
python backtest.py                # 2. all notes -> output/tables/D_every_note.csv
python report.py                  # 3. tables, charts, output/findings.md
# or simply:
python run_all.py                 # = checks + backtest + report
```
On Windows, write `.venv\Scripts\python.exe` instead of `python`. Optional: `python -m pytest checks.py`.

## 4. The config lines you will change

| Line in `config.py` | What it does |
|---|---|
| `STRIKES = [0.95, 0.90, 0.85]` | strikes as % of spot on the trade date (add/remove freely) |
| `WINDOWS_M = [2, 3, …, 12]` | window lengths in months; each window ends today |
| `RATE = 1.673 / 100` | continuous risk-free rate per year |
| `MARGIN_PCT = 0.0` | Maybank's upfront margin, % of notional (0.5 = 0.5%) |
| `VOL_MARKUP = 0.0` | extra vol on the day-0 price. **Negative = Maybank's edge** (Maybank buys the put) |
| `VOL_MODE = "rolling"` | `"rolling"` re-measures vol every day; `"fixed"` keeps the trade-date vol |
| `COST_BPS`, `DIV_YIELD`, `BOARD_LOT`, `ROUND_LOTS` | costs, dividends, lot size, lot rounding on/off |
| `DAILY_STARTS = True` | also run one note per trading day from 12 to 2 months ago |
| `CHART_STRIKE`, `EXAMPLE_WINDOW` | strike and window used in the one-strike charts and the waterfall |
| `CHART_ENGINE = "auto"` | `"svg"` forces the pure-Python charts |
| `DATA_FILE`, `SHEET_NAME`, `DATE_COL`, `PRICE_COL` | where the prices are |

"Today" is never typed in by hand. It is always the last date in the data file.

## 5. Swapping in the real INTC file (work laptop)

**On this Mac (current setup):** `data/INTC.xlsx` holds public Yahoo Finance closes for Intel (NASDAQ: INTC, USD),
made by `python get_public_intc.py`. Its first 23 closes match the work file exactly. Outputs name this source
instead of the placeholder warning. Prices are in USD while the notional is in THB: results in % of notional are
fine, THB amounts assume no FX. There is no "INTC" on SET; Intel trades in Thailand only as DRs (INTEL01/03/19/23/80),
and their history starts in 2026, which is too short for the 12-month window.

**On the work laptop:**

1. Copy the project folder **without** `data/INTC.xlsx` (the `.gitignore` already keeps price files out of git).
2. Put the real file at `data/INTC.xlsx`. It should have one sheet with the columns `Date` (dd/mm/yyyy)
   and `INTC` (close). A different sheet or column name? Change `SHEET_NAME` / `PRICE_COL` in `config.py`.
   A `.csv` file also works: set `DATA_FILE = Path("data/INTC.csv")`.
3. **Do not run `make_placeholder_data.py` on the work laptop.** (It refuses to overwrite a file without
   its placeholder tag, but it is better not to try.)
4. Run `python run_all.py`. The red "PLACEHOLDER DATA" warning must be **gone** from the console,
   findings.md, the CSV tables (first column `DATA_WARNING`) and the charts. If you still see it, the
   fake file is still there.
5. `load_data.py` prints the first possible trade date. It must be before the start of the 12-month window
   (25 returns of vol warm-up). If not, remove the longest windows from `WINDOWS_M`.

## 6. Method in short

* **Day 0:** S0, K = strike% × S0, N = Notional / K, σ0 = 25-day vol (+ VOL_MARKUP), T0 = trading days / 252.
  Bond PV = Notional·e^(−rT0); put0 = BS put; fair price = bond PV − N·put0;
  issue price = fair + MARGIN_PCT% × Notional.
* **Cash account:** Maybank receives the issue price and buys −delta×N shares. Each day the cash grows by
  e^(r/252), the put is re-priced, and the hedge is rebalanced (cost = COST_BPS). At maturity Maybank pays the
  notional and sells the hedge, or delivers N shares (buying/selling the difference at S_T). The P&L is then
  carried to today at r.
* **Breakdown (adds up exactly, checked for every note):**
  * Level 1 (the supervisor's question): `BondLeg + MarginLeg + PremiumGiven + PutPayoff + HedgeTrading + Dividends + Costs = HedgedPnL`.
    BondLeg is always 0, because the bond PV grown at r = notional. So the bond is always covered.
  * Level 2 (why): `PremiumGiven + PutPayoff + HedgeTrading + Dividends = MarkupEdge + Gamma + Theta + VolRemark + LotRounding + Residual`.
    Gamma = ½·N·Γ·(ΔS)² (re-hedge gains); Theta = −½·N·Γ·σ²·S²·dt (time decay net of funding).
* **No-hedge control:** the same note, with Maybank only holding the cash.
* **Views:** Main = windows + daily starts, all maturing today. Robust = every start date whose full life
  fits in the data, for each tenor. Today's window is ranked against that distribution.

## 7. Choices I made (common desk practice) and questions for my supervisor

| # | Choice made | Question for my supervisor |
|---|---|---|
| 1 | N = Notional / K is kept **fractional**; the fraction is treated as paid in cash. | Does the desk deliver floor(N) shares + cash for the fraction, or round N? |
| 2 | **252 trading days** for T, for interest accrual (e^(r/252) per day) and for the bond PV, so the bond leg is exactly 0. The client yield is shown on **ACT/365**. | Should the bond PV / yield use ACT/365 calendar days instead (Thai money-market practice)? |
| 3 | Window start = last trading day **on or before** today − X months. Robustness maturity = first trading day **on or after** start + X months. | Is this the desk's date-roll convention (e.g. Following vs Modified Following)? |
| 4 | VOL_MARKUP is added to the day-0 pricing vol only. Because Maybank **buys** the put, a positive markup hurts Maybank. | Does the desk price the put at bid vol (below mid)? How many vol points? |
| 5 | Vol = sample SD (n−1) of the last 25 daily log returns, including the trade date. The hedge and the daily re-mark use that day's rolling vol. | Should hedging use the pricing vol (fixed), or implied vol from the market? |
| 6 | Hedge trades and valuation at the **daily close**; the day-0 hedge is bought at S0. | Does the desk hedge at the close or intraday (VWAP)? |
| 7 | S_T = K is treated as **cash settlement** (S_T ≥ K → cash). Settlement uses the maturity-day close. | Is the final fixing the close, or an average? |
| 8 | Hedge shares rounded to the **nearest** 100-share board lot. | Round to nearest, or always down? |
| 9 | The `INTC` price column is treated as being in THB (same currency as the notional). | Is the underlying a Thai DR / THB-quoted line? If USD, do we need an FX leg? |
| 10 | Margin = a lower issue price paid upfront, grown at r to today. | Is the margin taken upfront, or as a lower coupon? |
| 11 | Realised vol of a note = SD of the daily log returns over its life (day 1 to maturity). | — |

## 8. Limits

Daily close hedging only. Historical vol, not implied vol. No costs, stamp duty or borrow unless set.
Flat rate. Overlapping windows (neighbouring notes are not independent; long tenors have only 1–3
non-overlapping periods in about 2 years of data). **While `data/INTC.xlsx` is the placeholder, every
number is simulated and has no meaning for real INTC.**

## 9. Slide decks (presentation/)

Two decks, both built from the same numbers (`deck_data.json`), with an editable `.pptx` and a `.pdf` each:

| Deck | Slides | For |
|---|---|---|
| `Bull_ELN_backtest_simple` | 7 | plain words, 3 easy charts |
| `Bull_ELN_backtest_detailed` | 10 | waterfalls, histogram, vol gap, tenor stress test, margin |
| `Bull_ELN_figures` | 4 | only the 4 key figures, all text in Poppins |

Every sentence that depends on the result is worked out from the numbers, so both decks stay true when the data changes.
To rebuild them after `run_all.py` (for example with the real data):

```bash
python presentation/make_deck_data.py          # numbers  -> presentation/deck_data.json
python presentation/deck_charts.py             # simple deck pictures   -> presentation/charts/simple_*.png
python presentation/deck_charts_detailed.py    # detailed deck pictures -> presentation/charts/detail_*.png
node presentation/build_deck.js                # -> Bull_ELN_backtest_simple.pptx   (needs Node + pptxgenjs)
node presentation/build_deck_detailed.js       # -> Bull_ELN_backtest_detailed.pptx
python presentation/figure_charts.py           # figures deck pictures  -> presentation/charts/fig_*.png
node presentation/build_figures_deck.js        # -> Bull_ELN_figures.pptx
```
The figures deck uses the **Poppins** font (free, SIL Open Font License, files in `presentation/fonts/`).
Install those `.ttf` files on any computer that opens the `.pptx`, or PowerPoint will show another font.
Then open each `.pptx` in PowerPoint and choose File > Save As > PDF.
