# Course vs market vs this repo

Checked 2026-12-07 against the Structuration notes (`notes-src/cours_structu`, Sec 4.3 and
5.6) and the Pricing Monte Carlo slides (Sanoussi Mani, 2026).

| Point | Course | Market practice | This repo |
|---|---|---|---|
| Observation | annual | quarterly or monthly is common | quarterly, 20 dates |
| Autocall barrier | 120% | 100%, often stepping down over time | 100%, flat |
| Coupon memory | none | memory is common in retail Phoenix | memory (option `memory=False`) |
| Underlying | one | worst-of 2 or 3 stocks or indices | worst-of 3 stocks |
| Loss below the protection barrier | Bc - S_T (put struck at the coupon barrier) | S0 - S_T (put struck at 100) | 100 - S_T; the course version is `put_strike=0.8` and is a unit test |
| Teacher's cahier | "client short PDO" | the loss only appears below the barrier, so it is a down-and-in put | short PDI (the course notes already correct this) |
| Correlation sign (CV project note) | "worst-of is short correlation for the investor" | investor long correlation, dealer short (Risk.net on worst-of autocall books) | measured: price rises with correlation, see README |
| Black-Scholes SDE | dS/S = r dt + vol dW, no dividends | dividends lower the forward and matter a lot for BNP | drift r - q |
| Cholesky failure | semi-definite case: reduce the dimension | eigen decomposition is the usual fallback | eigen fallback A = V Lambda^(1/2), slide 28 |
| Antithetic standard error | estimator over 2M samples | a pair is one sample | SE on pair averages |
| Greeks of digitals | forward and centred bumps (exercise slide 84) | same, with common random numbers | centred bumps, common random numbers, SE per Greek |

Two market points the course does not cover and the README uses:

- Issuer funding: the note is the bank's debt, discounted at its own funding rate, which is
  part of the margin.
- Peak vega: the desk is long vega while spot is well above the barrier. Near the barrier
  the vega turns over and desks buy vol back in a selloff (Risk.net, "Autocalls hit peak
  vega, where hedging costs mount").
