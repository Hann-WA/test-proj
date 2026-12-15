# config.py
# All the numbers you may want to change live here, in ONE place.
# The other files read them with:  import config as C

from pathlib import Path

# ---------- 1. Data ----------
DATA_FILE  = Path("data/INTC.xlsx")   # your Excel file (a .csv also works)
SHEET_NAME = "INTC"                   # sheet name inside the Excel file
PRICE_COL  = "INTC"                   # column that holds the close prices

# ---------- 2. Note terms ----------
NOTIONAL = 1_000_000                  # THB per note
STRIKES  = [0.95, 0.90, 0.85]         # strike as % of the spot on trade date
TENORS_M = [1, 2, 3, 6, 12]           # note life in months (real Bull ELN = 1 or 2)

# ---------- 3. Market inputs ----------
RATE       = 1.673 / 100              # risk-free rate per year (1.673%)
DIV_YIELD  = 0.0                      # dividend yield per year (0 = ignore)
VOL_WINDOW = 25                       # number of daily log returns used for vol
VOL_MODE   = "rolling"                # "rolling" = new vol every day
                                      # "fixed"   = keep the vol of the trade date
DAYS_YEAR  = 252                      # trading days in one year

# ---------- 4. Hedging ----------
BOARD_LOT  = 100                      # hedge in board lots (put 1 for no rounding)
COST_BPS   = 0.0                      # trading cost per trade, in basis points
MARGIN_PCT = 0.0                      # Maybank's upfront margin, % of notional (0.5 = 0.5%)

# ---------- 5. Backtest loop ----------
START_STEP  = 1                       # 1 = a new note every trading day, 5 = every week
LOOKBACKS_M = [2, 3, 6, 12]           # "notes we sold in the last X months"

OUT_DIR = Path("output")              # all results go here
OUT_DIR.mkdir(exist_ok=True)
(OUT_DIR / "tables").mkdir(exist_ok=True)
(OUT_DIR / "charts").mkdir(exist_ok=True)

