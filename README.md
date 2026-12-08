# Worst-of Phoenix autocall

I priced a 5-year worst-of Phoenix autocall on TotalEnergies, BNP Paribas and Airbus with
Monte Carlo, split it into the pieces a structurer would quote, and worked out how much
the bank keeps on every €100 sold.

The short answer: the bank can pay 19.6% a year and still keep €2.11 on every
€100, because the investor has a 40.6% chance of losing capital, €62 on
average when it happens.

![What the investor's 100 euros buy](figures/decomposition.png)

## Why I built this

After the structuring and pricing courses at ECE Paris, I knew that a structured product
is a bond plus some options. But in class the Phoenix had one stock and two scenarios
worked by hand. The notes banks sell are on three stocks, observed every quarter, with
coupons that look way too good. I wanted to price one from real market data and see
where that coupon comes from.

- **Autocall**: a note that ends early, on its own, if the stocks are back above their
  starting level on an observation date. You get your money back plus the coupon.
- **Phoenix**: an autocall that also pays a coupon on every date where the stocks are
  above a lower barrier, here 70%. Missed coupons are paid later (memory).
- **Worst-of**: everything is measured on the worst of the three stocks. If two double
  and one drops 40%, the note only sees the drop.

## The note

You invest €100. Every quarter for 5 years, I compare each stock to its level on day one
and keep the worst one.

| Worst stock on an observation date | You get |
|---|---|
| 100% or more (quarters 1 to 19) | €100 + the coupon, and the note stops |
| 70% or more | the coupon, plus any coupon you missed before |
| below 70% | nothing this time, the coupon is kept for later |
| after 5 years, 60% or more | your €100 back |
| after 5 years, below 60% | €100 x the worst stock: at 45% you get €45, not €60 |

## What I found

Market data from 2026-12-04, coupon set so the bank keeps €2 on every €100.

**The coupon pays for a big risk.** 4.90% a quarter, 19.6% a year. The note
is called early in 48.4% of the paths and lasts 3.1 years on average, but in
40.6% of them it ends below 60% and the investor loses €62 on average.

**The note is a bond, a set of digitals, and a put the investor sold.** Each piece stops
when the note is called, so I price all three on the same paths and they add up:

| Piece | With the autocall | Without it |
|---|---|---|
| Zero-coupon bond: €100 back at the call date or after 5 years | €89.14 | €82.44 |
| Coupons: one digital option per quarter, with memory | €29.56 | €54.85 |
| European down-and-in put sold by the investor: the loss below 60% at maturity | -€20.81 | -€30.00 |
| **The note** | **€97.89** | **€107.29** |

The autocall alone is worth €9.40 to the bank. It stops the note when all three
stocks are up, just when the investor was about to collect years of easy coupons. The bad
paths never get called.

**Most of the bank's margin comes from funding.** Out of €2.11, €1.67 comes from
discounting the note at the bank's own borrowing rate, 0.80% above the risk-free
rate: buying the note is lending to the bank. The coupon itself is only €0.44
below fair.

**The investor wants the stocks to move together.** Same coupon, same random numbers,
only the correlation changes:

![Note price against correlation](figures/price_vs_correlation.png)

At zero correlation the note is worth €92.51, at 0.95 it is worth €104.47. A stock
that runs ahead gives the investor nothing more, a stock that falls behind becomes the
worst one, so three loosely correlated stocks are three chances to break the barrier.
The investor is long correlation, the bank short. That is why these notes mix sectors:
lower correlation makes the note cheaper, so the bank can show a bigger coupon.

**The investor is short volatility.** One more vol point on all three stocks costs him
€1.57 per €100: the put he sold gets more expensive and the coupons less likely.

| Stock | Delta, per +1% move | Vega, per +1 vol point |
|---|---|---|
| TotalEnergies | +€0.189 (+/- 0.006) | -€0.564 (+/- 0.004) |
| BNP Paribas | +€0.294 (+/- 0.005) | -€0.576 (+/- 0.004) |
| Airbus | +€0.145 (+/- 0.005) | -€0.429 (+/- 0.004) |

**19.6% is my terms, not a market quote.** Banks show 10-14% on notes like this.
No input is wrong: mine are riskier, with three loosely correlated stocks, BNP's
6.2% dividend, 24-29% historical vols and a 60% barrier. With more typical terms the
same pricer gives 12.2%:

| Case | Coupon a year (2% margin) |
|---|---|
| My inputs, before rounding the coupon down | 19.7% |
| Typical terms: correlation 0.5, vols 3 points lower, 3% dividends, 50% barrier | 12.2% |
| Dividends 1 point lower / higher | 18.0% / 21.5% |
| Vols 2 points lower / higher | 17.6% / 21.8% |

Higher dividends and higher vol both push the coupon up: they make the put the investor
sells worth more, and the coupon pays for it.

## What this taught me

- A high coupon is never free. The investor is selling a put on the worst of three stocks,
  and the coupon is the premium for it.
- Worst-of means the investor is long correlation: the less the stocks move together, the
  more likely one of them ends below the barrier, so the coupon goes up.
- The autocall works for the bank. It ends the note when the stocks are doing well, which
  is exactly when the coupons are easiest to earn.
- Most of what the bank keeps comes from funding, not from the options. Buying the note is
  lending to the bank at 0.80% over the risk-free rate (my assumption, not market data).

## Next

Replace the flat historical vol with a Heston model so the skew is priced, then run a
delta-hedge backtest on real prices to see what it takes for the bank to manage its side
of the note.

## How it works

- Each stock follows Black-Scholes, simulated only on the 20 observation dates. That step
  is exact, so no daily grid is needed. A Cholesky factor gives the three stocks the right
  correlation.
- The coupon never changes when the note stops, only how much is paid, so the price is
  `A + coupon x B` and I solve the coupon directly.
- 17 tests check each piece against its Black-Scholes closed form, the worst-of
  against cases where the answer is known (zero correlation, correlation 1), the Greeks,
  and two Phoenix scenarios whose cash flows I worked out by hand.

Inputs: [results/inputs.md](results/inputs.md). Pricer in `src/phoenix`, scripts in
`src/analysis`.

## Run it

```bash
pip install -e ".[test]" && python src/analysis/run_all.py
```

That recomputes every number and chart in this README. `python -m pytest` runs the tests.

---

Author: Georges Al Haddad
