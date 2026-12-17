# get_public_intc.py
# Downloads PUBLIC daily closes of Intel (NASDAQ: INTC, in USD) from Yahoo Finance
# and saves them as data/INTC.xlsx in the SAME format as the real work file:
#   one sheet "INTC", column "Date" (real Excel dates, dd/mm/yyyy), column "INTC" (close).
# The file is tagged with its source (Excel title), NOT as placeholder.
# Use this on the Mac only. On the work laptop, use your own file instead.
#   python get_public_intc.py

import datetime as dt
import json
import urllib.request

import pandas as pd

import config as C
from make_placeholder_data import save_excel

SOURCE_TAG = "Public Yahoo Finance daily closes - Intel (NASDAQ: INTC), USD"
FIRST_DATE = "2025-01-02"
EXPECTED_FIRST = [20.22, 20.56, 19.87, 20.01, 19.88]      # the real first closes from my work file


def download(first=FIRST_DATE):
    start = int(dt.datetime.fromisoformat(first).replace(tzinfo=dt.UTC).timestamp())
    end = int(dt.datetime.now(dt.UTC).timestamp())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/INTC?period1={start}&period2={end}"
           "&interval=1d&events=div,split")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)["chart"]["result"][0]
    offset = res["meta"].get("gmtoffset", 0)                 # exchange time zone
    dates = [dt.datetime.fromtimestamp(t + offset, dt.UTC).date() for t in res["timestamp"]]
    close = res["indicators"]["quote"][0]["close"]
    df = pd.DataFrame({"Date": pd.to_datetime(dates), "INTC": close}).dropna()
    df["INTC"] = df["INTC"].round(2)
    events = res.get("events", {})
    return df, events


if __name__ == "__main__":
    df, events = download()
    first = df["INTC"].iloc[:len(EXPECTED_FIRST)].tolist()
    print(f"Downloaded {len(df)} trading days, {df['Date'].iloc[0]:%d/%m/%Y} to {df['Date'].iloc[-1]:%d/%m/%Y}")
    print(f"First closes {first} (work file: {EXPECTED_FIRST}) -> match: {first == EXPECTED_FIRST}")
    print(f"Dividends in period: {len(events.get('dividends', {}))}, splits: {len(events.get('splits', {}))}")
    if first != EXPECTED_FIRST:
        raise SystemExit("STOP: the public prices do not match the work file's first closes.")
    save_excel(df, C.DATA_FILE, title=SOURCE_TAG)
    print(f"Saved {C.DATA_FILE} (source: {SOURCE_TAG})")
