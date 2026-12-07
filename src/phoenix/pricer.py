from dataclasses import dataclass

import numpy as np

from phoenix.market import Market
from phoenix.paths import normals, simulate
from phoenix.product import Phoenix, cashflows


@dataclass(frozen=True)
class Result:
    price: float
    se: float
    legs: dict[str, float]
    samples: np.ndarray
    coupon_value: float

    @property
    def ci95(self) -> tuple[float, float]:
        return self.price - 1.96 * self.se, self.price + 1.96 * self.se


def _pair_average(x: np.ndarray, antithetic: bool) -> np.ndarray:
    # an antithetic pair is one independent sample, not two
    if not antithetic:
        return x
    half = len(x) // 2
    return 0.5 * (x[:half] + x[half:])


def price_paths(product: Phoenix, market: Market, perf: np.ndarray, antithetic: bool) -> Result:
    flows = cashflows(product, perf.min(axis=2))
    df = market.discount(product.times)
    pv = {leg: _pair_average(f @ df, antithetic) for leg, f in flows.items()}
    total = pv["redemption"] + pv["coupons"] + pv["put"]
    return Result(
        price=float(total.mean()),
        se=float(total.std(ddof=1) / np.sqrt(len(total))),
        legs={leg: float(pv[leg].mean()) for leg in ("redemption", "coupons", "put")},
        samples=total,
        coupon_value=float(product.notional * pv["coupon_units"].mean()),
    )


def price(product: Phoenix, market: Market, n_paths: int = 200_000, seed: int = 0,
          antithetic: bool = True) -> Result:
    w = normals(n_paths, len(product.times), market.n_assets, seed, antithetic)
    return price_paths(product, market, simulate(market, product.times, w), antithetic)


def solve_coupon(product: Phoenix, market: Market, target: float, **mc) -> float:
    r = price(product, market, **mc)
    no_coupon = r.price - r.legs["coupons"]
    return (target - no_coupon) / r.coupon_value
