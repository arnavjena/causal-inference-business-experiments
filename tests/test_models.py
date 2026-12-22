import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


def test_graph():
    pytest.importorskip("dowhy")
    from engine.identify import identify

    checks = identify()
    assert checks == json.loads(Path("reports/graph.json").read_text())
    assert checks["treatment"]["backdoor_identified"]
    assert not checks["exposure"]["backdoor_identified"]


def test_holdout_pipeline():
    pytest.importorskip("econml")
    from engine.target import FEATURES, evaluate, fit

    rng = np.random.default_rng(0)
    x = pd.DataFrame(rng.normal(size=(40000, 12)), columns=FEATURES)
    x["treatment"] = rng.binomial(1, 0.5, len(x))
    x["conversion"] = rng.binomial(1, 0.1 + 0.1 * x.treatment * (x.f1 > 0))
    models = fit(x.iloc[:30000])
    test = x.iloc[30000:].reset_index(drop=True)
    grouped = evaluate(*models, test)
    assert grouped.users.sum() == len(test)
    assert grouped.groupby("uplift").users.sum().eq(1000).all()
    assert (grouped.total.sum() / len(test)) == pytest.approx(0.05, abs=0.025)
    # Changing the held-out outcome cannot affect bucket membership.
    flipped = evaluate(*models, test.assign(conversion=1 - test.conversion))
    for col in ["uplift", "response"]:
        pd.testing.assert_series_equal(
            grouped.groupby([col, "treatment"]).users.sum(),
            flipped.groupby([col, "treatment"]).users.sum(),
        )
