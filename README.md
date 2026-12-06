# Worst-of Phoenix autocall: pricer, decomposition and risk

Monte Carlo pricer for a 5-year Phoenix autocallable note on the worst of TotalEnergies,
BNP Paribas and Airbus. It prices the note, sets the coupon a bank could offer, splits
the price into the pieces a structurer quotes (zero-coupon, digital coupons, short
down-and-in put), shows where the issuer's margin comes from, and measures the risks the
issuing desk keeps: delta, vega, and correlation.

Every number below is written into this file by `scripts/run_all.py`. None is typed by hand.

## Results

<!-- headline -->
- Offered coupon 4.90% per quarter (19.60% a year); model price 97.89 (95% CI 97.78 to 97.99), so the issuer keeps 2.11 per 100, of which 1.67 comes from discounting at its own funding rate.
- Probability that the investor loses capital at maturity: 40.6%; average loss when it happens: 62.2 per 100. Probability of early redemption: 48.4%; expected life 3.07 years.
- The autocall is worth 9.40 per 100 to the issuer: the same coupons without it would price the note at 107.29.
- Correlation: the note is worth 92.51 at zero correlation and 104.47 at 0.95; +0.128 per correlation point. The investor is long correlation, the issuing desk short.
- Volatility: total vega -1.57 per vol point on all three stocks. The investor is short vol, the desk long vol.
<!-- /headline -->

## The product

The investor pays 100. Every quarter for 5 years (20 dates), each stock's level is
divided by its level on the launch date, and only the lowest of the three ratios (the
worst-of) counts.

| Worst-of on an observation date | Investor receives |
|---|---|
| at or above 100% (dates 1 to 19) | 100 + coupon, the note ends (autocall) |
| at or above 70% | the coupon, plus every coupon missed before (memory) |
| below 70% | nothing; the coupon is remembered |
| at maturity, never called, at or above 60% | 100 + coupon if at or above 70% |
| at maturity, below 60% | 100 x worst-of (a 45% worst-of pays 45, not 60) |

Example with a 2% quarterly coupon (a unit test in `tests/test_pricer.py`): worst-of 85%,
65%, 75%, 102% pays 2, 0, 4 (2 + the missed 2), then 102 and the note ends.

Two stocks can rally while the third falls: only the third counts. The investor never
gets the upside, only the coupons. That is what the high coupon pays for.

## Price, coupon and issuer margin

The coupon enters the price linearly (price = A + c x B on the same paths), so the fair
coupon and the coupon that leaves the bank a 2% margin are solved exactly, not by search.
The note is a debt of the bank, so its cash flows are discounted at the risk-free rate
plus the issuer's credit spread. The gap between the two discountings is the funding
benefit.

<!-- price -->
| Quantity | Value |
|---|---|
| Fair coupon, risk-free discounting (price = 100) | 4.97% per quarter (19.89% p.a.) |
| Fair coupon, issuer discounting at r + 0.80% | 5.25% per quarter (21.00% p.a.) |
| Offered coupon (2% margin, rounded down to 0.05%) | 4.90% per quarter (19.60% p.a.) |
| Price at issuer discounting, 95% CI | 97.89 [97.78, 97.99] |
| Price at risk-free discounting | 99.56 |
| Issuer margin (100 - price) | 2.11 |
| Value of the issuer's funding (risk-free minus issuer price) | 1.67 |
| Standard error, plain / antithetic (400,000 paths) | 0.0616 / 0.0544 |
| Variance reduction from antithetic variates | x1.28 |
| Probability of early redemption (dates 1 to 19) | 48.4% |
| Expected life | 3.07 years |
| Probability of a capital loss at maturity | 40.6% |
| Average loss when there is one | 62.2 per 100 |
<!-- /price -->

## Decomposition

Without the autocall, the note is a static portfolio:

    note = zero-coupon paying 100 + sum of digital coupons - down-and-in put

The put is the loss below 60%: `(100 - X) 1{X < 60}` for a final worst-of X. Because
`(K - X) 1{X < B} = (B - X)+ + (K - B) 1{X < B}`, it is a put struck at 60 plus 40
digital puts at 60, both with Black-Scholes closed forms for one stock (used in the tests).
With the autocall, each leg stops at the call date, so all legs are priced on the same
paths and sum to the price.

<!-- decomposition -->
| Leg | With autocall | Without autocall |
|---|---|---|
| Redemption of 100 (zero-coupon, paid at call or maturity) | 89.14 | 82.44 |
| Conditional coupons (digitals, with memory) | 29.56 | 54.85 |
| Short down-and-in put (loss below 60%) | -20.81 | -30.00 |
| **Note price** | **97.89** | **107.29** |
<!-- /decomposition -->

The autocall cuts the coupon stream short exactly when the stocks are doing well: it is
a call option held by the issuer, paid for by the investor.

## Greeks

Central bumps with common random numbers: every bumped price uses the same normal draws,
so the difference of two prices is not drowned in Monte Carlo noise. The standard error
of each Greek comes from the path-by-path differences.

<!-- greeks -->
| Underlying | Delta (per +1% spot) | Gamma (per 1% spot, squared) | Vega (per +1 vol point) |
|---|---|---|---|
| TotalEnergies | +0.189 (0.006) | -0.0081 (0.0117) | -0.564 (0.004) |
| BNP Paribas | +0.294 (0.005) | -0.0146 (0.0109) | -0.576 (0.004) |
| Airbus | +0.145 (0.005) | -0.0237 (0.0098) | -0.429 (0.004) |

Correlation sensitivity, all pairs +1 point: +0.128 (0.002) per 100 of notional.
Standard errors in brackets. Greeks are the investor's (long the note); the issuing desk holds the opposite sign.
<!-- /greeks -->

Gamma is not distinguishable from zero at this path count: the payoff is made of
digitals and a barrier, and a bump of a discontinuous payoff is noisy. Delta and vega are
measured to a few percent.

## Correlation

![price vs correlation](figures/price_vs_correlation.png)

<!-- curves -->
Price at uniform correlation 0: 92.51; at 0.5: 99.32; at 0.95: 104.47.
<!-- /curves -->

For two stocks, `min(a, b) = (a + b)/2 - |a - b|/2`: the worst-of is the average minus half
the spread. Lower correlation means a wider spread, a lower worst-of, fewer coupons and
more put losses. The investor is long correlation. The bank that sold the note is short
correlation, which is why worst-of notes can show high coupons on loosely correlated
stocks, and why dealers' books lose when correlation moves against them.

![price vs spot](figures/price_vs_spot.png)

The protection barrier is observed only at maturity, so with 5 years left there is no
cliff at 60% today: the curve is smooth and flattens above 100%, where the investor's
upside is capped at the coupons.

![convergence](figures/convergence.png)

## Model and inputs

- Black-Scholes for each stock, one flat volatility each, constant correlation matrix,
  continuous dividend yield, flat risk-free rate. The drift is `r - q`; the issuer spread
  only discounts.
- Paths are simulated exactly at the 20 observation dates,
  `S(t+dt) = S(t) exp((r - q - vol^2/2) dt + vol sqrt(dt) Z)`. Every event falls on an
  observation date, so there is no discretisation error.
- Correlated draws by Cholesky, `Z = L W` with `C = L L^T`, so `Cov(Z) = L L^T = C`. A
  singular matrix (correlation 1) falls back to `C = V Lambda V^T`, `A = V Lambda^(1/2)`.
- Antithetic variates. A pair (W, -W) is one independent sample, so the standard error
  is computed on pair averages.

<!-- inputs -->
| | TotalEnergies | BNP Paribas | Airbus |
|---|---|---|---|
| Spot at snapshot (EUR) | 80.55 | 93.44 | 200.85 |
| Volatility (realised, annualised) | 24.3% | 28.7% | 28.4% |
| Dividend yield (trailing 12 months) | 4.3% | 6.2% | 1.6% |
| Correlation with TotalEnergies | 1.00 | 0.30 | 0.22 |
| Correlation with BNP Paribas | 0.30 | 1.00 | 0.53 |
| Correlation with Airbus | 0.22 | 0.53 | 1.00 |

| Year | TotalEnergies / BNP Paribas | TotalEnergies / Airbus | BNP Paribas / Airbus |
|---|---|---|---|
| 2022 | 0.42 | 0.46 | 0.66 |
| 2023 | 0.49 | 0.27 | 0.49 |
| 2024 | 0.32 | 0.24 | 0.32 |
| 2025 | 0.41 | 0.35 | 0.50 |
| 2026 | -0.22 | -0.34 | 0.54 |

Snapshot 2026-12-04, window 2021-12-06 to 2026-12-04, 1280 daily returns. Rate 3.06% (ECB AAA euro area 5y spot rate (continuous), 2026-12-03). Issuer spread 0.80% (assumption: order of a 5y senior spread for a large French bank, not market data).
<!-- /inputs -->

## Limits

- Realised volatility stands in for implied volatility: there is no free implied surface
  on single European stocks. The vega table shows what one vol point is worth.
- Flat volatility ignores skew. A barrier product is sensitive to how much the market
  charges for downside protection, so the down-and-in put is likely underpriced here.
  The next step (model risk) prices the same note under local vol and Heston.
- The correlation window is 5 years, the life of the product, chosen before any price was
  computed. Correlation is not stable from one year to the next (see the yearly table
  under Model and inputs): a short window would give a different price and coupon.
- The issuer spread is an assumption, not market data.

## Tests

`pytest` checks the pricer against closed forms and limit cases: zero-coupon minus put vs
Black-Scholes; coupons without memory vs digitals; worst-of digital at zero correlation
vs the product of probabilities; two-stock worst-of digital and its correlation
sensitivity vs the bivariate normal; identical stocks at correlation 1 vs one stock;
certain call on date 1; delta and vega vs closed form; legs sum to the price; standard
error halves with 4x paths; Cholesky reproduces the target correlation; antithetic lowers
the standard error; the solved coupon hits its target; the course's Phoenix scenarios;
loss counted from 100, not from the barrier.

## Run

    uv venv && uv pip install -e ".[test]"
    pytest
    python scripts/fetch_market.py   # optional: refreshes data/market.json (network)
    python scripts/run_all.py        # prices, Greeks, charts, and rewrites the numbers here

## Next

1. Delta-hedge backtest on real prices: launch the note on past dates, hedge daily with
   costs, and split the desk's P&L.
2. Model risk: the same note under Black-Scholes, local vol and Heston.
3. Control variates and Sobol quasi-random numbers.
