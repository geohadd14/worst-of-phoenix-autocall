import numpy as np
from scipy.stats import norm


def _d1_d2(s: float, k: float, t: float, r: float, q: float, vol: float) -> tuple[float, float]:
    d1 = (np.log(s / k) + (r - q + 0.5 * vol**2) * t) / (vol * np.sqrt(t))
    return d1, d1 - vol * np.sqrt(t)


def put(s: float, k: float, t: float, r: float, q: float, vol: float) -> float:
    d1, d2 = _d1_d2(s, k, t, r, q, vol)
    return k * np.exp(-r * t) * norm.cdf(-d2) - s * np.exp(-q * t) * norm.cdf(-d1)


def prob_above(s: float, k: float, t: float, r: float, q: float, vol: float) -> float:
    return norm.cdf(_d1_d2(s, k, t, r, q, vol)[1])


def digital_call(s: float, k: float, t: float, r: float, q: float, vol: float) -> float:
    return np.exp(-r * t) * prob_above(s, k, t, r, q, vol)


def digital_put(s: float, k: float, t: float, r: float, q: float, vol: float) -> float:
    return np.exp(-r * t) * (1 - prob_above(s, k, t, r, q, vol))


def pdi_european(s: float, k: float, b: float, t: float, r: float, q: float, vol: float) -> float:
    # (K - S)1{S<B} = (B - S)+ + (K - B)1{S<B}
    return put(s, b, t, r, q, vol) + (k - b) * digital_put(s, b, t, r, q, vol)
