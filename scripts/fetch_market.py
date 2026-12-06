import argparse
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
TICKERS = {"TotalEnergies": "TTE.PA", "BNP Paribas": "BNP.PA", "Airbus": "AIR.PA"}
ECB_5Y = ("https://data-api.ecb.europa.eu/service/data/YC/"
          "B.U2.EUR.4F.G_N_A.SV_C_YM.SR_5Y?format=csvdata&endPeriod={asof}&lastNObservations=1")
ISSUER_SPREAD = 0.008


def closes(asof: pd.Timestamp, years: int) -> pd.DataFrame:
    start = asof - pd.DateOffset(years=years)
    raw = yf.download(list(TICKERS.values()), start=start, end=asof + pd.Timedelta(days=1),
                      auto_adjust=False, progress=False)["Close"]
    return raw[list(TICKERS.values())].dropna()


def trailing_dividend_yield(ticker: str, asof: pd.Timestamp, close: float) -> float:
    div = yf.Ticker(ticker).dividends
    div.index = div.index.tz_localize(None)
    return float(div[(div.index > asof - pd.DateOffset(years=1)) & (div.index <= asof)].sum() / close)


def ecb_5y_rate(asof: pd.Timestamp) -> tuple[float, str]:
    text = requests.get(ECB_5Y.format(asof=asof.date()), timeout=30).text
    row = pd.read_csv(io.StringIO(text)).iloc[-1]
    return float(row["OBS_VALUE"]) / 100, str(row["TIME_PERIOD"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--asof", default="2026-12-04")
    ap.add_argument("--years", type=int, default=5)
    args = ap.parse_args()
    asof = pd.Timestamp(args.asof)

    px = closes(asof, args.years)
    px.to_csv(ROOT / "data" / "prices.csv")
    rets = np.log(px).diff().dropna()
    rate, rate_date = ecb_5y_rate(asof)
    names = list(TICKERS)
    market = {
        "asof": str(px.index[-1].date()),
        "window": f"{px.index[0].date()} to {px.index[-1].date()}, {len(rets)} daily returns",
        "names": names,
        "tickers": list(TICKERS.values()),
        "spot": [round(float(x), 4) for x in px.iloc[-1]],
        "vol": [round(float(x), 4) for x in rets.std() * np.sqrt(252)],
        "div_yield": [round(trailing_dividend_yield(t, asof, float(px[t].iloc[-1])), 4) for t in TICKERS.values()],
        "corr": np.round(rets.corr().to_numpy(), 4).tolist(),
        "corr_by_year": {str(y): np.round(g.corr().to_numpy(), 2).tolist() for y, g in rets.groupby(rets.index.year) if len(g) >= 100},
        "rate": round(rate, 5),
        "rate_source": f"ECB AAA euro area 5y spot rate (continuous), {rate_date}",
        "issuer_spread": ISSUER_SPREAD,
        "issuer_spread_source": "assumption: order of a 5y senior spread for a large French bank, not market data",
        "vol_source": "realised vol of daily log returns, annualised with 252 days; stands in for implied vol",
    }
    (ROOT / "data" / "market.json").write_text(json.dumps(market, indent=2) + "\n")
    print(json.dumps(market, indent=2))


if __name__ == "__main__":
    main()
