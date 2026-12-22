import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from statsmodels.stats.proportion import power_proportions_2indep

from engine import analysis as a
from engine import panel


def test_criteo_counts():
    df = pd.read_csv("data/counts.csv")
    assert df.users.sum() == 13979592
    assert df.loc[df.treatment == 0, "exposure"].sum() == 0
    out = a.estimate(df)
    assert (out["n1"], out["events1"], out["n0"], out["events0"]) == (
        11882655,
        36711,
        2096937,
        4063,
    )
    assert 0 < out["low"] < out["difference"] < out["high"]
    assert out["difference"] * 1e5 == pytest.approx(115.187305, abs=0.00001)
    assert out["p"] < 0.001


def test_exposure_is_different():
    counts = pd.read_csv("data/counts.csv")
    assert (
        a.estimate(counts, "exposure")["difference"]
        > 40 * a.estimate(counts)["difference"]
    )


def test_null_and_swap():
    out = a.compare(1000, 100, 2000, 200)
    assert out["p"] == 1 and out["low"] < 0 < out["high"]
    x, y = a.compare(500, 100, 1000, 90), a.compare(1000, 90, 500, 100)
    assert x["low"] == pytest.approx(-y["high"])
    assert x["p"] == pytest.approx(y["p"])


@pytest.mark.parametrize("bad", [(10, 11), (100, 1), (0, 0), (100, -1), (100, 10.5)])
def test_invalid_arms(bad):
    with pytest.raises(ValueError):
        a.compare(*bad, 1000, 66)


def test_power():
    plan = a.design(0.002, 0.0005)
    assert (
        power_proportions_2indep(0.0005, 0.002, plan["assigned"], return_results=False)
        >= 0.8
    )
    assert plan["assigned"] == plan["control"]
    assert a.design(0.002, 0.00025)["assigned"] > plan["assigned"]
    with pytest.raises(ValueError):
        a.design(0.9, 0.2)


def test_paired_variance_uses_people():
    values = np.array([1.0, 2.0, -3.0, 4.0])
    g = pd.DataFrame({"users": [2, 2], "total": [3.0, 1.0], "squares": [5.0, 25.0]})
    out = a.score_summary(g, np.array([1.0, -1.0]))
    v = values * np.array([1, 1, -1, -1])
    assert out["gain"] == v.mean()
    assert out["high"] == pytest.approx(v.mean() + 1.959964 * v.std(ddof=1) / 2)


def test_policy_support():
    df = pd.read_csv("data/holdout.csv")
    assert df.users.sum() == 6989794
    assert (df.squares * df.users >= df.total**2 - 1e-7).all()
    for k in range(1, 11):
        assert df[df.uplift <= k].users.sum() == df[df.response <= k].users.sum()
    rows = a.policies(df)
    assert len(rows) == 50
    assert all(r["low"] <= r["gain"] <= r["high"] for r in rows)
    assert len({r["gain"] for r in rows[-5:-2]}) == 1
    assert rows[-2]["low"] == rows[-2]["high"] == 0
    assert rows[8]["gain"] == pytest.approx(rows[5]["gain"] - rows[6]["gain"])


def test_parallel_trend_failure():
    data = pd.read_csv("data/simulated_shops.csv")
    pd.testing.assert_frame_equal(data, panel.simulate())
    good, bad = panel.analyse(data)
    assert good["low"] < 5 < good["high"]
    assert good["placebo_low"] < 0 < good["placebo_high"]
    assert bad["placebo_low"] > 0 and bad["low"] > 5


def test_saved_outputs():
    actual = a.report()
    expected = json.loads(Path("reports/results.json").read_text())
    for key in [
        "conversion",
        "visit",
        "exposure",
        "holdout",
        "plans",
        "simulation",
        "targeting",
    ]:
        left, right = [
            pd.DataFrame(x if isinstance(x, list) else [x])
            for x in (actual[key], expected[key])
        ]
        pd.testing.assert_frame_equal(left, right, rtol=1e-8, atol=1e-12)
    html = Path("docs/index.html").read_text(encoding="utf8")
    assert (
        "__EVIDENCE__" not in html
        and json.dumps(expected, separators=(",", ":")) in html
    )
