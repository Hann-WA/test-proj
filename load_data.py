# load_data.py
# Step 1: read the close prices and add the 25-day volatility.

import numpy as np
import pandas as pd
import config as C


def load_prices():
    """Read the Excel/CSV file and return a table: Date (index) -> Close."""
    if str(C.DATA_FILE).lower().endswith(".csv"):
        df = pd.read_csv(C.DATA_FILE)
    else:
        df = pd.read_excel(C.DATA_FILE, sheet_name=C.SHEET_NAME)

    df = df[["Date", C.PRICE_COL]].rename(columns={C.PRICE_COL: "Close"})
    df["Date"] = pd.to_datetime(df["Date"], dayfirst=True)   # 02/01/2025 = 2 Jan
    df = df.dropna().sort_values("Date").set_index("Date")
    return df


def add_vol(df):
    """Add daily log return and the rolling volatility (per year)."""
    df = df.copy()
    df["LogRet"] = np.log(df["Close"] / df["Close"].shift(1))
    daily_sd = df["LogRet"].rolling(C.VOL_WINDOW).std()       # like STDEV.S
    df["Vol"] = daily_sd * np.sqrt(C.DAYS_YEAR)                # make it per year
    return df


if __name__ == "__main__":
    px = add_vol(load_prices())
    print(px.head(C.VOL_WINDOW + 3).round(4))
    print("\nRows:", len(px), "| from", px.index[0].date(), "to", px.index[-1].date())
    print("First day with a vol:", px["Vol"].first_valid_index().date())
