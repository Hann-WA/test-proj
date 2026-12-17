# make_placeholder_data.py
# Makes a FAKE price file with the SAME format as the real INTC file,
# so the whole program can be built and tested on this laptop.
#   - Excel file data/INTC.xlsx, one sheet named "INTC"
#   - column "Date": real Excel dates shown as dd/mm/yyyy
#   - column "INTC": close price
# The first 23 closes are the real ones; after that the prices are simulated
# with a geometric Brownian motion (about 45% vol per year, fixed seed).
#
# The file is tagged as placeholder inside its Excel properties (title).
# load_data.py reads that tag and prints "PLACEHOLDER DATA" everywhere.
# When you copy the real file over it, the tag disappears by itself.

import numpy as np
import pandas as pd
from openpyxl import Workbook

import config as C

PLACEHOLDER_TAG = "PLACEHOLDER DATA - simulated prices, not real INTC"

FIRST_DATE = "2025-01-02"
LAST_DATE  = "2026-12-16"
REAL_FIRST_CLOSES = [20.22, 20.56, 19.87, 20.01, 19.88, 19.15, 19.20, 19.20,
                     19.72, 19.67, 21.49, 21.77, 21.86, 21.57, 20.83, 20.29,
                     19.80, 19.75, 20.01, 19.43, 19.38, 19.29, 19.65]
SIM_VOL  = 0.45        # yearly vol of the simulated part
SIM_SEED = 2025        # fixed seed -> same file every time


def make_prices():
    """Return a table Date, INTC with real first closes + simulated GBM."""
    dates = pd.bdate_range(FIRST_DATE, LAST_DATE)          # Monday to Friday
    n_sim = len(dates) - len(REAL_FIRST_CLOSES)

    rng = np.random.default_rng(SIM_SEED)
    dt = 1 / C.DAYS_YEAR
    # GBM with zero drift: log return = -0.5 vol^2 dt + vol sqrt(dt) Z
    log_ret = -0.5 * SIM_VOL**2 * dt + SIM_VOL * np.sqrt(dt) * rng.standard_normal(n_sim)
    sim = REAL_FIRST_CLOSES[-1] * np.exp(np.cumsum(log_ret))

    closes = np.round(np.concatenate([REAL_FIRST_CLOSES, sim]), 2)
    return pd.DataFrame({"Date": dates, "INTC": closes})


def save_excel(df, path, title=PLACEHOLDER_TAG):
    """Write the table with real Excel dates shown as dd/mm/yyyy."""
    wb = Workbook()
    ws = wb.active
    ws.title = "INTC"
    ws.append(["Date", "INTC"])
    for d, p in zip(df["Date"], df["INTC"]):
        ws.append([d.to_pydatetime(), float(p)])
    for cell in ws["A"][1:]:
        cell.number_format = "dd/mm/yyyy"
    ws.column_dimensions["A"].width = 12
    wb.properties.title = title                          # the hidden tag (placeholder or source)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


if __name__ == "__main__":
    out = C.DATA_FILE
    if out.exists():
        from load_data import is_placeholder
        if not is_placeholder(out):
            raise SystemExit(f"STOP: {out} looks like the REAL file. I will not overwrite it.")

    df = make_prices()
    save_excel(df, out)
    print("*** PLACEHOLDER DATA ***  (simulated prices, not real INTC)")
    print(f"Saved {out}: {len(df)} trading days, {df['Date'].iloc[0]:%d/%m/%Y} to {df['Date'].iloc[-1]:%d/%m/%Y}")
    print(f"Price: min {df['INTC'].min():.2f}, max {df['INTC'].max():.2f}, last {df['INTC'].iloc[-1]:.2f}")
    real_vol = np.log(df["INTC"]).diff().iloc[len(REAL_FIRST_CLOSES):].std() * np.sqrt(C.DAYS_YEAR)
    print(f"Check: first 3 closes {df['INTC'].iloc[:3].tolist()} (must be the real 20.22, 20.56, 19.87)")
    print(f"Check: vol of simulated part = {real_vol:.1%} (target {SIM_VOL:.0%})")
