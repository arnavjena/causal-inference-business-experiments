"""Ask DoWhy which contrasts the assumed trial graph supports."""

import json
from pathlib import Path

import pandas as pd
from dowhy import CausalModel

GRAPH = """digraph {
    treatment -> exposure;
    treatment -> conversion;
    exposure -> conversion;
    intent -> exposure;
    intent -> conversion;
}"""


def identify():
    # Only observed variable names are needed for identification, no model fitting.
    schema = pd.read_csv("data/counts.csv")[["treatment", "exposure", "conversion"]]
    checks = {}
    for treatment in ["treatment", "exposure"]:
        model = CausalModel(
            data=schema, treatment=treatment, outcome="conversion", graph=GRAPH
        )
        estimand = model.identify_effect(proceed_when_unidentifiable=True)
        checks[treatment] = {
            "backdoor_identified": estimand.estimands.get("backdoor") is not None,
            "adjustment": estimand.get_backdoor_variables() or [],
        }
    return checks


if __name__ == "__main__":
    Path("reports/graph.json").write_text(json.dumps(identify(), indent=2) + "\n")
