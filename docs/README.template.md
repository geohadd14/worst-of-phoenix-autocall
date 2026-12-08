# Worst-of Phoenix autocall

I priced a 5-year worst-of Phoenix autocall on TotalEnergies, BNP Paribas and Airbus with
Monte Carlo, split it into the pieces a structurer would quote, and worked out how much
the bank keeps on every €100 sold.

The short answer: the bank can pay ${coupon_pa} a year and still keep ${margin} on every
€100, because the investor has a ${p_loss} chance of losing capital, €${avg_loss} on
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

Market data from ${asof}, coupon set so the bank keeps €2 on every €100.

**The coupon pays for a big risk.** ${coupon_q} a quarter, ${coupon_pa} a year. The note
is called early in ${p_call} of the paths and lasts ${life} years on average, but in
${p_loss} of them it ends below 60% and the investor loses €${avg_loss} on average.

**The note is a bond, a set of digitals, and a put the investor sold.** Each piece stops
when the note is called, so I price all three on the same paths and they add up:

| Piece | With the autocall | Without it |
|---|---|---|
| Zero-coupon bond: €100 back at the call date or after 5 years | ${zc} | ${zc_nc} |
| Coupons: one digital option per quarter, with memory | ${cpn} | ${cpn_nc} |
| European down-and-in put sold by the investor: the loss below 60% at maturity | ${put} | ${put_nc} |
| **The note** | **${price}** | **${price_nc}** |

The autocall alone is worth ${call_value} to the bank. It stops the note when all three
stocks are up, just when the investor was about to collect years of easy coupons. The bad
paths never get called.

**Most of the bank's margin comes from funding.** Out of ${margin}, ${funding} comes from
discounting the note at the bank's own borrowing rate, ${spread} above the risk-free
rate: buying the note is lending to the bank. The coupon itself is only ${structuring}
below fair.

**The investor wants the stocks to move together.** Same coupon, same random numbers,
only the correlation changes:

![Note price against correlation](figures/price_vs_correlation.png)

At zero correlation the note is worth ${corr0}, at 0.95 it is worth ${corr95}. A stock
that runs ahead gives the investor nothing more, a stock that falls behind becomes the
worst one, so three loosely correlated stocks are three chances to break the barrier.
The investor is long correlation, the bank short. That is why these notes mix sectors:
lower correlation makes the note cheaper, so the bank can show a bigger coupon.

**The investor is short volatility.** One more vol point on all three stocks costs him
${vega_total} per €100: the put he sold gets more expensive and the coupons less likely.

${greeks_table}
**${coupon_pa} is my terms, not a market quote.** Banks show 10-14% on notes like this.
No input is wrong: mine are riskier, with three loosely correlated stocks, BNP's
${bnp_div} dividend, ${vol_range} historical vols and a 60% barrier. With more typical terms the
same pricer gives ${typical_pa}:

${sens}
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
  lending to the bank at ${spread} over the risk-free rate (my assumption, not market data).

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
- ${n_tests} tests check each piece against its Black-Scholes closed form, the worst-of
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
