"""Recompute all decision tables from the small published aggregates."""

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm
from statsmodels.stats.proportion import (
    confint_proportions_2indep,
    power_proportions_2indep,
    proportions_ztest,
)

from . import panel


def compare(n1, y1, n0, y0):
    """Group 1 minus group 0. Suitable for large independent groups."""
    if not all(
        isinstance(n, (int, np.integer))
        and n > 0
        and isinstance(y, (int, np.integer))
        and 0 <= y <= n
        for n, y in [(n1, y1), (n0, y0)]
    ):
        raise ValueError("Expected positive integer group sizes and valid event counts")
    if min(y1, y0, n1 - y1, n0 - y0) < 5:
        raise ValueError("Too few events or non-events for this normal test")
    p1, p0 = y1 / n1, y0 / n0
    low, high = confint_proportions_2indep(
        y1, n1, y0, n0, method="newcomb", compare="diff"
    )
    z, p = proportions_ztest([y1, y0], [n1, n0])
    return {
        "n1": int(n1),
        "events1": int(y1),
        "n0": int(n0),
        "events0": int(y0),
        "rate1": p1,
        "rate0": p0,
        "difference": p1 - p0,
        "relative": p1 / p0 - 1,
        "low": low,
        "high": high,
        "z": z,
        "p": p if p > 0 else None,
        "log10_p": (np.log(2) + norm.logsf(abs(z))) / np.log(10),
    }


def estimate(df, group="treatment", outcome="conversion"):
    cells = []
    for flag in [1, 0]:
        g = df[df[group] == flag]
        cells.extend([g.users.sum(), g.users.dot(g[outcome])])
    return compare(*cells)


def design(baseline, extra, share=0.5, power=0.8):
    """A fixed-sample two-sided test. 'extra' is an absolute probability change."""
    if not (0 < baseline < baseline + extra < 1 and 0 < share < 1 and 0.05 < power < 1):
        raise ValueError("Check rates, allocation and power")
    ratio = (1 - share) / share

    def gap(n):
        return (
            power_proportions_2indep(
                extra, baseline, n, ratio=ratio, return_results=False
            )
            - power
        )

    n = math.ceil(brentq(gap, 1, 1e13))
    return {
        "baseline": baseline,
        "extra": extra,
        "share": share,
        "power": power,
        "assigned": n,
        "control": math.ceil(n * ratio),
    }


def score_summary(df, weight):
    """Mean weighted AIPW score with a paired, user-level normal interval."""
    n = df.users.sum()
    mean = df.total.dot(weight) / n
    var = max(0, (df.squares.dot(weight**2) - n * mean**2) / (n - 1))
    radius = norm.ppf(0.975) * np.sqrt(var / n)
    return {"gain": mean, "low": mean - radius, "high": mean + radius}


def policies(df):
    # Scale all values per eligible user, even when only a fraction is targeted.
    rows = []
    for k in range(1, 11):
        reach = df.loc[df.uplift <= k, "users"].sum() / df.users.sum()
        u = (df.uplift <= k).astype(float)
        r = (df.response <= k).astype(float)
        for label, weight in [
            ("uplift", u),
            ("response", r),
            ("random", u * 0 + reach),
            ("uplift_minus_response", u - r),
            ("uplift_minus_random", u - reach),
        ]:
            summary = score_summary(df, weight)
            if label in ["uplift", "response", "random"]:
                sub = df if label == "random" else df[weight == 1]
                raw = estimate(sub)["difference"] * reach
            else:
                raw = None
            rows.append(dict(percent=k * 10, policy=label, raw=raw, **summary))
    return rows


def report():
    counts = pd.read_csv("data/counts.csv")
    holdout = pd.read_csv("data/holdout.csv")
    result = {
        "conversion": estimate(counts),
        "visit": estimate(counts, outcome="visit"),
        "exposure": estimate(counts, group="exposure"),
        "holdout": estimate(holdout),
        "clipped": int(holdout.clipped.sum()),
        "max_smd": pd.read_csv("data/balance.csv").smd.abs().max(),
        "plans": [
            design(0.002, x / 100000, s) for x in (25, 50, 75, 100) for s in (0.5, 0.85)
        ],
        "targeting": policies(holdout),
        "simulation": panel.analyse(pd.read_csv("data/simulated_shops.csv")),
    }
    return result


def save(result):
    for key in ["plans", "targeting", "simulation"]:
        pd.DataFrame(result[key]).round(12).to_csv(f"reports/{key}.csv", index=False)

    def rounded(x):
        if isinstance(x, dict):
            return {k: rounded(v) for k, v in x.items()}
        if isinstance(x, list):
            return [rounded(v) for v in x]
        return float(f"{x:.11g}") if isinstance(x, float) else x

    Path("reports/results.json").write_text(
        json.dumps(rounded(result), indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    save(report())
