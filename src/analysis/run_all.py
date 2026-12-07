import json
import subprocess
import sys
from string import Template

import price_note
import risk
import sensitivity
from common import ROOT, load, pct


def eur(x: float, digits: int = 2, sign: bool = False) -> str:
    s = "-" if x < 0 else ("+" if sign else "")
    return f"{s}\u20ac{abs(x):.{digits}f}"


def greeks_table(g: dict) -> str:
    rows = "| Stock | Delta, per +1% move | Vega, per +1 vol point |\n|---|---|---|\n"
    for name, (d, d_se), (v, v_se) in zip(g["names"], g["delta"], g["vega"]):
        rows += f"| {name} | {eur(d, 3, True)} (+/- {d_se:.3f}) | {eur(v, 3, True)} (+/- {v_se:.3f}) |\n"
    return rows


def inputs_table(m: dict) -> str:
    rows = "| | " + " | ".join(m["names"]) + " |\n|---|" + "---|" * len(m["names"]) + "\n"
    rows += "| Volatility, realised | " + " | ".join(pct(v, 1) for v in m["vol"]) + " |\n"
    rows += "| Dividend yield, last 12 months | " + " | ".join(pct(q, 1) for q in m["div_yield"]) + " |\n"
    for name, row in zip(m["names"], m["corr"]):
        rows += f"| Correlation with {name} | " + " | ".join(f"{c:.2f}" for c in row) + " |\n"
    rows += (f"\nPrices {m['window']}. Risk-free rate {pct(m['rate'])}, {m['rate_source']}. "
             f"Issuer spread {pct(m['issuer_spread'])}, {m['issuer_spread_source']}.\n")
    return rows


def count_tests() -> int:
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q"], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout
    return sum(1 for line in out.splitlines() if "::" in line)


def values() -> dict:
    p, d, g, c = load("price"), load("decomposition"), load("greeks"), load("curves")["correlation"]
    m = json.loads((ROOT / "data" / "market.json").read_text())
    w, nc = d["with_call"], d["no_call"]
    n = len(m["names"])
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    return {
        "asof": m["asof"],
        "coupon_q": pct(p["offered_coupon"]), "coupon_pa": pct(4 * p["offered_coupon"], 1),
        "coupon_raw": f"{p['offered_coupon']:.4f}", "fair_rf_pa": pct(4 * p["fair_coupon_risk_free"], 1),
        "price": eur(w['price']), "price_nc": eur(nc['price']), "price_rf": eur(p["price_risk_free"]),
        "zc": eur(w['redemption']), "cpn": eur(w['coupons']), "put": eur(w['put']),
        "zc_nc": eur(nc['redemption']), "cpn_nc": eur(nc['coupons']), "put_nc": eur(nc['put']),
        "call_value": eur(nc["price"] - w["price"]),
        "margin": eur(p["margin_total"]), "funding": eur(p["funding_part"]),
        "structuring": eur(p["margin_total"] - p["funding_part"]), "spread": pct(p["spread"]),
        "p_loss": pct(p["p_capital_loss"], 1), "avg_loss": f"{p['mean_loss_given_loss']:.0f}",
        "p_call": pct(p["p_called_early"], 1), "life": f"{p['expected_life_years']:.1f}",
        "var_ratio": f"{p['variance_ratio_antithetic']:.2f}",
        "corr0": eur(c["price"][0]), "corr95": eur(c["price"][-1]),
        "corr_sens": eur(g["corr"][0], 3, True), "vega_total": eur(-sum(v for v, _ in g["vega"])),
        "vol_range": f"{100 * min(m['vol']):.0f}-{100 * max(m['vol']):.0f}%",
        "bnp_div": pct(m["div_yield"][m["names"].index("BNP Paribas")], 1),
        "greeks_table": greeks_table(g), "inputs_table": inputs_table(m),
        "corr_year_header": " | ".join(f"{m['names'][i]} / {m['names'][j]}" for i, j in pairs),
        "corr_year_rows": "".join(f"| {y} | " + " | ".join(f"{cy[i][j]:.2f}" for i, j in pairs) + " |\n"
                                  for y, cy in m["corr_by_year"].items()),
        "n_tests": str(count_tests()),
        "sens": (ROOT / "results" / "sensitivity.md").read_text(),
        "typical_pa": pct(load("sensitivity")["typical"], 1),
    }


def main() -> None:
    price_note.main()
    risk.main()
    sensitivity.main()
    template = Template((ROOT / "docs" / "README.template.md").read_text())
    v = values()
    (ROOT / "README.md").write_text(template.substitute(v))
    (ROOT / "results" / "inputs.md").write_text(
        "# Market inputs\n\n" + v["inputs_table"] + "\nCorrelation by calendar year:\n\n| Year | "
        + v["corr_year_header"] + " |\n|---|---|---|---|\n" + v["corr_year_rows"])
    print("README written")


if __name__ == "__main__":
    main()
