from dataclasses import dataclass

import numpy as np

from phoenix.market import Market
from phoenix.paths import normals, simulate
from phoenix.pricer import price_paths
from phoenix.product import Phoenix


@dataclass(frozen=True)
class Greek:
    value: float
    se: float


def _estimate(samples: np.ndarray) -> Greek:
    return Greek(float(samples.mean()), float(samples.std(ddof=1) / np.sqrt(len(samples))))


def shift_corr(corr: np.ndarray, shift: float) -> np.ndarray:
    off = ~np.eye(len(corr), dtype=bool)
    out = corr.copy()
    out[off] = np.clip(corr[off] + shift, -1.0, 1.0)
    return out


class Bumper:
    # every bumped price reuses the same normals (common random numbers),
    # so the difference of two prices is not drowned in Monte Carlo noise
    def __init__(self, product: Phoenix, market: Market, n_paths: int, seed: int):
        self.product, self.market = product, market
        self.w = normals(n_paths, len(product.times), market.n_assets, seed)

    def samples(self, market: Market) -> np.ndarray:
        perf = simulate(market, self.product.times, self.w)
        return price_paths(self.product, market, perf, antithetic=True).samples

    def spot(self, i: int, rel: float) -> np.ndarray:
        s = self.market.spot.copy()
        s[i] *= 1 + rel
        return self.samples(self.market.with_(spot=s))

    def vol(self, i: int, shift: float) -> np.ndarray:
        v = self.market.vol.copy()
        v[i] += shift
        return self.samples(self.market.with_(vol=v))

    def corr(self, shift: float) -> np.ndarray:
        return self.samples(self.market.with_(corr=shift_corr(self.market.corr, shift)))


def greeks(product: Phoenix, market: Market, n_paths: int = 400_000, seed: int = 0,
           spot_bump: float = 0.01, vol_bump: float = 0.01, corr_bump: float = 0.05) -> dict:
    b = Bumper(product, market, n_paths, seed)
    base = b.samples(market)
    out = {"price": _estimate(base), "delta": [], "gamma": [], "vega": []}
    for i in range(market.n_assets):
        up, dn = b.spot(i, spot_bump), b.spot(i, -spot_bump)
        # quoted per 1% spot move and per 1 vol point
        out["delta"].append(_estimate((up - dn) / (2 * spot_bump) * 0.01))
        out["gamma"].append(_estimate((up - 2 * base + dn) / spot_bump**2 * 0.01**2))
        out["vega"].append(_estimate((b.vol(i, vol_bump) - b.vol(i, -vol_bump)) / (2 * vol_bump) * 0.01))
    out["corr"] = _estimate((b.corr(corr_bump) - b.corr(-corr_bump)) / (2 * 100 * corr_bump))
    return out
