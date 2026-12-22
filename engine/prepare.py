"""Fetch Criteo v2.1 and build the public count table and balance checks."""

import hashlib
import shutil
import urllib.request
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

URL = (
    "https://huggingface.co/datasets/criteo/criteo-uplift/resolve/main/"
    "criteo-research-uplift-v2.1.csv.gz"
)
DIGEST = "2716e1bf0fd157a93b5bf86924d9088419dfbac2022c6cd90030220634f616dc"
FEATURES = [f"f{i}" for i in range(12)]
N = 13_979_592


def prepare():
    path = Path("cache/criteo.csv.gz")
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        tmp = path.with_suffix(".partial")
        with urllib.request.urlopen(URL, timeout=180) as response, tmp.open("wb") as f:
            shutil.copyfileobj(response, f)
        tmp.replace(path)
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != DIGEST:
            raise ValueError(
                "Unexpected archive. Check the source or remove cache/criteo.csv.gz and retry."
            )
    with duckdb.connect() as con:
        for script in ["prepare", "audit"]:
            con.execute(Path(f"engine/{script}.sql").read_text())
    m = pd.read_csv("cache/moments.csv")
    counts = pd.read_csv("data/counts.csv")
    if (
        counts.users.sum() != N
        or not counts.drop(columns="users").isin([0, 1]).all().all()
    ):
        raise ValueError("Invalid population size or non-binary fields")
    rows = []
    for col in FEATURES:
        if m[f"n_{col}"].sum() != N:
            raise ValueError(f"Missing input in {col}")
        a, b = m[f"mean_{col}"]
        scale = np.sqrt((m[f"sd_{col}"] ** 2).mean())
        rows.append([col, a, b, (b - a) / scale])
    pd.DataFrame(rows, columns=["feature", "control", "assigned", "smd"]).to_csv(
        "data/balance.csv", index=False, float_format="%.9f"
    )


if __name__ == "__main__":
    prepare()
