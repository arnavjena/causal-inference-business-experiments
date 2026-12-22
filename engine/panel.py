"""A separate, simulated shop rollout. The real Criteo file has no timeline."""

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf


def simulate():
    rng = np.random.default_rng(84)
    rows = []
    for shop in range(80):
        rollout = int(shop < 40)
        base = rng.normal(120 + 10 * rollout, 12)
        for week in range(-6, 6):
            post = int(week >= 0)
            sales = (
                base + 1.5 * week + post * 12 + 5 * rollout * post + rng.normal(0, 4)
            )
            rows.append(
                [
                    shop,
                    week,
                    rollout,
                    post,
                    round(sales, 2),
                    round(sales + rollout * week * 2, 2),
                ]
            )
    return pd.DataFrame(
        rows, columns=["shop", "week", "rollout", "post", "parallel", "drifting"]
    )


def contrast(df, outcome, period):
    # Cross-shop variation identifies the rollout effect after absorbing week shocks.
    term = "rollout:" + period
    fit = smf.ols(f"{outcome} ~ C(shop) + C(week) + {term}", data=df).fit(
        cov_type="cluster", cov_kwds={"groups": df.shop}, use_t=True
    )
    low, high = fit.conf_int().loc[term]
    return float(fit.params[term]), float(low), float(high)


def analyse(df):
    results = []
    for name in ["parallel", "drifting"]:
        mean = df.groupby(["rollout", "post"])[name].mean()
        pre = df[df.week < 0].copy()
        pre["late"] = (pre.week >= -3).astype(int)
        effect, low, high = contrast(df, name, "post")
        placebo, pl, ph = contrast(pre, name, "late")
        results.append(
            {
                "scenario": name,
                "true_effect": 5,
                "before_after": mean[1, 1] - mean[1, 0],
                "did": effect,
                "low": low,
                "high": high,
                "placebo": placebo,
                "placebo_low": pl,
                "placebo_high": ph,
            }
        )
    return results


if __name__ == "__main__":
    simulate().to_csv("data/simulated_shops.csv", index=False)
