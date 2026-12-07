import numpy as np

from common import MARGIN, MC, market, pct, save, template
from phoenix.market import uniform_corr
from phoenix.pricer import solve_coupon


def coupon_pa(product, mkt) -> float:
    return 4 * solve_coupon(product, mkt, 100.0 - MARGIN, **MC)


def main() -> None:
    base, mkt = template(), market()
    typical_mkt = mkt.with_(corr=uniform_corr(mkt.n_assets, 0.5), vol=mkt.vol - 0.03,
                            div=np.full(mkt.n_assets, 0.03))
    data = {
        "base": coupon_pa(base, mkt),
        "typical": coupon_pa(base.with_(protection_barrier=0.5), typical_mkt),
        "div_minus_1pt": coupon_pa(base, mkt.with_(div=mkt.div - 0.01)),
        "div_plus_1pt": coupon_pa(base, mkt.with_(div=mkt.div + 0.01)),
        "vol_minus_2pt": coupon_pa(base, mkt.with_(vol=mkt.vol - 0.02)),
        "vol_plus_2pt": coupon_pa(base, mkt.with_(vol=mkt.vol + 0.02)),
    }
    table = (
        "| Case | Coupon a year (2% margin) |\n|---|---|\n"
        f"| My inputs, before rounding the coupon down | {pct(data['base'], 1)} |\n"
        f"| Typical terms: correlation 0.5, vols 3 points lower, 3% dividends, 50% barrier | {pct(data['typical'], 1)} |\n"
        f"| Dividends 1 point lower / higher | {pct(data['div_minus_1pt'], 1)} / {pct(data['div_plus_1pt'], 1)} |\n"
        f"| Vols 2 points lower / higher | {pct(data['vol_minus_2pt'], 1)} / {pct(data['vol_plus_2pt'], 1)} |\n"
    )
    save("sensitivity", data, table)
    print(table)


if __name__ == "__main__":
    main()
