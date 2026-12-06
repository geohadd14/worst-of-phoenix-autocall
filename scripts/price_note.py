import math

import numpy as np

from common import COUPON_TICK, MARGIN, MC, market, pct, save, template
from phoenix.paths import normals, simulate
from phoenix.pricer import price, solve_coupon
from phoenix.product import cashflows


def life_stats(product, mkt) -> dict:
    w = normals(MC["n_paths"], len(product.times), mkt.n_assets, MC["seed"])
    worst = simulate(mkt, product.times, w).min(axis=2)
    f = cashflows(product, worst)
    end = np.argmax(f["redemption"] > 0, axis=1)
    t_end = product.times[end]
    return {
        "p_called_early": float(np.mean(end < len(product.times) - 1)),
        "expected_life_years": float(t_end.mean()),
        "p_capital_loss": float(np.mean(f["put"][:, -1] < 0)),
        "mean_loss_given_loss": float(-f["put"][:, -1][f["put"][:, -1] < 0].mean()),
    }


def main() -> None:
    risk_free, issuer = market(spread=0.0), market()
    base = template()
    fair_rf = solve_coupon(base, risk_free, 100.0, **MC)
    fair_issuer = solve_coupon(base, issuer, 100.0, **MC)
    offered = math.floor(solve_coupon(base, issuer, 100.0 - MARGIN, **MC) / COUPON_TICK) * COUPON_TICK
    product = base.with_(coupon=offered)

    rf = price(product, risk_free, **MC)
    iss = price(product, issuer, **MC)
    plain = price(product, issuer, n_paths=MC["n_paths"], seed=MC["seed"], antithetic=False)
    life = life_stats(product, issuer)

    data = {
        "fair_coupon_risk_free": fair_rf, "fair_coupon_issuer": fair_issuer, "offered_coupon": offered,
        "price_risk_free": rf.price, "se_risk_free": rf.se,
        "price_issuer": iss.price, "se_issuer": iss.se, "ci95_issuer": list(iss.ci95),
        "se_plain": plain.se, "variance_ratio_antithetic": (plain.se / iss.se) ** 2,
        "margin_total": 100 - iss.price, "funding_part": rf.price - iss.price,
        "spread": issuer.spread, "n_paths": MC["n_paths"], **life,
    }
    table = f"""| Quantity | Value |
|---|---|
| Fair coupon, risk-free discounting (price = 100) | {pct(fair_rf)} per quarter ({pct(4 * fair_rf)} p.a.) |
| Fair coupon, issuer discounting at r + {pct(issuer.spread)} | {pct(fair_issuer)} per quarter ({pct(4 * fair_issuer)} p.a.) |
| Offered coupon ({MARGIN:.0f}% margin, rounded down to {pct(COUPON_TICK)}) | {pct(offered)} per quarter ({pct(4 * offered)} p.a.) |
| Price at issuer discounting, 95% CI | {iss.price:.2f} [{iss.ci95[0]:.2f}, {iss.ci95[1]:.2f}] |
| Price at risk-free discounting | {rf.price:.2f} |
| Issuer margin (100 - price) | {100 - iss.price:.2f} |
| Value of the issuer's funding (risk-free minus issuer price) | {rf.price - iss.price:.2f} |
| Standard error, plain / antithetic ({MC['n_paths']:,} paths) | {plain.se:.4f} / {iss.se:.4f} |
| Variance reduction from antithetic variates | x{(plain.se / iss.se) ** 2:.2f} |
| Probability of early redemption (dates 1 to 19) | {pct(life['p_called_early'], 1)} |
| Expected life | {life['expected_life_years']:.2f} years |
| Probability of a capital loss at maturity | {pct(life['p_capital_loss'], 1)} |
| Average loss when there is one | {life['mean_loss_given_loss']:.1f} per 100 |
"""
    save("price", data, table)
    print(table)


if __name__ == "__main__":
    main()
