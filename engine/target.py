"""Train on one random half and save only grouped counts for the other half."""

import duckdb
import numpy as np
import pandas as pd
from econml.metalearners import TLearner
from lightgbm import LGBMRegressor

from .prepare import FEATURES, N


def load_half(con, split):
    # DuckDB hash implementation is pinned in requirements-full.txt.
    cols = ", ".join(FEATURES)
    return con.execute(
        f"""
        SELECT {cols}, treatment, conversion
        FROM 'cache/users.parquet'
        WHERE hash(row_id, 2026) % 2 = ?
        ORDER BY row_id
        """,
        [split],
    ).df()


def deciles(score, tie):
    """Equal size, highest scores first. Random ties never use assignment or outcomes."""
    order = np.lexsort((tie, -score))
    bins = np.empty(len(order), dtype=np.int8)
    bins[order] = 1 + np.arange(len(order)) * 10 // len(order)
    return bins


def fit(train):
    # Binary log loss, continuous probability predictions for EconML.
    model = LGBMRegressor(
        objective="binary",
        n_estimators=70,
        learning_rate=0.07,
        num_leaves=12,
        min_child_samples=3000,
        reg_lambda=8,
        random_state=42,
        deterministic=True,
        force_col_wise=True,
        n_jobs=4,
        verbosity=-1,
    )
    learner = TLearner(models=model).fit(
        train.conversion.to_numpy(),
        train.treatment.to_numpy(),
        X=train[FEATURES].to_numpy(),
    )

    assignment = model.fit(train[FEATURES].to_numpy(), train.treatment.to_numpy())
    return learner, assignment


def evaluate(learner, assignment, test):
    x = test[FEATURES].to_numpy()
    p0, p1 = [model.booster_.predict(x, num_threads=4) for model in learner.models]
    if not all(((p >= 0) & (p <= 1)).all() for p in (p0, p1)):
        raise ValueError("Expected probabilities")
    np.testing.assert_allclose(learner.effect(x[:500]), (p1 - p0)[:500])
    tie = np.random.default_rng(2026).random(len(x))
    groups = pd.DataFrame(
        {
            "uplift": deciles(p1 - p0, tie),
            "response": deciles(p1, tie),
            "treatment": test.treatment,
            "conversion": test.conversion,
        }
    )
    # A second estimate allows for varying assignment probabilities in the release.
    raw = assignment.booster_.predict(x, num_threads=4)
    e = np.clip(raw, 0.02, 0.98)
    t, y = test.treatment.to_numpy(), test.conversion.to_numpy()
    score = p1 - p0 + t * (y - p1) / e - (1 - t) * (y - p0) / (1 - e)
    groups["score"] = score
    groups["score_sq"] = score**2
    groups["clipped"] = (e != raw).astype(int)
    return groups.groupby(
        ["uplift", "response", "treatment", "conversion"], as_index=False
    ).agg(
        users=("score", "size"),
        total=("score", "sum"),
        squares=("score_sq", "sum"),
        clipped=("clipped", "sum"),
    )


def run():
    with duckdb.connect(config={"threads": 4}) as con:
        train = load_half(con, 0)
        print("Training rows", len(train), flush=True)
        n_train = len(train)
        learner, assignment = fit(train)
        del train
        test = load_half(con, 1)
        if n_train + len(test) != N:
            raise ValueError("Invalid split")
        print("Test rows", len(test), flush=True)
        evaluate(learner, assignment, test).to_csv("data/holdout.csv", index=False)


if __name__ == "__main__":
    run()
