import numpy as np

from phoenix.market import Market


def normals(n_paths: int, n_steps: int, n_assets: int, seed: int, antithetic: bool = True) -> np.ndarray:
    rng = np.random.default_rng(seed)
    if not antithetic:
        return rng.standard_normal((n_paths, n_steps, n_assets))
    half = rng.standard_normal((n_paths // 2, n_steps, n_assets))
    return np.concatenate([half, -half])


def factor(corr: np.ndarray) -> np.ndarray:
    try:
        return np.linalg.cholesky(corr)
    except np.linalg.LinAlgError:
        # semi-definite (e.g. correlation 1): Sigma = V Lambda V^T, A = V Lambda^(1/2)
        lam, v = np.linalg.eigh(corr)
        if lam.min() < -1e-10:
            raise ValueError("correlation matrix is not positive semi-definite")
        return v * np.sqrt(np.clip(lam, 0.0, None))


def simulate(market: Market, times: np.ndarray, w: np.ndarray) -> np.ndarray:
    dt = np.diff(np.concatenate([[0.0], times]))[None, :, None]
    z = w @ factor(market.corr).T
    vol = market.vol[None, None, :]
    drift = (market.rate - market.div[None, None, :] - 0.5 * vol**2) * dt
    log_perf = np.cumsum(drift + vol * np.sqrt(dt) * z, axis=1)
    return market.spot[None, None, :] * np.exp(log_perf)
