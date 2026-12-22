import numpy as np
import pandas as pd

# Supervisor's approach: the benchmark gives a coupon ladder by vol.
# 1. find the vol bracket (e.g. 70 <= vol < 80  ->  coupon 44.4 to 50.4)
# 2. split the bracket by EQUAL DIVISION (steps of 1.0 coupon point) -> target coupon
# 3. new UF = premium - target coupon x 6/12, and never below -2
UF_MIN = -2.0     # min UF allowed
STEP = 1.0        # equal division: coupon steps inside a bracket (49.4, 48.4, 47.4 ...)

# ---------- Step 1: load the two sheets ----------
bench = pd.read_excel("benchmark.xlsx")     # change to your file name
sheet = pd.read_excel("coupon_ki80.xlsx")   # change to your file name
bench.columns = bench.columns.str.strip()
sheet.columns = sheet.columns.str.strip()

# ---------- Step 2: the benchmark ladder (vol level -> coupon) ----------
# when two stocks share a vol (DELTA 26.2 / TOP 24.1) the lower coupon is the floor
ladder = bench.groupby("Vol.")["Coupon (p.a.)"].min().sort_index()
vols = ladder.index.values        # 20, 30, 40, 60, 70, 80
cpns = ladder.values              # 6.8, 16.1, 24.1, 38.2, 44.4, 50.4
print("Benchmark ladder:")
print(ladder.to_string(), "\n")


# ---------- Step 3: target coupon for one vol ----------
def target_coupon(vol):
    if vol >= vols[-1]:                       # vol >= 80 -> top of the ladder
        return cpns[-1]
    if vol < vols[0]:                         # vol < 20 -> between 0 and 6.8
        lo_v, hi_v, lo_c, hi_c = 0.0, vols[0], 0.0, cpns[0]
    else:                                     # find the bracket lo_v <= vol < hi_v
        i = np.searchsorted(vols, vol, side="right") - 1
        lo_v, hi_v, lo_c, hi_c = vols[i], vols[i + 1], cpns[i], cpns[i + 1]
    # straight line inside the bracket ...
    exact = lo_c + (vol - lo_v) / (hi_v - lo_v) * (hi_c - lo_c)
    # ... then step down to the nearest division line (44.4, 45.4, 46.4 ...)
    steps = np.floor((exact - lo_c) / STEP + 1e-9)
    return lo_c + steps * STEP


# ---------- Step 4: premium, target coupon, new UF ----------
sheet["Coupon (p.a.)"] = pd.to_numeric(sheet["Coupon (p.a.)"], errors="coerce")
sheet = sheet.dropna(subset=["Coupon (p.a.)", "Vol."])
sheet["Premium"] = sheet["Coupon (p.a.)"] * sheet["Months"] / 12 + sheet["UF"]
sheet["Target coupon"] = sheet["Vol."].apply(target_coupon)
sheet["New UF raw"] = sheet["Premium"] - sheet["Target coupon"] * sheet["Months"] / 12
sheet["New UF"] = sheet["New UF raw"].clip(lower=UF_MIN)

print(sheet[["BBG Code 1", "Vol.", "Coupon (p.a.)", "UF", "Premium",
             "Target coupon", "New UF raw", "New UF"]].round(2).to_string(index=False))

# ---------- Step 5: output = ticker + new UF ----------
out = sheet[["BBG Code 1", "New UF"]].rename(columns={"BBG Code 1": "Stock", "New UF": "UF"}).round(2)
out.to_excel("new_uf.xlsx", index=False)
print("\nSaved new_uf.xlsx")
