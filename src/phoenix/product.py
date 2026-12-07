from dataclasses import dataclass, replace

import numpy as np


@dataclass(frozen=True)
class Phoenix:
    times: np.ndarray
    coupon: float
    autocall_barrier: float = 1.0
    coupon_barrier: float = 0.7
    protection_barrier: float = 0.6
    put_strike: float = 1.0
    memory: bool = True
    notional: float = 100.0

    @classmethod
    def periodic(cls, years: float, per_year: int, coupon: float, **terms) -> "Phoenix":
        times = np.arange(1, int(round(years * per_year)) + 1) / per_year
        return cls(times=times, coupon=coupon, **terms)

    def with_(self, **changes) -> "Phoenix":
        return replace(self, **changes)


def cashflows(product: Phoenix, worst: np.ndarray) -> dict[str, np.ndarray]:
    n, m = worst.shape
    redemption = np.zeros((n, m))
    coupon_units = np.zeros((n, m))
    put = np.zeros((n, m))
    alive = np.ones(n, dtype=bool)
    unpaid = np.zeros(n)
    for k in range(m):
        w = worst[:, k]
        unpaid += alive
        paid = alive & (w >= product.coupon_barrier)
        coupon_units[:, k] = np.where(paid, unpaid if product.memory else 1.0, 0.0)
        unpaid = np.where(paid | (not product.memory), 0.0, unpaid)
        if k < m - 1:
            called = alive & (w >= product.autocall_barrier)
            redemption[called, k] = product.notional
            alive &= ~called
    w = worst[:, -1]
    redemption[alive, -1] = product.notional
    loss = alive & (w < product.protection_barrier)
    put[loss, -1] = -product.notional * (product.put_strike - w[loss])
    return {
        "redemption": redemption,
        "coupons": product.notional * product.coupon * coupon_units,
        "put": put,
        "coupon_units": coupon_units,
    }
