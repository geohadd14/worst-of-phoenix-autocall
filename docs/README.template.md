# Worst-of Phoenix autocall

A 5-year note on the worst of TotalEnergies, BNP Paribas and Airbus, priced by Monte
Carlo, to find out what a ${coupon_pa} a year coupon is paying for and how much of the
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

Market data from ${asof}. The coupon is set so the bank keeps 2 per 100.

**The coupon pays for a ${p_loss} chance of losing capital.** The bank can offer
${coupon_q} a quarter, ${coupon_pa} a year. In ${p_loss} of the simulated paths the
note is never called and the worst-of ends below 60%, and the investor then loses
${avg_loss} per 100 on average. The note is called early in ${p_call} of the paths, and its
expected life is ${life} years, not 5.

**The note is a bond, a strip of digitals and a put the investor sold.** Each piece
stops at the call date, so all three are priced on the same paths and add up to the
price:

| Piece | With the autocall | Without it |
|---|---|---|
| Zero-coupon: 100 paid at the call date or at 5 years | ${zc} | ${zc_nc} |
| Coupons: a digital on each date, with memory | ${cpn} | ${cpn_nc} |
| Short down-and-in put: the loss below 60% | ${put} | ${put_nc} |
| **Note** | **${price}** | **${price_nc}** |

The autocall is worth ${call_value} to the bank. It ends the note when all three stocks
are up, which is exactly when the investor was about to collect years of safe coupons.
The bad paths are never called. The investor keeps the bad scenarios and loses the good
ones.

**Most of the bank's margin is funding, not structuring.** Of the ${margin} the bank
keeps, ${funding} comes from discounting the note at its own borrowing rate, ${spread}
above the risk-free rate. The note is a loan from the investor to the bank, and the
investor carries the bank's credit risk. At the risk-free rate the same note is worth
${price_rf}: the coupon itself is only ${structuring} below fair.

**The investor is long correlation, the bank short.** Same coupon, same random numbers,
only the correlation moves:

![Note price against correlation](figures/price_vs_correlation.png)

At zero correlation the note is worth ${corr0}, at 0.95 it is worth ${corr95}. For two
stocks, `min(a, b) = (a + b)/2 - |a - b|/2`: the worst-of is the average minus half the
gap. A stock that runs ahead pays the investor nothing extra, a stock that falls behind
becomes the worst-of. Loosely correlated stocks give three separate chances to break the
barrier. That is why worst-of notes mix sectors, here an oil major, a bank and a plane maker: low
correlation makes the note cheaper, so the headline coupon can be higher. The project
note I started from had this sign the other way round.

**The investor is short volatility.** One more vol point on all three stocks costs the
investor ${vega_total} per 100, through the put he sold and the coupons, which become
less likely. Greeks are the investor's, the bank holds the opposite:

${greeks_table}
Correlation: ${corr_sens} per 100 for one more point on every pair.

Gamma cannot be told apart from zero at this path count. The payoff is made of digitals
and a barrier, and bumping a payoff that jumps is noisy.

> [!IMPORTANT]
> ${coupon_pa} a year is more than retail notes on similar baskets pay. Here the
> volatility is realised, flat, with no skew, so the put the investor sold is probably
> too cheap. BNP's ${bnp_div} dividend yield pulls its forward down. The autocall barrier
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
  fair coupon is ${fair_rf_pa} a year.
- Antithetic draws cut the variance by x${var_ratio}. The error bar is computed on the
  pairs, since a draw and its mirror are one sample, not two.

Inputs, from `scripts/fetch_market.py`:

${inputs_table}
The correlation window is 5 years, the life of the note, fixed before any price was
computed. One year is not enough: in 2026 TotalEnergies moved against the other two.

| Year | ${corr_year_header} |
|---|---|---|---|
${corr_year_rows}
## How it is checked

![Monte Carlo price and its 95% band as paths are added](figures/convergence.png)

${n_tests} tests, each a property the pricer has to satisfy, not a stored output:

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

note = Phoenix.periodic(5, 4, coupon=${coupon_raw})
r = price(note, Market.from_json("data/market.json"))
r.price, r.ci95, r.legs
```

---

Author: Georges Al Haddad
