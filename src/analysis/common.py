import json
from pathlib import Path

from phoenix.market import Market
from phoenix.product import Phoenix

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"
MC = {"n_paths": 400_000, "seed": 2026}
MARGIN = 2.0
COUPON_TICK = 0.0005


def market(spread: float | None = None) -> Market:
    return Market.from_json(ROOT / "data" / "market.json", spread=spread)


def template() -> Phoenix:
    return Phoenix.periodic(5, 4, coupon=0.0, autocall_barrier=1.0, coupon_barrier=0.7,
                            protection_barrier=0.6, put_strike=1.0, memory=True)


def note() -> Phoenix:
    return template().with_(coupon=load("price")["offered_coupon"])


def save(name: str, data: dict, table: str) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n")
    (RESULTS / f"{name}.md").write_text(table)


def load(name: str) -> dict:
    return json.loads((RESULTS / f"{name}.json").read_text())


def pct(x: float, d: int = 2) -> str:
    return f"{100 * x:.{d}f}%"
