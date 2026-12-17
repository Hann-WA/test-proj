# black_scholes.py
# Step 2: Black-Scholes price and greeks of the put inside the Bull ELN.
# Works for one number OR a whole column of numbers at once.
# T is in years (= trading days left / 252), r and q are continuous per year.

import math
import numpy as np

try:                                    # scipy is the normal way ...
    from scipy.special import ndtr as norm_cdf
except ImportError:                     # ... pure-Python backup if scipy is blocked
    _erf = np.frompyfunc(math.erf, 1, 1)
    def norm_cdf(x):
        return 0.5 * (1.0 + _erf(np.asarray(x, float) / math.sqrt(2.0)).astype(float))


def norm_pdf(x):
    return np.exp(-0.5 * np.asarray(x) ** 2) / math.sqrt(2 * math.pi)


def _d1_d2(S, K, T, r, sigma, q):
    t = np.maximum(T, 1e-12)                       # avoid dividing by 0 on the last day
    vs = np.maximum(sigma, 1e-12) * np.sqrt(t)
    d1 = (np.log(S / K) + (r - q + 0.5 * sigma**2) * t) / vs
    return d1, d1 - vs, t, vs


def bs_greeks(S, K, T, r, sigma, q=0.0):
    """European put AND call. Returns a dict with:
    put, call, delta (put), gamma, theta (put, per YEAR), vega (per 1.00 of vol)."""
    S, T, sigma = np.asarray(S, float), np.asarray(T, float), np.asarray(sigma, float)
    d1, d2, t, vs = _d1_d2(S, K, T, r, sigma, q)
    dfr, dfq = np.exp(-r * t), np.exp(-q * t)

    put = K * dfr * norm_cdf(-d2) - S * dfq * norm_cdf(-d1)
    call = S * dfq * norm_cdf(d1) - K * dfr * norm_cdf(d2)
    delta = -dfq * norm_cdf(-d1)
    gamma = dfq * norm_pdf(d1) / (S * vs)
    theta = (-S * dfq * norm_pdf(d1) * sigma / (2 * np.sqrt(t))
             + r * K * dfr * norm_cdf(-d2) - q * S * dfq * norm_cdf(-d1))
    vega = S * dfq * norm_pdf(d1) * np.sqrt(t)

    # On the maturity day the option is just its payoff.
    done = T <= 0
    if np.any(done):
        put = np.where(done, np.maximum(K - S, 0.0), put)
        call = np.where(done, np.maximum(S - K, 0.0), call)
        delta = np.where(done, np.where(S < K, -1.0, 0.0), delta)
        gamma = np.where(done, 0.0, gamma)
        theta = np.where(done, 0.0, theta)
        vega = np.where(done, 0.0, vega)
    return {"put": put, "call": call, "delta": delta, "gamma": gamma, "theta": theta, "vega": vega}


def bs_put(S, K, T, r, sigma, q=0.0):
    """European put: returns (price, delta). Kept for the old code."""
    g = bs_greeks(S, K, T, r, sigma, q)
    return g["put"], g["delta"]


if __name__ == "__main__":
    # Check numbers from the brief: S=100, K=95, T=42/252, r=1.673%, vol=35%
    S, K, T, r, v = 100.0, 95.0, 42 / 252, 0.01673, 0.35
    g = bs_greeks(S, K, T, r, v)
    put, delta = float(g["put"]), float(g["delta"])
    print(f"put price = {put:.4f}   (target 3.3051)")
    print(f"put delta = {delta:.4f}  (target -0.3264)")
    print(f"gamma = {float(g['gamma']):.5f}, theta/day = {float(g['theta']) / 252:.5f}, vega/1% = {float(g['vega']) / 100:.4f}")
    assert abs(put - 3.3051) < 5e-4 and abs(delta + 0.3264) < 5e-4

    # Put-call parity: call - put = S e^(-qT) - K e^(-rT)
    lhs = float(g["call"] - g["put"])
    rhs = S - K * math.exp(-r * T)
    print(f"put-call parity: call - put = {lhs:.6f}, S - K e^(-rT) = {rhs:.6f}")
    assert abs(lhs - rhs) < 1e-9

    # Delta check with a tiny bump of S (finite difference)
    h = 1e-4
    fd = (float(bs_greeks(S + h, K, T, r, v)["put"]) - float(bs_greeks(S - h, K, T, r, v)["put"])) / (2 * h)
    print(f"delta by bump = {fd:.6f}")
    assert abs(fd - delta) < 1e-6
    print("Check OK: price, delta, parity.")
