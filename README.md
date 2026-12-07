# Worst-of Phoenix autocall

A 5-year note on the worst of TotalEnergies, BNP Paribas and Airbus, priced by Monte
Carlo, to find out what a 19.6% a year coupon is paying for and how much of the
investor's 100 the bank keeps.

![What the investor's 100 buys](figures/decomposition.png)

## Why I built this

In the structuring course, the Phoenix is one stock, observed once a year, and a table
with two scenarios. The notes banks actually sell look different: the worst of three
stocks, observed every quarter, with missed coupons paid later, and a coupon well above
anything a bond pays. The course gives the pieces, a bond, some digitals and a put, but
not their size. I wanted to price one note end to end, from real market data, and see
what each piece is worth, who is exposed to what, and where the bank makes its money.

## The product

The investor pays 100. Every quarter, each stock is divided by its level on the launch
date, and only the lowest of the three ratios counts, the worst-of.

| Worst-of on an observation date | The investor gets |
|---|---|
| 100% or more (quarters 1 to 19) | 100 + the coupon, and the note ends |
| 70% or more | the coupon, plus every coupon missed before |
| below 70% | nothing this quarter, the coupon is remembered |
| at 5 years, 60% or more | 100 back |
| at 5 years, below 60% | 100 x the worst-of: 45% pays 45, not 60 |

With a 2% coupon, a worst-of at 85%, 65%, 75%, then 102% pays 2, 0, 4, then 102 and the
note is over. Two stocks can double while the third falls: only the third counts.

## What it found

Market data from 2026-12-04. The coupon is set so the bank keeps 2 per 100.

**The coupon pays for a 40.6% chance of losing capital.** The bank can offer
4.90% a quarter, 19.6% a year. In 40.6% of the simulated paths the
note is never called and the worst-of ends below 60%, and the investor then loses
62 per 100 on average. The note is called early in 48.4% of the paths, and its
expected life is 3.1 years, not 5.

**The note is a bond, a strip of digitals and a put the investor sold.** Each piece
stops at the call date, so all three are priced on the same paths and add up to the
price:

| Piece | With the autocall | Without it |
|---|---|---|
| Zero-coupon: 100 paid at the call date or at 5 years | 89.14 | 82.44 |
| Coupons: a digital on each date, with memory | 29.56 | 54.85 |
| Short down-and-in put: the loss below 60% | -20.81 | -30.00 |
| **Note** | **97.89** | **107.29** |

The autocall is worth 9.40 to the bank. It ends the note when all three stocks
are up, which is exactly when the investor was about to collect years of safe coupons.
The bad paths are never called. The investor keeps the bad scenarios and loses the good
ones.

**Most of the bank's margin is funding, not structuring.** Of the 2.11 the bank
keeps, 1.67 comes from discounting the note at its own borrowing rate, 0.80%
above the risk-free rate. The note is a loan from the investor to the bank, and the
investor carries the bank's credit risk. At the risk-free rate the same note is worth
99.56: the coupon itself is only 0.44 below fair.

**The investor is long correlation, the bank short.** Same coupon, same random numbers,
only the correlation moves:

![Note price against correlation](figures/price_vs_correlation.png)

At zero correlation the note is worth 92.51, at 0.95 it is worth 104.47. For two
stocks, `min(a, b) = (a + b)/2 - |a - b|/2`: the worst-of is the average minus half the
gap. A stock that runs ahead pays the investor nothing extra, a stock that falls behind
becomes the worst-of. Loosely correlated stocks give three separate chances to break the
barrier. That is why worst-of notes mix sectors, here an oil major, a bank and a plane maker: low
correlation makes the note cheaper, so the headline coupon can be higher. The project
note I started from had this sign the other way round.

**The investor is short volatility.** One more vol point on all three stocks costs the
investor 1.57 per 100, through the put he sold and the coupons, which become
less likely. Greeks are the investor's, the bank holds the opposite:

| Stock | Delta, per +1% | Vega, per +1 vol point |
|---|---|---|
| TotalEnergies | +0.189 (+/- 0.006) | -0.564 (+/- 0.004) |
| BNP Paribas | +0.294 (+/- 0.005) | -0.576 (+/- 0.004) |
| Airbus | +0.145 (+/- 0.005) | -0.429 (+/- 0.004) |

Correlation: +0.128 per 100 for one more point on every pair.

Gamma cannot be told apart from zero at this path count. The payoff is made of digitals
and a barrier, and bumping a payoff that jumps is noisy.

> [!IMPORTANT]
> 19.6% a year is more than retail notes on similar baskets pay. Here the
> volatility is realised, flat, with no skew, so the put the investor sold is probably
> too cheap. BNP's 6.2% dividend yield pulls its forward down. The autocall barrier
> stays at 100% instead of stepping down. And the bank's credit spread is an
> assumption, not market data. Read the numbers as this model on these inputs, not as
> a quote.

## How it works

```mermaid
flowchart LR
    A[5 years of prices, dividends, ECB rate] --> B[Vols, correlations, dividend yields]
    B --> C[Cholesky: correlated draws]
    C --> D[Simulate the 3 stocks at the 20 dates]
    D --> E[Cash flows on each path: call, coupons with memory, loss below 60%]
    E --> F[Discount at r + issuer spread]
    F --> G[Price, error bar, the three pieces]
    D --> H[Same draws, one input bumped]
    H --> I[Delta, vega, correlation]
    classDef data fill:#2a9d8f,color:#fff,stroke:#264653
    classDef sim fill:#264653,color:#fff,stroke:#264653
    classDef out fill:#e76f51,color:#fff,stroke:#264653
    class A,B data
    class C,D,E,F,H sim
    class G,I out
```

- Each stock moves as `S(t+dt) = S(t) exp((r - q - vol^2/2) dt + vol sqrt(dt) Z)`. That
  step is exact for any `dt`, and nothing in the payoff happens between two observation
  dates, so 20 steps per path are enough, with no discretisation error.
- Correlated draws: `Z = L W` with `C = L L^T`, so `Cov(Z) = L L^T = C`.
- The coupon enters the price linearly, `price = A + c x B` on the same paths, so the
  coupon that leaves the bank 2 per 100 is solved exactly. At the risk-free rate the
  fair coupon is 19.9% a year.
- Antithetic draws cut the variance by x1.28. The error bar is computed on the
  pairs, since a draw and its mirror are one sample, not two.

Inputs, from `scripts/fetch_market.py`:

| | TotalEnergies | BNP Paribas | Airbus |
|---|---|---|---|
| Volatility, realised | 24.3% | 28.7% | 28.4% |
| Dividend yield, last 12 months | 4.3% | 6.2% | 1.6% |
| Correlation with TotalEnergies | 1.00 | 0.30 | 0.22 |
| Correlation with BNP Paribas | 0.30 | 1.00 | 0.53 |
| Correlation with Airbus | 0.22 | 0.53 | 1.00 |

Prices 2021-12-06 to 2026-12-04, 1280 daily returns. Risk-free rate 3.06%, ECB AAA euro area 5y spot rate (continuous), 2026-12-03. Issuer spread 0.80%, assumption: order of a 5y senior spread for a large French bank, not market data.

The correlation window is 5 years, the life of the note, fixed before any price was
computed. One year is not enough: in 2026 TotalEnergies moved against the other two.

| Year | TotalEnergies / BNP Paribas | TotalEnergies / Airbus | BNP Paribas / Airbus |
|---|---|---|---|
| 2022 | 0.42 | 0.46 | 0.66 |
| 2023 | 0.49 | 0.27 | 0.49 |
| 2024 | 0.32 | 0.24 | 0.32 |
| 2025 | 0.41 | 0.35 | 0.50 |
| 2026 | -0.22 | -0.34 | 0.54 |

## How it is checked

![Monte Carlo price and its 95% band as paths are added](figures/convergence.png)

17 tests, each a property the pricer has to satisfy, not a stored output:

- zero-coupon minus the put against Black-Scholes; the put is `put(60) + 40 digital puts(60)`
- coupons without memory against Black-Scholes digitals
- worst-of digital at zero correlation against the product of the three probabilities
- two-stock worst-of digital, and its correlation sensitivity, against the bivariate normal
- three identical stocks at correlation 1 against one stock
- delta and vega against a bumped closed form
- barriers at zero: called on the first date for sure, price known exactly
- the three pieces add up to the price; the error falls as 1/sqrt(n)
- the course's two Phoenix scenarios, cash flow by cash flow

Where the course and the market differ (strike of the put, memory, the "short PDO" in the
course notes, dividends) is written up in [docs/course-vs-market.md](docs/course-vs-market.md).

## Layout

```
phoenix/      product.py (the cash flows), paths.py (correlated paths), pricer.py,
              greeks.py, closed_form.py (Black-Scholes pieces for the tests)
tests/        the checks above
scripts/      fetch_market.py, price_note.py, risk.py, run_all.py (writes this README)
data/         market.json, the frozen market snapshot
results/      every number shown here, as json and markdown
figures/      the plots
```

## Run it

```bash
git clone https://github.com/geohadd14/phoenix-autocall.git
cd phoenix-autocall
pip install -e ".[test]"
python -m pytest
python scripts/run_all.py
```

```python
from phoenix.market import Market
from phoenix.pricer import price
from phoenix.product import Phoenix

note = Phoenix.periodic(5, 4, coupon=0.0490)
r = price(note, Market.from_json("data/market.json"))
r.price, r.ci95, r.legs
```

---

Author: Georges Al Haddad
