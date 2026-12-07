# Worst-of Phoenix autocall

I priced a 5-year worst-of Phoenix autocall on TotalEnergies, BNP Paribas and Airbus with
Monte Carlo. I split the note into the pieces a structurer would quote, worked out how
much the bank keeps on every €100 sold, and measured what the investor is really exposed
to: the stocks, their volatility, and how they move together.

![What the investor's 100 euros buy](figures/decomposition.png)

## Why I built this

After taking the structuring and pricing courses at ECE Paris, I knew the theory: a
structured product is a bond plus some options. But in class the Phoenix had one stock,
one observation a year, and two scenarios worked by hand. The notes banks actually sell
are on three stocks, observed every quarter, with coupons that look way too good. I
wanted to price one myself, from real market data, and see where that coupon comes from.

Quick definitions:

- **Autocall**: a note that ends early, on its own, if the stocks are back above their
  starting level on an observation date. You get your money back plus the coupon.
- **Phoenix**: an autocall that pays a coupon on every observation date where the stocks
  are above a lower barrier (here 70%), even if the note is not called. Missed coupons
  are paid later (memory).
- **Worst-of**: everything is measured on the worst of the three stocks. If two stocks
  double and one drops 40%, the note only sees the drop.

So this project prices a note that can stop before maturity, pays a coupon each quarter
as long as the worst stock holds up, and gives the investor the full loss of the worst
stock if it ends below 60% after 5 years.

## The note

You invest €100. Every quarter for 5 years, I look at each stock against its level on day
one and keep the worst one.

| Worst stock on an observation date | You get |
|---|---|
| 100% or more (quarters 1 to 19) | €100 + the coupon, and the note stops |
| 70% or more | the coupon, plus any coupon you missed before |
| below 70% | nothing this time, the coupon is kept for later |
| after 5 years, 60% or more | your €100 back |
| after 5 years, below 60% | €100 x the worst stock: at 45% you get €45, not €60 |

Example with a €2 coupon: the worst stock is at 85%, 65%, 75%, then 102%. You get €2,
then nothing, then €4 (this quarter's and the missed one), then €102 and it's over.

## What I found

Market data from 2026-12-04. I set the coupon so that the bank keeps €2 on every €100.

**The coupon is high because the risk is high.** The bank can offer 4.90% a quarter,
19.6% a year. But in 40.6% of the simulations the note is never called and the
worst stock ends below 60%, and then the investor loses €62 on average. The note
gets called early in 48.4% of the paths, so it lasts 3.1 years on average, not 5.

**The note is a bond, a set of digitals, and a put the investor sold.** Each piece stops
when the note is called, so I price the three on the same paths and they add up to the
price:

| Piece | With the autocall | Without it |
|---|---|---|
| Zero-coupon bond: pays back €100 at the call date or after 5 years | €89.14 | €82.44 |
| Coupons: one digital option per quarter, with memory | €29.56 | €54.85 |
| Down-and-in put sold by the investor: the loss below 60% | -€20.81 | -€30.00 |
| **The note** | **€97.89** | **€107.29** |

The autocall alone is worth €9.40 to the bank. It stops the note when all three
stocks are up, which is when the investor was about to collect years of easy coupons. The
bad paths never get called, so the investor keeps those.

**Most of the bank's margin comes from funding.** Out of the €2.11 the bank keeps,
€1.67 comes from discounting the note at its own borrowing rate, 0.80% above the
risk-free rate. Buying the note is lending money to the bank, and if the bank goes under
the investor loses. At the risk-free rate the note is worth €99.56, so the coupon
itself is only €0.44 below fair.

**The investor wants the stocks to move together.** Same coupon, same random numbers,
only the correlation changes:

![Note price against correlation](figures/price_vs_correlation.png)

At zero correlation the note is worth €92.51, at 0.95 it is worth €104.47. With two
stocks, `min(a, b) = (a + b)/2 - |a - b|/2`: the worst one is the average minus half the
gap. A stock that runs ahead gives the investor nothing more, a stock that falls behind
becomes the worst one. Three loosely correlated stocks are three separate chances to
break the barrier. So the investor is long correlation and the bank is short. That is
also why these notes mix sectors, here oil, banking and aerospace: lower correlation
makes the note cheaper, so the bank can show a bigger coupon. The project note I started
from had this the other way round.

**The investor is short volatility.** One more point of vol on all three stocks costs the
investor €1.57 per €100: the put he sold gets more expensive and the coupons get
less likely. These are the investor's Greeks, the bank holds the opposite:

| Stock | Delta, per +1% move | Vega, per +1 vol point |
|---|---|---|
| TotalEnergies | +€0.189 (+/- 0.006) | -€0.564 (+/- 0.004) |
| BNP Paribas | +€0.294 (+/- 0.005) | -€0.576 (+/- 0.004) |
| Airbus | +€0.145 (+/- 0.005) | -€0.429 (+/- 0.004) |

Correlation: +€0.128 per €100 for one more point on every pair.

I left gamma out. With digitals and a barrier, the payoff jumps, so bumping it gives
noise at this number of paths.

> [!IMPORTANT]
> 19.6% a year is more than retail notes on similar stocks usually pay. My vol is
> historical and flat, with no skew, so the put the investor sells is probably too cheap
> here. BNP pays a 6.2% dividend, which drags its expected price down. The call
> barrier stays at 100% instead of going down over time. And the bank's credit spread is
> my assumption, not market data. These are the numbers of this model on these inputs,
> not a quote.

## How it works

```mermaid
flowchart LR
    A[5 years of prices, dividends, ECB rate] --> B[Vols, correlations, dividend yields]
    B --> C[Cholesky: correlated random draws]
    C --> D[Simulate the 3 stocks on the 20 dates]
    D --> E[Cash flows on each path: call, coupons with memory, loss below 60%]
    E --> F[Discount at the rate + the bank's spread]
    F --> G[Price, error bar, the three pieces]
    D --> H[Same draws, one input moved]
    H --> I[Delta, vega, correlation]
    classDef data fill:#2a9d8f,color:#fff,stroke:#264653
    classDef sim fill:#264653,color:#fff,stroke:#264653
    classDef out fill:#e76f51,color:#fff,stroke:#264653
    class A,B data
    class C,D,E,F,H sim
    class G,I out
```

- Each stock moves as `S(t+dt) = S(t) exp((r - q - vol^2/2) dt + vol sqrt(dt) Z)`. This
  step is exact whatever `dt` is, and nothing in the payoff happens between two
  observation dates, so 20 steps per path are enough.
- To make the three stocks move together I use a Cholesky factor: `Z = L W` with
  `C = L L^T`, so the draws have correlation `C`.
- The coupon only scales what gets paid, it never changes when the note stops, so the
  price is `A + coupon x B` on the same paths and I solve the coupon directly. At the
  risk-free rate, the fair coupon is 19.9% a year.
- Antithetic draws (each draw and its mirror) cut the variance by x1.28.

My inputs, from `src/analysis/fetch_market.py`:

| | TotalEnergies | BNP Paribas | Airbus |
|---|---|---|---|
| Volatility, realised | 24.3% | 28.7% | 28.4% |
| Dividend yield, last 12 months | 4.3% | 6.2% | 1.6% |
| Correlation with TotalEnergies | 1.00 | 0.30 | 0.22 |
| Correlation with BNP Paribas | 0.30 | 1.00 | 0.53 |
| Correlation with Airbus | 0.22 | 0.53 | 1.00 |

Prices 2021-12-06 to 2026-12-04, 1280 daily returns. Risk-free rate 3.06%, ECB AAA euro area 5y spot rate (continuous), 2026-12-03. Issuer spread 0.80%, assumption: order of a 5y senior spread for a large French bank, not market data.

I used 5 years of prices, the life of the note, and fixed that before pricing anything.
One year would not have been enough: in 2026 TotalEnergies moved against the other two.

| Year | TotalEnergies / BNP Paribas | TotalEnergies / Airbus | BNP Paribas / Airbus |
|---|---|---|---|
| 2022 | 0.42 | 0.46 | 0.66 |
| 2023 | 0.49 | 0.27 | 0.49 |
| 2024 | 0.32 | 0.24 | 0.32 |
| 2025 | 0.41 | 0.35 | 0.50 |
| 2026 | -0.22 | -0.34 | 0.54 |

## How I checked it

![Monte Carlo price and its 95% band as I add paths](figures/convergence.png)

17 tests, each one a result the pricer has to match, not a saved output:

- the bond minus the put against Black-Scholes (the put is a put at 60% plus 40 digital puts)
- the coupons without memory against Black-Scholes digitals
- the worst-of digital at zero correlation against the product of the three probabilities
- a two-stock worst-of digital and its correlation sensitivity against the bivariate normal
- three identical stocks at correlation 1 against one stock
- delta and vega against the closed form
- barriers at zero: the note is called on the first date for sure, the price is known
- the three pieces add up to the price, and the error shrinks like 1/sqrt(n)
- the two Phoenix scenarios from my structuring course, cash flow by cash flow

Where my course and the market differ (strike of the put, memory, dividends) is in
[docs/course-vs-market.md](docs/course-vs-market.md).

## Layout

```
src/phoenix/     the pricer: product.py (cash flows), paths.py, pricer.py, greeks.py,
                 market.py, closed_form.py (Black-Scholes pieces used by the tests)
src/analysis/    fetch_market.py, price_note.py, risk.py, run_all.py (writes this README)
tests/           the checks above
data/            market.json, the market snapshot I priced on
results/         every number in this README, as json and markdown
figures/         the charts
docs/            the plan, course vs market, the README template
```

## Run it

```bash
git clone https://github.com/geohadd14/phoenix-autocall.git
cd phoenix-autocall
pip install -e ".[test]"
python -m pytest
python src/analysis/run_all.py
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
