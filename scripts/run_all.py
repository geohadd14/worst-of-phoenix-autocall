import json
import subprocess
import sys
from string import Template

import price_note
import risk
from common import ROOT, load, pct


def greeks_table(g: dict) -> str:
    rows = "| Stock | Delta, per +1% | Vega, per +1 vol point |\n|---|---|---|\n"
    for name, (d, d_se), (v, v_se) in zip(g["names"], g["delta"], g["vega"]):
        rows += f"| {name} | {d:+.3f} (+/- {d_se:.3f}) | {v:+.3f} (+/- {v_se:.3f}) |\n"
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
        "price": f"{w['price']:.2f}", "price_nc": f"{nc['price']:.2f}", "price_rf": f"{p['price_risk_free']:.2f}",
        "zc": f"{w['redemption']:.2f}", "cpn": f"{w['coupons']:.2f}", "put": f"{w['put']:.2f}",
        "zc_nc": f"{nc['redemption']:.2f}", "cpn_nc": f"{nc['coupons']:.2f}", "put_nc": f"{nc['put']:.2f}",
        "call_value": f"{nc['price'] - w['price']:.2f}",
        "margin": f"{p['margin_total']:.2f}", "funding": f"{p['funding_part']:.2f}",
        "structuring": f"{p['margin_total'] - p['funding_part']:.2f}", "spread": pct(p["spread"]),
        "p_loss": pct(p["p_capital_loss"], 1), "avg_loss": f"{p['mean_loss_given_loss']:.0f}",
        "p_call": pct(p["p_called_early"], 1), "life": f"{p['expected_life_years']:.1f}",
        "var_ratio": f"{p['variance_ratio_antithetic']:.2f}",
        "corr0": f"{c['price'][0]:.2f}", "corr95": f"{c['price'][-1]:.2f}",
        "corr_sens": f"{g['corr'][0]:+.3f}", "vega_total": f"{-sum(v for v, _ in g['vega']):.2f}",
        "bnp_div": pct(m["div_yield"][m["names"].index("BNP Paribas")], 1),
        "greeks_table": greeks_table(g), "inputs_table": inputs_table(m),
        "corr_year_header": " | ".join(f"{m['names'][i]} / {m['names'][j]}" for i, j in pairs),
        "corr_year_rows": "".join(f"| {y} | " + " | ".join(f"{cy[i][j]:.2f}" for i, j in pairs) + " |\n"
                                  for y, cy in m["corr_by_year"].items()),
        "n_tests": str(count_tests()),
    }


def main() -> None:
    price_note.main()
    risk.main()
    template = Template((ROOT / "docs" / "README.template.md").read_text())
    (ROOT / "README.md").write_text(template.substitute(values()))
    print("README written")


if __name__ == "__main__":
    main()
