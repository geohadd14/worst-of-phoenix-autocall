import json
import re

import price_note
import risk
from common import ROOT, RESULTS, load, pct


def inputs_table() -> str:
    m = json.loads((ROOT / "data" / "market.json").read_text())
    rows = "| | " + " | ".join(m["names"]) + " |\n|---|" + "---|" * len(m["names"]) + "\n"
    rows += "| Spot at snapshot (EUR) | " + " | ".join(f"{s:.2f}" for s in m["spot"]) + " |\n"
    rows += "| Volatility (realised, annualised) | " + " | ".join(pct(v, 1) for v in m["vol"]) + " |\n"
    rows += "| Dividend yield (trailing 12 months) | " + " | ".join(pct(q, 1) for q in m["div_yield"]) + " |\n"
    for name, row in zip(m["names"], m["corr"]):
        rows += f"| Correlation with {name} | " + " | ".join(f"{c:.2f}" for c in row) + " |\n"
    pairs = [(i, j) for i in range(len(m["names"])) for j in range(i + 1, len(m["names"]))]
    rows += "\n| Year | " + " | ".join(f"{m['names'][i]} / {m['names'][j]}" for i, j in pairs) + " |\n"
    rows += "|---|" + "---|" * len(pairs) + "\n"
    for year, c in m["corr_by_year"].items():
        rows += f"| {year} | " + " | ".join(f"{c[i][j]:.2f}" for i, j in pairs) + " |\n"
    rows += (f"\nSnapshot {m['asof']}, window {m['window']}. Rate {pct(m['rate'])} ({m['rate_source']}). "
             f"Issuer spread {pct(m['issuer_spread'])} ({m['issuer_spread_source']}).\n")
    return rows


def headline() -> str:
    p, d, g, c = load("price"), load("decomposition"), load("greeks"), load("curves")["correlation"]
    call_value = d["no_call"]["price"] - d["with_call"]["price"]
    vegas = sum(v for v, _ in g["vega"])
    return (
        f"- Offered coupon {pct(p['offered_coupon'])} per quarter ({pct(4 * p['offered_coupon'])} a year); "
        f"model price {p['price_issuer']:.2f} (95% CI {p['ci95_issuer'][0]:.2f} to {p['ci95_issuer'][1]:.2f}), "
        f"so the issuer keeps {p['margin_total']:.2f} per 100, of which {p['funding_part']:.2f} comes from "
        f"discounting at its own funding rate.\n"
        f"- Probability that the investor loses capital at maturity: {pct(p['p_capital_loss'], 1)}; "
        f"average loss when it happens: {p['mean_loss_given_loss']:.1f} per 100. "
        f"Probability of early redemption: {pct(p['p_called_early'], 1)}; expected life "
        f"{p['expected_life_years']:.2f} years.\n"
        f"- The autocall is worth {call_value:.2f} per 100 to the issuer: the same coupons without it would "
        f"price the note at {d['no_call']['price']:.2f}.\n"
        f"- Correlation: the note is worth {c['price'][0]:.2f} at zero correlation and {c['price'][-1]:.2f} at "
        f"0.95; {g['corr'][0]:+.3f} per correlation point. The investor is long correlation, the issuing desk short.\n"
        f"- Volatility: total vega {vegas:+.2f} per vol point on all three stocks. The investor is short vol, "
        f"the desk long vol.\n"
    )


def fill(text: str, key: str, body: str) -> str:
    pattern = re.compile(rf"(<!-- {key} -->\n).*?(<!-- /{key} -->)", re.S)
    if not pattern.search(text):
        raise KeyError(key)
    return pattern.sub(lambda m: m.group(1) + body + m.group(2), text)


def main() -> None:
    price_note.main()
    risk.main()
    readme = ROOT / "README.md"
    text = readme.read_text()
    blocks = {"headline": headline(), "inputs": inputs_table(),
              "price": (RESULTS / "price.md").read_text(),
              "decomposition": (RESULTS / "decomposition.md").read_text(),
              "greeks": (RESULTS / "greeks.md").read_text(),
              "curves": (RESULTS / "curves.md").read_text()}
    for key, body in blocks.items():
        text = fill(text, key, body)
    readme.write_text(text)
    print("README updated")


if __name__ == "__main__":
    main()
