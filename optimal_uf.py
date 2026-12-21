import numpy as np
import pandas as pd
from scipy.optimize import minimize

# Rule: higher vol -> higher (or equal) coupon. We may only change the UF.
# "Optimal" = change the coupons (and so the UFs) as LITTLE as possible.
# The file compares three ways of doing it:
#   A  leave out the weak stocks (stuck at UF -1), solve again for the rest
#   B  same as C, but no UF above UF_MAX_B (the rule may break)
#   C  no upper limit on UF (the rule always holds)
UF_MIN = -1.0      # supervisor: UF can go down to -1
UF_MAX_B = 5.0     # the cap used in option B

# ---------- Step 1: load the sheet ----------
sheet = pd.read_excel("coupon_ki80.xlsx")   # change to your file name
sheet.columns = sheet.columns.str.strip()

# give every row its own ID (the same ticker can appear twice, e.g. TEAM US)
sheet["Row ID"] = range(1, len(sheet) + 1)

# rows without a numeric coupon (e.g. "Parameter Out of Range") cannot be used
sheet["Coupon (p.a.)"] = pd.to_numeric(sheet["Coupon (p.a.)"], errors="coerce")
skipped = sheet[sheet["Coupon (p.a.)"].isna() | sheet["Vol."].isna()]
sheet = sheet.drop(skipped.index).reset_index(drop=True)
if len(skipped):
    print("Skipped (no coupon or vol):", ", ".join(skipped["BBG Code 1"].astype(str)))

# ---------- Step 2: premium = coupon for the note's life + UF ----------
sheet["Premium"] = sheet["Coupon (p.a.)"] * sheet["Months"] / 12 + sheet["UF"]


# ---------- Steps 3-5: one function that solves the rule ----------
def solve(df):
    # Step 3: line the stocks up from low vol to high vol
    df = df.sort_values("Vol.").reset_index(drop=True)
    old_cpn = df["Coupon (p.a.)"].values
    premium = df["Premium"].values
    k = 12 / df["Months"].values               # 2 for a 6-month note
    n = len(df)

    # Step 4: find new coupons, as close as possible to the old ones
    def distance(c):
        return ((c - old_cpn) ** 2).sum()

    # rule: each coupon >= the coupon of the stock just below it in vol
    rules = [{"type": "ineq", "fun": (lambda c, i=i: c[i + 1] - c[i])} for i in range(n - 1)]

    # limits: coupon >= 0, and UF >= -1  means  coupon <= (premium + 1) x 2
    limits = [(0, (p - UF_MIN) * kk) for p, kk in zip(premium, k)]

    start = np.full(n, min(u for _, u in limits))  # a starting guess that obeys the rules
    res = minimize(distance, start, bounds=limits, constraints=rules, method="SLSQP",
                   options={"maxiter": 1000, "ftol": 1e-12})

    # Step 5: turn coupons back into UFs
    df["New coupon"] = res.x
    df["New UF"] = premium - res.x / k
    return df


# ---------- Option C: no upper limit ----------
C = solve(sheet)

# ---------- Option A: leave out stocks stuck at UF -1, then solve again ----------
left_out = []
A = C.copy()
while True:
    stuck = A[A["New UF"] <= UF_MIN + 1e-6]["Row ID"].tolist()
    if not stuck:
        break
    left_out += stuck
    A = solve(sheet[~sheet["Row ID"].isin(left_out)])

# ---------- Option B: option C, but UF capped at UF_MAX_B ----------
B = C.copy()
B["New UF"] = B["New UF"].clip(upper=UF_MAX_B)
B["New coupon"] = (B["Premium"] - B["New UF"]) * 12 / B["Months"]
# does the rule still hold? (coupon >= every coupon of a lower-vol stock)
B["Rule OK"] = B["New coupon"] >= B["New coupon"].cummax() - 1e-6

# ---------- Step 6: put everything side by side ----------
out = C[["Row ID", "BBG Code 1", "Vol.", "Coupon (p.a.)", "UF", "Premium"]].rename(
    columns={"BBG Code 1": "Stock", "Coupon (p.a.)": "Coupon now", "UF": "UF now"})
out = out.merge(A[["Row ID", "New coupon", "New UF"]].rename(
    columns={"New coupon": "A coupon", "New UF": "A UF"}), on="Row ID", how="left")
out["A status"] = np.where(out["Row ID"].isin(left_out), "left out", "on menu")
out["B coupon"] = B["New coupon"].values
out["B UF"] = B["New UF"].values
out["B rule OK"] = B["Rule OK"].values
out["C coupon"] = C["New coupon"].values
out["C UF"] = C["New UF"].values
out = out.round(2)

print(out.to_string(index=False))
if left_out:
    names = sheet.set_index("Row ID").loc[left_out, "BBG Code 1"].astype(str)
    print("\nOption A leaves out:", ", ".join(names))

with pd.ExcelWriter("optimal_uf.xlsx") as xw:
    out.to_excel(xw, sheet_name="Comparison", index=False)
    A[["BBG Code 1", "New UF"]].round(2).rename(columns={"BBG Code 1": "Stock", "New UF": "UF"}).to_excel(
        xw, sheet_name="A leave out", index=False)
    B[["BBG Code 1", "New UF"]].round(2).rename(columns={"BBG Code 1": "Stock", "New UF": "UF"}).to_excel(
        xw, sheet_name="B max UF", index=False)
    C[["BBG Code 1", "New UF"]].round(2).rename(columns={"BBG Code 1": "Stock", "New UF": "UF"}).to_excel(
        xw, sheet_name="C no limit", index=False)
print("\nSaved optimal_uf.xlsx (sheets: Comparison, A leave out, B max UF, C no limit)")
