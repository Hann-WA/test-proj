# config.py
# All the numbers you may want to change live here, in ONE place.
# The other files read them with:  import config as C
# Run "python config.py" to print the settings.

from pathlib import Path

# ---------- 1. Data ----------
DATA_FILE  = Path("data/INTC.xlsx")   # your Excel file (a .csv also works)
SHEET_NAME = 0                        # 0 = first sheet (or a name, e.g. "INTC")
DATE_COL   = "Date"                   # column with the dates (dd/mm/yyyy)
PRICE_COL  = "INTC"                   # column that holds the close prices
# "Today" is NOT typed here: it is the last date in the data file.

# ---------- 2. Note terms ----------
NOTIONAL = 1_000_000                  # THB per note
STRIKES  = [0.95, 0.90, 0.85]         # strike as % of the spot on trade date

# Window lengths in months. Each window starts X months before "today"
# and ends today, so its tenor = X months.  Real Bull ELN = 1-2 months,
# 3-12 months = stress test asked by my supervisor.
WINDOWS_M  = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
REAL_MAX_M = 2                        # windows up to this length = "real product"

# Also run one note for EVERY trading day from 12 months ago to 2 months ago,
# all maturing today (gives the smooth "P&L today vs sale date" curve).
DAILY_STARTS  = True
DAILY_FROM_M  = 12                    # first start: 12 months before today
DAILY_TO_M    = 2                     # last start:   2 months before today

# ---------- 3. Market inputs ----------
RATE       = 1.673 / 100              # risk-free rate, continuous, per year
DIV_YIELD  = 0.0                      # dividend yield per year (0 = ignore)
VOL_WINDOW = 25                       # number of daily log returns used for vol
VOL_MODE   = "rolling"                # "rolling" = new vol every day
                                      # "fixed"   = keep the vol of the trade date
DAYS_YEAR  = 252                      # trading days in one year; T = days left / 252

# ---------- 4. Pricing and hedging ----------
MARGIN_PCT = 0.0                      # Maybank's upfront margin, % of notional (0.5 = 0.5%)
VOL_MARKUP = 0.0                      # extra vol added when pricing the put on day 0 (0.02 = +2 vol pts).
                                      # Careful with the sign: Maybank BUYS the put from the client,
                                      # so a POSITIVE markup gives the client a bigger discount
                                      # (worse for Maybank). A NEGATIVE markup is Maybank's edge.
COST_BPS   = 0.0                      # trading cost per share trade, in basis points
BOARD_LOT  = 100                      # hedge shares are rounded to lots of this size
ROUND_LOTS = True                     # False = no rounding (fractional shares)

# ---------- 5. Report ----------
CHART_STRIKE   = 0.90                 # strike shown in the one-strike charts
EXAMPLE_WINDOW = 2                    # window (months) used for the waterfall chart
CHART_ENGINE   = "auto"               # "auto" = PNG with matplotlib if it works, else SVG
                                      # "svg"  = always use svg_charts.py (pure Python)

# ---------- 6. Folders ----------
OUT_DIR = Path("output")              # all results go here
TABLE_DIR = OUT_DIR / "tables"
CHART_DIR = OUT_DIR / "charts"
for _d in (OUT_DIR, TABLE_DIR, CHART_DIR):
    _d.mkdir(parents=True, exist_ok=True)


if __name__ == "__main__":
    for name, value in list(globals().items()):
        if name.isupper():
            print(f"{name:>15} = {value}")
