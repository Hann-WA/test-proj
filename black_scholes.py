# black_scholes.py
# Step 2: the Black-Scholes price and delta of the put inside the Bull ELN.
# Works for one number OR a whole column of numbers at once.

import numpy as np
from scipy.stats import norm


def bs_put(S, K, T, r, sigma, q=0.0):
    """European put: returns (price, delta). T is in years."""
    S, T, sigma = np.asarray(S, float), np.asarray(T, float), np.asarray(sigma, float)
    t = np.maximum(T, 1e-12)                    # avoid dividing by 0 on the last day

    d1 = (np.log(S / K) + (r - q + 0.5 * sigma**2) * t) / (sigma * np.sqrt(t))
    d2 = d1 - sigma * np.sqrt(t)

    price = K * np.exp(-r * t) * norm.cdf(-d2) - S * np.exp(-q * t) * norm.cdf(-d1)
    delta = -np.exp(-q * t) * norm.cdf(-d1)

    # On the maturity day the put is just its payoff.
    done = T <= 0
    price = np.where(done, np.maximum(K - S, 0.0), price)
    delta = np.where(done, np.where(S < K, -1.0, 0.0), delta)
    return price, delta


if __name__ == "__main__":
    # Quick check: S=100, K=95, 2 months, r=1.673%, vol=35%
    p, d = bs_put(100, 95, 42 / 252, 0.01673, 0.35)
    print(f"put price = {float(p):.4f}   delta = {float(d):.4f}")
