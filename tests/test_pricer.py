import numpy as np
import pytest

from phoenix import closed_form as cf
from phoenix.market import Market, uniform_corr
from phoenix.paths import factor, normals
from phoenix.pricer import price, solve_coupon
from phoenix.product import Phoenix, cashflows

R, Q, VOL = 0.03, 0.02, 0.25
ONE = Market(vol=[VOL], div=[Q], corr=[[1.0]], rate=R)
NO_CALL = np.inf


def within(result, expected, k=3.0):
    return abs(result.price - expected) < k * result.se


def test_zero_coupon_minus_pdi_matches_black_scholes():
    p = Phoenix.periodic(5, 4, coupon=0.0, autocall_barrier=NO_CALL, protection_barrier=0.6)
    r = price(p, ONE, n_paths=400_000, seed=1)
    t = p.times[-1]
    expected = 100 * np.exp(-R * t) - 100 * cf.pdi_european(1.0, 1.0, 0.6, t, R, Q, VOL)
    assert within(r, expected)


def test_coupons_without_memory_are_digitals():
    c = 0.02
    p = Phoenix.periodic(5, 4, coupon=c, autocall_barrier=NO_CALL, protection_barrier=0.0, memory=False)
    r = price(p, ONE, n_paths=400_000, seed=2)
    digitals = sum(cf.digital_call(1.0, 0.7, t, R, Q, VOL) for t in p.times)
    assert within(r, 100 * np.exp(-R * p.times[-1]) + 100 * c * digitals)


def test_independent_assets_worst_of_digital_is_product_of_probabilities():
    vols, divs, c = np.array([0.2, 0.3, 0.4]), np.array([0.01, 0.02, 0.03]), 0.05
    m = Market(vol=vols, div=divs, corr=np.eye(3), rate=R)
    p = Phoenix(times=np.array([1.0]), coupon=c, coupon_barrier=0.8, protection_barrier=0.0)
    r = price(p, m, n_paths=400_000, seed=3)
    prob = np.prod([cf.prob_above(1.0, 0.8, 1.0, R, q, v) for v, q in zip(vols, divs)])
    assert within(r, np.exp(-R) * 100 * (1 + c * prob))


def test_perfectly_correlated_identical_assets_equal_one_asset():
    p = Phoenix.periodic(5, 4, coupon=0.02)
    three = Market(vol=[VOL] * 3, div=[Q] * 3, corr=np.ones((3, 3)), rate=R)
    a, b = price(p, three, seed=4), price(p, ONE, seed=5)
    assert abs(a.price - b.price) < 4 * np.hypot(a.se, b.se)


def test_barriers_at_zero_call_on_first_date():
    c = 0.02
    p = Phoenix.periodic(5, 4, coupon=c, autocall_barrier=0.0, coupon_barrier=0.0)
    r = price(p, ONE, n_paths=10_000, seed=6)
    assert r.price == pytest.approx(100 * (1 + c) * np.exp(-R * 0.25), rel=1e-12)


def test_legs_sum_to_price():
    m = Market(vol=[0.2, 0.3, 0.25], div=[0.02] * 3, corr=uniform_corr(3, 0.5), rate=R, spread=0.01)
    r = price(Phoenix.periodic(5, 4, coupon=0.02), m, seed=7)
    assert sum(r.legs.values()) == pytest.approx(r.price, rel=1e-12)


def test_standard_error_halves_with_four_times_the_paths():
    p = Phoenix.periodic(5, 4, coupon=0.02)
    small, large = price(p, ONE, n_paths=50_000, seed=8), price(p, ONE, n_paths=200_000, seed=9)
    assert small.se / large.se == pytest.approx(2.0, rel=0.1)


def test_cholesky_reproduces_target_correlation():
    c = np.array([[1.0, 0.6, 0.3], [0.6, 1.0, 0.5], [0.3, 0.5, 1.0]])
    z = normals(400_000, 1, 3, seed=10, antithetic=False)[:, 0, :] @ factor(c).T
    assert np.allclose(np.corrcoef(z.T), c, atol=0.01)


def test_singular_correlation_uses_eigen_factor():
    a = factor(np.ones((3, 3)))
    assert np.allclose(a @ a.T, np.ones((3, 3)))


def test_antithetic_lowers_standard_error():
    p = Phoenix.periodic(5, 4, coupon=0.02)
    plain = price(p, ONE, n_paths=200_000, seed=11, antithetic=False)
    anti = price(p, ONE, n_paths=200_000, seed=11, antithetic=True)
    assert anti.se < plain.se


def test_solved_coupon_hits_target_price():
    m = Market(vol=[0.2, 0.3, 0.25], div=[0.02] * 3, corr=uniform_corr(3, 0.5), rate=R)
    p = Phoenix.periodic(5, 4, coupon=0.0)
    c = solve_coupon(p, m, target=98.0, seed=12)
    assert price(p.with_(coupon=c), m, seed=12).price == pytest.approx(98.0, abs=1e-9)


def flows_of(product, worst):
    f = cashflows(product, np.array([worst], dtype=float))
    return (f["redemption"] + f["coupons"] + f["put"])[0]


def test_course_phoenix_scenarios():
    course = Phoenix(times=np.arange(1.0, 6.0), coupon=0.05, autocall_barrier=1.2,
                     coupon_barrier=0.8, protection_barrier=0.7, put_strike=0.8, memory=False)
    assert flows_of(course, [0.90, 0.75, 0.65, 0.95, 0.95]) == pytest.approx([5, 0, 0, 5, 105])
    assert flows_of(course, [0.65] * 5) == pytest.approx([0, 0, 0, 0, 85])


def test_memory_coupon_and_autocall():
    p = Phoenix(times=np.arange(1, 9) / 4, coupon=0.02)
    assert flows_of(p, [0.85, 0.65, 0.75, 1.02, 0.5, 0.5, 0.5, 0.5]) == pytest.approx([2, 0, 4, 102, 0, 0, 0, 0])


def test_loss_is_from_initial_level_not_from_barrier():
    p = Phoenix(times=np.arange(1, 5) / 4, coupon=0.02)
    assert flows_of(p, [0.5, 0.5, 0.5, 0.45]) == pytest.approx([0, 0, 0, 45])
