import numpy as np
import pandas as pd
from scipy.optimize import minimize

# Rule: higher vol -> higher (or equal) coupon. We may only change the UF.
# "Optimal" = change the coupons (and so the UFs) as LITTLE as possible.
UF_MIN = -1.0        # supervisor: UF can go down to -1. No upper limit.

# ---------- Step 1: load the sheet ----------
sheet = pd.read_excel("coupon_ki80.xlsx")   # change to your file name
sheet.columns = sheet.columns.str.strip()

# ---------- Step 2: premium = coupon for the note's life + UF ----------
sheet["Premium"] = sheet["Coupon (p.a.)"] * sheet["Months"] / 12 + sheet["UF"]

# ---------- Step 3: line the stocks up from low vol to high vol ----------
sheet = sheet.sort_values("Vol.").reset_index(drop=True)
old_cpn = sheet["Coupon (p.a.)"].values
premium = sheet["Premium"].values
k = 12 / sheet["Months"].values               # 2 for a 6-month note
n = len(sheet)

# ---------- Step 4: find new coupons ----------
# goal: stay as close as possible to the old coupons
def distance(c):
    return ((c - old_cpn) ** 2).sum()

# rule: each coupon >= the coupon of the stock just below it in vol
rules = [{"type": "ineq", "fun": (lambda c, i=i: c[i + 1] - c[i])} for i in range(n - 1)]

# limits: coupon >= 0, and UF >= -1  means  coupon <= (premium + 1) x 2
limits = [(0, (p - UF_MIN) * kk) for p, kk in zip(premium, k)]

start = np.full(n, min(u for _, u in limits))  # a starting guess that obeys the rules
res = minimize(distance, start, bounds=limits, constraints=rules, method="SLSQP",
               options={"maxiter": 1000, "ftol": 1e-12})
print("solver:", res.message)

# ---------- Step 5: turn coupons back into UFs ----------
sheet["New coupon"] = res.x
sheet["New UF"] = premium - res.x / k

print(sheet[["BBG Code 1", "Vol.", "Coupon (p.a.)", "UF", "New coupon", "New UF"]].round(2).to_string(index=False))

# ---------- Step 6: output = stock ticker + UF ----------
result = sheet[["BBG Code 1", "New UF"]].rename(columns={"BBG Code 1": "Stock", "New UF": "UF"}).round(2)
result.to_excel("optimal_uf.xlsx", index=False)
print("\nSaved optimal_uf.xlsx")
