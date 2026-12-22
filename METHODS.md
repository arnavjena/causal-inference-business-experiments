# How the estimates were made

## Reproduce the analysis

Use 64-bit Python 3.12 and run commands from the project root. A virtual environment keeps these versions separate from other projects. In Windows PowerShell use `py -3.12 -m venv .venv` followed by `.venv\Scripts\Activate.ps1`. On macOS or Linux use `python3.12 -m venv .venv` followed by `source .venv/bin/activate`.

The [quick start](README.md#use-it-for-another-experiment) only needs the included aggregates. Two tests that exercise the optional model libraries skip in that mode. For a full rebuild use the following commands. Allow several GB of memory, a 311 MB download and extra space for the Python packages and cache.

```bash
python -m pip install -r requirements-full.txt
python -m engine.prepare
python -m engine.target
python -m engine.identify
python -m engine.panel
python -m engine.analysis
python -m engine.dashboard
python -m pytest -q
```

Open [docs/index.html](docs/index.html) locally. Its data, styling and scripts are embedded. The README preview is a static screenshot. The tests use saved aggregates and a small synthetic model run so GitHub Actions can run without downloading the original archive. The DoWhy warning about one unobserved variable refers to purchase intent in the graph.

If a network blocks the download, save the [original file](https://huggingface.co/datasets/criteo/criteo-uplift/resolve/main/criteo-research-uplift-v2.1.csv.gz) as `cache/criteo.csv.gz` before preparation. The code checks its digest. Use the pinned DuckDB version because hashing can change across releases.

## What can be identified?

The primary outcome is conversion. Visits are secondary and exploratory. The main contrast is the difference in conversion probabilities for users **assigned** to the ad group versus control, also called intention to treat (ITT). Delivery is a later event. Comparing exposed and unexposed users is descriptive.

```mermaid
flowchart LR
  T[Random assignment] --> E[Ad exposure]
  T --> Y[Conversion]
  E --> Y
  U[Unobserved purchase intent] --> E
  U --> Y
```

This is an assumed graph for an idealized trial. The direct arrow allows pathways beyond recorded exposure. [DoWhy](engine/identify.py) uses only the schema to check whether adjustment can isolate the contrast. Under this graph, assignment has no incoming confounding path. Exposure has an open path through unobserved intent. [Graph results](reports/graph.json) depend on these assumptions.

**Why the distinction matters here.** The public release pools experiments with no campaign identifiers, dates or inclusion weights. Unequal privacy sampling can change the comparison even if the original trials were randomized. The largest absolute standardized feature difference is 0.049. Small marginal differences cannot establish randomization, especially at this size. We cannot reconstruct the original campaigns, verify a design allocation from the observed 85% split or account for shared campaign shocks.

## Test and uncertainty

The null hypothesis is equal conversion probabilities. A pooled two-sided z-test gives z = 28.52 and p < 0.001. The 95% interval for the difference uses Newcombe’s method with Wilson score intervals. Multiply a probability difference by 100,000 to express it in extra events. Divide it by the control rate for relative lift. In the [JSON results](reports/results.json), p is null when smaller than floating point precision permits. log10_p preserves its order of magnitude.

Intervals assume independent users. They quantify sampling noise and omit systematic errors such as selective inclusion, unmeasured differences, ad spillovers and changes between campaigns. The data cannot identify a particular person's counterfactual purchase.

## Targeting on unseen users

1. Split by a deterministic hash of the original row number and a fixed salt. Row number is excluded from the model. The split estimates performance within this release. Later campaigns could behave differently.
2. Use only f0 to f11. The [EconML T-learner](engine/target.py) fits separate binary LightGBM models for assigned and control groups. Both use 70 trees, at most 12 leaves per tree and at least 3,000 training examples per leaf. All models are fit on training users only.
3. Call their predictions m1 and m0. Rank by m1 for response and m1 − m0 for uplift. A seeded tie break gives each strategy the same audience size. Random targeting is the expected result of selecting a given share uniformly.
4. Fit a third model to estimate the probability e of assignment given the features. Limit e to [0.02, 0.98] for numerical stability. No holdout scores required clipping.
5. Score each holdout user with the augmented inverse probability weighted (AIPW) estimator below. T denotes assignment and Y denotes conversion.

```text
score = m1 − m0 + T × (Y − m1) / e − (1 − T) × (Y − m0) / (1 − e)
```

For a policy, multiply each score by its targeting indicator, then average across **all** test users. For random targeting the weight is the fraction targeted. For a head-to-head comparison use the difference in indicators for the same person. This preserves covariance when the strategies overlap. The [grouped sums and squared sums](data/holdout.csv) are sufficient for the mean and standard error. The interval is the mean plus or minus 1.96 standard errors, conditional on fitted models and treating the rank thresholds as fixed. It omits retraining and threshold uncertainty. The results across ten cutoffs are exploratory, without multiple-testing correction.

The [policy table](reports/targeting.csv) is in probability units. Multiply gain, low, high and raw by 100,000 to match the dashboard. Raw is the selected group's unadjusted rate difference multiplied by reach. On the same test users, the full-reach estimate shifts from 123.9 unadjusted to 106.2 adjusted. The 115.2 headline uses **all** users. These are different calculations.

Adjustment requires pre-assignment features, comparable outcomes conditional on measured features, overlap, consistent treatment definitions and no interference. Under these assumptions AIPW can be consistent if either the outcome models or the assignment model is correct. Adjustment cannot undo unknown privacy sampling. Subtracting two noisy predictions for a rare event may explain why uplift ranked worse here. A future test is needed to distinguish that explanation from alternatives.

## Planning and alternative designs

[Power calculations](reports/plans.csv) solve the two-sided, two-proportion normal approximation with SciPy root finding and Statsmodels. The baseline and minimum useful effect are planning assumptions. This is a fixed sample design with one primary comparison. See the [field experiment plan](EXPERIMENT.md).

Criteo lacks the time dimension for difference-in-differences. A [separate simulation](data/simulated_shops.csv) adds five weekly sales to 40 of 80 shops at week zero. All shops experience a shared jump and a common trend. A regression with shop and week fixed effects and shop-clustered standard errors recovers 5.83 sales, compared with 26.30 from a simple before-and-after comparison.

In a second scenario participating shops already grow two sales faster each week. The estimate rises to 17.83 even though the true effect stays five. A fake launch halfway through the pre-period shows a 6.67 gap before treatment. This warns against a causal reading. A quiet pre-period alone cannot establish parallel trends. [See both scenarios and confidence intervals](reports/simulation.csv).
