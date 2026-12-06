import numpy as np
from scipy.stats import multivariate_normal, norm

from phoenix import closed_form as cf
from phoenix.greeks import greeks, shift_corr
from phoenix.market import Market, uniform_corr
from phoenix.pricer import price
from phoenix.product import Phoenix

R, Q, VOL = 0.03, 0.02, 0.25


def zc_minus_pdi(s, vol):
    return 100 * np.exp(-R * 5) - 100 * cf.pdi_european(s, 1.0, 0.6, 5.0, R, Q, vol)


def test_delta_and_vega_match_closed_form():
    p = Phoenix.periodic(5, 4, coupon=0.0, autocall_barrier=np.inf)
    m = Market(vol=[VOL], div=[Q], corr=[[1.0]], rate=R)
    g = greeks(p, m, n_paths=400_000, seed=1)
    h = 0.01
    delta = (zc_minus_pdi(1 + h, VOL) - zc_minus_pdi(1 - h, VOL)) / 2
    vega = (zc_minus_pdi(1, VOL + h) - zc_minus_pdi(1, VOL - h)) / 2
    assert abs(g["delta"][0].value - delta) < 4 * g["delta"][0].se
    assert abs(g["vega"][0].value - vega) < 4 * g["vega"][0].se


def two_asset_digital(rho, vols, b=0.9):
    d2 = [norm.ppf(cf.prob_above(1.0, b, 1.0, R, Q, v)) for v in vols]
    return multivariate_normal(mean=[0, 0], cov=[[1, rho], [rho, 1]]).cdf(d2)


def test_two_asset_worst_of_digital_and_its_correlation_sensitivity():
    vols, rho, c = [0.2, 0.35], 0.5, 0.1
    m = Market(vol=vols, div=[Q, Q], corr=uniform_corr(2, rho), rate=R)
    p = Phoenix(times=np.array([1.0]), coupon=c, coupon_barrier=0.9, protection_barrier=0.0)
    r = price(p, m, n_paths=400_000, seed=2)
    assert abs(r.price - np.exp(-R) * 100 * (1 + c * two_asset_digital(rho, vols))) < 3 * r.se
    g = greeks(p, m, n_paths=400_000, seed=3)
    exact = np.exp(-R) * 100 * c * (two_asset_digital(rho + 0.05, vols) - two_asset_digital(rho - 0.05, vols)) / 10
    assert exact > 0
    assert abs(g["corr"].value - exact) < 4 * g["corr"].se


def test_correlation_shift_keeps_unit_diagonal():
    c = shift_corr(uniform_corr(3, 0.98), 0.05)
    assert np.allclose(np.diag(c), 1.0) and c.max() <= 1.0
