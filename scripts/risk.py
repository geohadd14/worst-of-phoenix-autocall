import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from common import FIGURES, MC, load, market, note, save
from phoenix.greeks import Bumper, greeks
from phoenix.market import uniform_corr
from phoenix.pricer import price

BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#1f1f1f", "#6b6b6b", "#e6e6e6"


def style(ax, title, xlabel, ylabel):
    ax.set_title(title, loc="left", fontsize=11, color=INK)
    ax.set_xlabel(xlabel, color=MUTED)
    ax.set_ylabel(ylabel, color=MUTED)
    ax.grid(color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED)


def decomposition(product, mkt) -> tuple[dict, str]:
    with_call = price(product, mkt, **MC)
    no_call = price(product.with_(autocall_barrier=np.inf), mkt, **MC)
    rows = [("Redemption of 100 (zero-coupon, paid at call or maturity)", "redemption"),
            ("Conditional coupons (digitals, with memory)", "coupons"),
            ("Short down-and-in put (loss below 60%)", "put")]
    table = "| Leg | With autocall | Without autocall |\n|---|---|---|\n"
    for label, key in rows:
        table += f"| {label} | {with_call.legs[key]:.2f} | {no_call.legs[key]:.2f} |\n"
    table += f"| **Note price** | **{with_call.price:.2f}** | **{no_call.price:.2f}** |\n"
    data = {"with_call": with_call.legs | {"price": with_call.price},
            "no_call": no_call.legs | {"price": no_call.price}}
    return data, table


def greek_table(product, mkt) -> tuple[dict, str]:
    g = greeks(product, mkt, **MC)
    table = ("| Underlying | Delta (per +1% spot) | Gamma (per 1% spot, squared) | Vega (per +1 vol point) |\n"
             "|---|---|---|---|\n")
    data = {"names": list(mkt.names), "delta": [], "gamma": [], "vega": []}
    for i, name in enumerate(mkt.names):
        d, gm, v = g["delta"][i], g["gamma"][i], g["vega"][i]
        table += f"| {name} | {d.value:+.3f} ({d.se:.3f}) | {gm.value:+.4f} ({gm.se:.4f}) | {v.value:+.3f} ({v.se:.3f}) |\n"
        for key, x in (("delta", d), ("gamma", gm), ("vega", v)):
            data[key].append([x.value, x.se])
    c = g["corr"]
    table += f"\nCorrelation sensitivity, all pairs +1 point: {c.value:+.3f} ({c.se:.3f}) per 100 of notional.\n"
    table += "Standard errors in brackets. Greeks are the investor's (long the note); the issuing desk holds the opposite sign.\n"
    data["corr"] = [c.value, c.se]
    return data, table


def correlation_curve(product, mkt) -> dict:
    b = Bumper(product, mkt, MC["n_paths"], MC["seed"])
    rhos = np.round(np.arange(0.0, 0.951, 0.05), 2)
    prices, ses = [], []
    for rho in rhos:
        s = b.samples(mkt.with_(corr=uniform_corr(mkt.n_assets, rho)))
        prices.append(s.mean())
        ses.append(s.std(ddof=1) / np.sqrt(len(s)))
    off = mkt.corr[~np.eye(mkt.n_assets, dtype=bool)]
    market_price = b.samples(mkt).mean()

    fig, ax = plt.subplots(figsize=(7, 4), dpi=150)
    p, se = np.array(prices), np.array(ses)
    ax.fill_between(rhos, p - 1.96 * se, p + 1.96 * se, color=BLUE, alpha=0.15, linewidth=0)
    ax.plot(rhos, p, color=BLUE, linewidth=2)
    ax.axhline(100, color=MUTED, linewidth=1, linestyle="--")
    ax.plot([off.mean()], [market_price], "o", color=ORANGE, markersize=8, markeredgecolor="white", markeredgewidth=2)
    ax.annotate(f"market matrix (avg {off.mean():.2f}): {market_price:.1f}", (off.mean(), market_price),
                xytext=(10, -18), textcoords="offset points", color=INK, fontsize=9)
    ax.annotate("issue price 100", (0.0, 100), xytext=(2, 4), textcoords="offset points", color=MUTED, fontsize=9)
    style(ax, "Note price vs correlation (same coupon, same random numbers)",
          "uniform pairwise correlation", "price per 100 of notional")
    fig.tight_layout()
    fig.savefig(FIGURES / "price_vs_correlation.png")
    plt.close(fig)
    return {"rho": rhos.tolist(), "price": prices, "se": ses, "market_avg_corr": float(off.mean())}


def spot_curve(product, mkt) -> dict:
    b = Bumper(product, mkt, MC["n_paths"], MC["seed"])
    levels = np.round(np.arange(0.5, 1.301, 0.05), 2)
    name = mkt.names[int(np.argmax(mkt.vol))]
    i = int(np.argmax(mkt.vol))
    prices = [b.spot(i, lvl - 1.0).mean() for lvl in levels]
    fig, ax = plt.subplots(figsize=(7, 4), dpi=150)
    ax.plot(100 * levels, prices, color=BLUE, linewidth=2)
    ax.axvline(60, color=MUTED, linewidth=1, linestyle="--")
    ax.annotate("protection barrier 60%", (60, min(prices)), xytext=(4, 0), textcoords="offset points",
                color=MUTED, fontsize=9)
    style(ax, f"Note price today vs {name} level, others unchanged",
          f"{name} level, % of initial fixing", "price per 100 of notional")
    fig.tight_layout()
    fig.savefig(FIGURES / "price_vs_spot.png")
    plt.close(fig)
    return {"name": name, "level": levels.tolist(), "price": prices}


def convergence(product, mkt) -> dict:
    ns = [2_000, 5_000, 10_000, 20_000, 50_000, 100_000, 200_000, 400_000]
    out = {"n": ns, "plain": [], "antithetic": []}
    for anti in (False, True):
        for n in ns:
            r = price(product, mkt, n_paths=n, seed=MC["seed"] + 1, antithetic=anti)
            out["antithetic" if anti else "plain"].append([r.price, r.se])
    fig, ax = plt.subplots(figsize=(7, 4), dpi=150)
    for key, color, label in (("plain", ORANGE, "plain"), ("antithetic", BLUE, "antithetic")):
        p, se = np.array(out[key]).T
        ax.fill_between(ns, p - 1.96 * se, p + 1.96 * se, color=color, alpha=0.15, linewidth=0)
        ax.plot(ns, p, color=color, linewidth=2, marker="o", markersize=4, label=label)
    ax.set_xscale("log")
    ax.legend(frameon=False, labelcolor=INK)
    style(ax, "Monte Carlo estimate and 95% confidence band", "number of paths (log scale)",
          "price per 100 of notional")
    fig.tight_layout()
    fig.savefig(FIGURES / "convergence.png")
    plt.close(fig)
    return out


def main() -> None:
    FIGURES.mkdir(exist_ok=True)
    product, mkt = note(), market()
    d, t = decomposition(product, mkt)
    save("decomposition", d, t)
    print(t)
    g, t = greek_table(product, mkt)
    save("greeks", g, t)
    print(t)
    curves = {"correlation": correlation_curve(product, mkt), "spot": spot_curve(product, mkt),
              "convergence": convergence(product, mkt)}
    c = curves["correlation"]
    t = (f"Price at uniform correlation 0: {c['price'][0]:.2f}; at 0.5: {c['price'][10]:.2f}; "
         f"at 0.95: {c['price'][-1]:.2f}.\n")
    save("curves", curves, t)
    print(t)


if __name__ == "__main__":
    main()
