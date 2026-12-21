import numpy as np
import pandas as pd

# ---------- Step 1: load the two sheets ----------
bench = pd.read_excel("benchmark.xlsx")    # change to your file name
sheet = pd.read_excel("coupon_ki80.xlsx")  # change to your file name

# remove extra spaces in column names, e.g. "Vol. " -> "Vol."
bench.columns = bench.columns.str.strip()
sheet.columns = sheet.columns.str.strip()

# ---------- Step 2: build the benchmark ruler (vol -> UF) ----------
# stocks with the same vol (e.g. DELTA and TOP at 40) become one point
ruler = bench.groupby("Vol.")["UF"].mean().sort_index()

# ---------- Step 3: read the UF for each stock from the ruler ----------
# straight line between benchmark points, flat (end value) outside them
uf = np.interp(sheet["Vol."], ruler.index, ruler.values)

# round down to steps of 0.1 (0.46 -> 0.4)
uf = np.floor(uf * 10 + 1e-9) / 10

# ---------- Step 4: output = stock ticker + UF ----------
result = pd.DataFrame({"Stock": sheet["BBG Code 1"], "UF": uf})

print(result.to_string(index=False))
result.to_excel("optimal_uf.xlsx", index=False)
print("\nSaved optimal_uf.xlsx")
