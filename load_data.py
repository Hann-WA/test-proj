# load_data.py
# Step 1: read the close prices and add the 25-day volatility.
#  - reads .xlsx or .csv
#  - parses dates day-first (02/01/2025 = 2 January 2025)
#  - sorts by date, drops empty rows and duplicate dates
#  - "today" = the last date in the file (never typed by hand)

import numpy as np
import pandas as pd

import config as C

WARNING = "*** PLACEHOLDER DATA: simulated prices, NOT real INTC. Do not use these numbers. ***"


def file_title(path=C.DATA_FILE):
    """The title saved inside the Excel file properties ("" if none or not Excel)."""
    path = str(path)
    if not path.lower().endswith((".xlsx", ".xlsm")):
        return ""
    try:
        from openpyxl import load_workbook
        wb = load_workbook(path, read_only=True)
        title = wb.properties.title or ""
        wb.close()
        return title
    except Exception:
        return ""


def is_placeholder(path=C.DATA_FILE):
    """True if the file was made by make_placeholder_data.py (tag in Excel properties)."""
    return "PLACEHOLDER" in file_title(path).upper()


PLACEHOLDER = is_placeholder()          # checked once, used by every other file
DATA_SOURCE = file_title() or f"{C.DATA_FILE.name} (my own price file)"   # shown in findings and the deck


def warn():
    """Print the placeholder warning (does nothing with the real file)."""
    if PLACEHOLDER:
        print(WARNING)


def save_csv(df, path, index=False):
    """Save a table as CSV. With placeholder data, the first column says so."""
    df = df.copy()
    if PLACEHOLDER:
        df.insert(0, "DATA_WARNING", "PLACEHOLDER DATA")
    df.to_csv(path, index=index, float_format="%.10g")


def load_prices(path=C.DATA_FILE):
    """Read the Excel/CSV file and return a table: Date (index) -> Close."""
    if str(path).lower().endswith(".csv"):
        raw = pd.read_csv(path)
    else:
        raw = pd.read_excel(path, sheet_name=C.SHEET_NAME)

    date_col = C.DATE_COL if C.DATE_COL in raw.columns else raw.columns[0]
    df = pd.DataFrame({"Date": raw[date_col], "Close": raw[C.PRICE_COL]})

    # Real Excel dates arrive as dates already; text dates are read day-first.
    if not pd.api.types.is_datetime64_any_dtype(df["Date"]):
        df["Date"] = pd.to_datetime(df["Date"], dayfirst=True, errors="coerce")
    df["Close"] = pd.to_numeric(df["Close"], errors="coerce")

    df = df.dropna()                                   # empty or broken rows
    df = df[df["Close"] > 0]
    df = df.sort_values("Date").drop_duplicates("Date", keep="last")
    return df.set_index("Date")


def add_vol(df):
    """Add daily log return and the rolling volatility (per year)."""
    df = df.copy()
    df["LogRet"] = np.log(df["Close"] / df["Close"].shift(1))
    daily_sd = df["LogRet"].rolling(C.VOL_WINDOW).std()       # like STDEV.S in Excel
    df["Vol"] = daily_sd * np.sqrt(C.DAYS_YEAR)                # make it per year
    return df


def get_data():
    """Prices + vol, ready for the backtest."""
    return add_vol(load_prices())


if __name__ == "__main__":
    warn()
    px = get_data()
    print(px.head(C.VOL_WINDOW + 3).round(4).to_string())
    print(f"\nRows: {len(px)} | from {px.index[0]:%d/%m/%Y} to {px.index[-1]:%d/%m/%Y}")
    print(f"Today (last close) = {px.index[-1]:%d/%m/%Y}, close {px['Close'].iloc[-1]:.2f}")
    first_vol = px["Vol"].first_valid_index()
    print(f"First day with a {C.VOL_WINDOW}-day vol (first possible trade date): {first_vol:%d/%m/%Y}")
    twelve = px.index[-1] - pd.DateOffset(months=max(C.WINDOWS_M))
    print(f"Longest window starts around {twelve:%d/%m/%Y}: vol warm-up OK = {first_vol <= twelve}")
    assert px.index.is_monotonic_increasing and not px.index.has_duplicates
    print("Check OK: dates sorted, no duplicates, no empty rows.")
    warn()
