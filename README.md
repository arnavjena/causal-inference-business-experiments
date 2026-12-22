# Did the ad campaign work?

**Causal inference and business experimentation with 13,979,592 users**

[See the data in 9 rows](data/counts.csv) · [Original Criteo dataset](https://huggingface.co/datasets/criteo/criteo-uplift) · [Download the full CSV.gz (311 MB)](https://huggingface.co/datasets/criteo/criteo-uplift/resolve/main/criteo-research-uplift-v2.1.csv.gz) · [Methods](METHODS.md)

Companies pay for ads even when the customer would have bought anyway. This project asks how many *extra* conversions advertising might generate and who should receive the next campaign.

**My recommendation is to test the simpler targeting model in a fresh experiment.** With enough budget to target one in five people, it beat the model designed to predict who would change their behaviour.

[Download the interactive dashboard](https://github.com/arnavjena/causal-inference-business-experiments/raw/refs/heads/main/docs/index.html) and open it in a browser. Try moving the audience slider from 20% to 100% while keeping costs fixed.

![Dashboard comparing three targeting strategies at 20 percent reach](reports/preview.png)

## What the experiment showed

Criteo randomly held some users out of advertising campaigns. I compared everyone eligible to receive ads with the people held out, including eligible users who never saw an ad.

| Group | Users | Conversions | Conversion rate |
|---|---:|---:|---:|
| Eligible for ads | 11,882,655 | 36,711 | 0.309% |
| Control | 2,096,937 | 4,063 | 0.194% |

The difference was **115 extra conversions per 100,000 people**. The 95% confidence interval runs from 108 to 122. That is a 0.115 percentage point difference, or 59.4% relative to control.

Grouping people by who actually saw an ad produces a gap **46 times as large**. People already close to buying may be more likely to see ads. Random assignment gives a better starting point for measuring impact.

> Criteo combined trials and sampled users unevenly for privacy. These results describe the released benchmark. The original campaigns’ effect and profit remain unknown.

## Where to spend a limited budget

I trained on 6,989,798 users and evaluated on the other 6,989,794. Each strategy below can target 20,000 out of 100,000 eligible people. The estimates adjust for differences in the recorded features.

| How to choose the audience | Extra conversions per 100,000 eligible | 95% interval | Illustrative net value |
|---|---:|---:|---:|
| **Response** · Most likely to convert if targeted | **99.3** | 90.3 to 108.2 | **$2,971** |
| Uplift · Largest predicted change from advertising | 85.1 | 77.1 to 93.2 | $2,405 |
| Random · Everyone has the same chance | 21.2 | 19.4 to 23.1 | −$151 |

The response strategy led uplift by **14.1 conversions**, with a paired 95% interval of 10.0 to 18.3. These are group estimates. We cannot tell which particular customers changed their minds.

The example assumes $40 margin per extra conversion and $50 cost per 1,000 people targeted. At 20% reach, the response strategy costs $1,000. Targeting everyone costs $5,000 and raises estimated extra conversions only to 106.2. Under these assumptions, that wider campaign would **lose about $753**. Actual costs and margins are absent from the data.

[Compare all ten audience sizes](reports/targeting.csv) · [See the targeting inputs](data/holdout.csv) · [Read the experiment plan](EXPERIMENT.md)

## Use it for another experiment

Use Python 3.12 from the project folder. The small CSV files are included, so these commands work without the raw download. The first number after each group is its size and the second is its conversion count.

```bash
python -m pip install -r requirements.txt
python -m engine test --assigned 11882655 36711 --control 2096937 4063
python -m engine plan --baseline 200 --extra 50 --share 0.5
python -m engine.analysis
python -m engine.dashboard
python -m pytest -q
```

The planner uses events per 100,000. With a baseline of 200 and a minimum improvement of 50, it calls for 140,961 people per group at 80% power. Use the test for independent groups with one binary outcome per person and a fixed stopping rule.

## How the project works

| Question | Approach | Code |
|---|---|---|
| What data did we use? | Archive verification, DuckDB SQL, missing values and group balance | [Data guide](data/README.md) · [SQL](engine/audit.sql) |
| Did eligibility make a difference? | Two-proportion test and Newcombe confidence interval | [SciPy and Statsmodels](engine/analysis.py) |
| Can we compare people who saw the ad? | Draw the assumed causal relationships and check identification | [DoWhy](engine/identify.py) |
| Who should we target? | Two LightGBM models, an EconML T-learner and a held-out policy evaluation | [Training](engine/target.py) |
| What if we only have before-and-after sales? | Difference-in-differences with a fake launch date to check for bias | [Separate shop simulation](engine/panel.py) |

[Full rebuild and assumptions](METHODS.md) · [Automatic tests](.github/workflows/test.yml) · [All numerical results](reports/results.json)

### Data credit

Criteo AI Lab, *Criteo Uplift Prediction Dataset*, v2.1. Eustache Diemert, Artem Betlei, Christophe Renaudin and Massih-Reza Amini, *A Large Scale Benchmark for Uplift Modeling*, AdKDD 2018. The [source](https://huggingface.co/datasets/criteo/criteo-uplift) and adapted Criteo data in this educational project are licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
