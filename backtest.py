# backtest.py
# Step 4: the SLIDING backtest.
# Pretend Maybank sold a new note on every trading day,
# for every tenor and every strike, and record the result of each one.

import pandas as pd
import config as C
from load_data import load_prices, add_vol
from one_note import run_one_note


def run_all(px):
    first_ok = px["Vol"].first_valid_index()            # need 25 returns before day 1
    starts = px.loc[first_ok:].index[:-1][::C.START_STEP]

    rows = []
    for tenor in C.TENORS_M:
        for strike in C.STRIKES:
            for start in starts:
                _, summary = run_one_note(px, start, tenor, strike)
                rows.append(summary)
            print(f"done: tenor {tenor}m, strike {strike:.0%}")
    return pd.DataFrame(rows)


if __name__ == "__main__":
    px = add_vol(load_prices())
    res = run_all(px)
    res["Win"] = res["HedgedPnL"] > 0
    res.to_csv(C.OUT_DIR / "all_notes.csv", index=False)
    print(f"\n{len(res)} notes saved to output/all_notes.csv")
    print(res.head().to_string(float_format="%.2f"))
