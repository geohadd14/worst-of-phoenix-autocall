# phoenix-autocall - plan

Written 2026-12-06. Source: teacher's note `Projet CV - autocall Phoenix.md` (5 Dec 2026).

## Goal

Price a 3-asset worst-of Phoenix autocall by Monte Carlo, split its price into the pieces
a structurer would quote, measure its risks (Greeks, correlation), and show the issuer
margin. One README a recruiter on a structuring, sales or trading desk can read in five
minutes, with every number produced by a script in the repo.

CV line (target, numbers filled by code):
"Priced a 3-asset worst-of Phoenix autocall by Monte Carlo (Cholesky, antithetic
variates), decomposed it into zero-coupon, short down-and-in put and digital coupons,
measured Greeks and correlation risk, and computed the issuer margin."

## The product (frozen for v1)

| Term | Value |
|---|---|
| Underlyings | TotalEnergies, BNP Paribas, Airbus (worst-of) |
| Notional | 100 |
| Maturity | 5 years, quarterly observations (20 dates) |
| Autocall | worst-of >= 100% of initial on dates 1 to 19: pay 100 + coupon, stop |
| Coupon | worst-of >= 70%: pay coupon c, plus all unpaid past coupons (memory) |
| Protection | at maturity, worst-of >= 60%: pay 100; below: pay 100 x worst-of (1:1 loss) |
| Issue price | 100 |

Three stocks from different sectors, not three indices: Euro Stoxx 50, CAC 40 and DAX
move together (correlation around 0.9), so a worst-of on them is close to a single-asset
note and the correlation story disappears.

## Model (v1)

- Black-Scholes, one flat vol per stock, constant correlation matrix, continuous dividend
  yield, flat risk-free rate, optional issuer credit spread for discounting.
- Paths are simulated exactly at the 20 observation dates (log-normal steps). Every event
  is on an observation date, so there is no discretisation error and no daily grid.
- Correlated shocks by Cholesky: Z = L W with C = L L^T.
- Variance reduction: antithetic variates, effect measured (variance ratio at equal cost).
- Market inputs: `src/analysis/fetch_market.py` downloads 2 years of daily closes and
  dividends, computes realised vols, correlation matrix and dividend yields, and freezes
  them in `data/market.json` with the snapshot date. The rate and the spread are declared
  inputs with their source. Realised vol stands in for implied vol (no free implied
  surface on single European stocks); the README says so and the vega shows what it costs.

## Smallest finished thing (v1)

### M1 - single-asset engine and closed-form tests
- `src/phoenix/product.py` (terms), `src/phoenix/market.py` (inputs), `src/phoenix/paths.py`
  (correlated GBM at observation dates, antithetic), `src/phoenix/pricer.py` (cash flows per
  path, price, standard error, 95% CI, one value per leg).
- `src/phoenix/closed_form.py`: BS put, cash-or-nothing digital, European-barrier PDI
  (= put struck at B + (K - B) digital put at B).
- Tests (pytest), all must pass:
  1. 1 asset, autocall off, coupon 0: price = ZC - PDI, matches closed form within 3 SE.
  2. 1 asset, autocall off, no memory: each coupon = c x discounted digital, closed form.
  3. 3 identical assets with correlation 1: price = 1-asset price.
  4. Correlation 0, one date: P(worst >= B) = product of single-asset probabilities.
  5. Autocall and coupon barriers at 0: called on date 1 for sure, price = (100 + c) DF(t1).
  6. Legs sum to the total price path by path.
  7. SE falls like 1/sqrt(N); the 95% CI covers the closed form.
  8. Cholesky shocks reproduce the target correlation; antithetic lowers the variance.
- Shipped when: `pytest` green.

### M2 - the real note: price, fair coupon, issuer margin
- `src/analysis/fetch_market.py` and `data/market.json` (frozen).
- Price at a market-like coupon, with CI, and with and without antithetic.
- Fair coupon: price is linear in c (price = A + c B on the same paths), so the coupon
  that gives price = 100 is solved exactly, as is the coupon for a 2% margin.
- Issuer margin = 100 - model price, with spread 0 and with the issuer's spread.
- Shipped when: `results/price.md` written by the script.

### M3 - decomposition, Greeks, correlation
- Decomposition table: redemption (callable zero-coupon), digital coupons, short PDI.
  Each leg dies at the call date, so the legs are priced on the same paths and sum to
  the price (test 6). A second column without autocall shows what the call feature is
  worth.
- Greeks by central bumps with common random numbers: delta and gamma per stock (1%
  spot bump), vega per stock (1 vol point), correlation sensitivity (all pairs +-5
  points, matrix checked positive definite). Standard error of each Greek from 10 seeds.
- Charts: price vs uniform correlation 0 to 0.95; price vs spot of the worst stock;
  convergence with CI band.
- Shipped when: `results/greeks.md`, `results/decomposition.md` and 3 PNGs in `figures/`.

### M4 - README
- Product explained with one good and one bad numeric scenario; model and its limits;
  tables pasted from `results/` by `src/analysis/run_all.py` (no hand-typed number);
  who is long and short correlation, and why; how to run.
- Shipped when: `python scripts/run_all.py && pytest` reproduces every README number.
  Then: recruiter-ready, CV bullet offered to the finance session.

## After v1 ships, in this order, each only once the previous one is done

5. Delta-hedge backtest on real prices: launch the note on past dates, the desk delta
   hedges each stock daily with costs; P&L split into where the desk gains and loses.
6. Model risk: same note under BS, local vol and Heston calibrated to one surface; explain
   the price gap (skew matters for a barrier product).
7. Control variate and Sobol quasi-random numbers.

## Out of scope for v1

Implied vol surface, stochastic rates, daily barrier monitoring, the hedge backtest, any
calibration. Reuse allowed: `structured-products-lab/src/pricer/paths.py` and
`payoffs.py` (read, not revived).

## Check already run (2026-12-06, scratch script, not a repo number)

Price of a similar note rises with correlation (0.81 at 0, 0.86 at 0.3, 0.95 at 0.9):
the investor is long correlation, the issuing desk short. The teacher's note says the
reverse; M3 settles it with the repo's own chart.
