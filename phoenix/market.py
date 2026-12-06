import json
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class Market:
    vol: np.ndarray
    div: np.ndarray
    corr: np.ndarray
    rate: float
    spread: float = 0.0
    spot: np.ndarray | None = None
    names: tuple[str, ...] = ()

    def __post_init__(self):
        object.__setattr__(self, "vol", np.atleast_1d(np.asarray(self.vol, float)))
        object.__setattr__(self, "div", np.atleast_1d(np.asarray(self.div, float)))
        object.__setattr__(self, "corr", np.atleast_2d(np.asarray(self.corr, float)))
        spot = np.ones_like(self.vol) if self.spot is None else np.atleast_1d(np.asarray(self.spot, float))
        object.__setattr__(self, "spot", spot)

    @property
    def n_assets(self) -> int:
        return len(self.vol)

    def with_(self, **changes) -> "Market":
        return replace(self, **changes)

    def discount(self, t: np.ndarray) -> np.ndarray:
        return np.exp(-(self.rate + self.spread) * np.asarray(t))

    @classmethod
    def from_json(cls, path: str | Path, spread: float | None = None) -> "Market":
        d = json.loads(Path(path).read_text())
        return cls(
            vol=d["vol"],
            div=d["div_yield"],
            corr=d["corr"],
            rate=d["rate"],
            spread=d["issuer_spread"] if spread is None else spread,
            names=tuple(d["names"]),
        )


def uniform_corr(n: int, rho: float) -> np.ndarray:
    return np.full((n, n), rho) + (1 - rho) * np.eye(n)
