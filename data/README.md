# Data guide

[Browse Criteo’s data and paper](https://huggingface.co/datasets/criteo/criteo-uplift) · [Download the original compressed CSV](https://huggingface.co/datasets/criteo/criteo-uplift/resolve/main/criteo-research-uplift-v2.1.csv.gz)

For a quick check, open [counts.csv](counts.csv). Add the users in rows where treatment equals 1 and conversion equals 1. That gives 13,680 + 23,031 = 36,711 conversions in the assigned group. The nine rows cover all 13,979,592 users. Each row describes a group of people with the same four flags.

| Included file | Contents | How it is made |
|---|---|---|
| [counts.csv](counts.csv) | Number of users per observed combination of flags | Full release grouped with [SQL](../engine/audit.sql) |
| [balance.csv](balance.csv) | Mean in each arm and standardized mean difference (SMD) for 12 features | Assigned minus control, divided by the root mean square of the two sample standard deviations |
| [holdout.csv](holdout.csv) | Counts for test users grouped by both rankings, assignment and conversion | [Model evaluation](../engine/target.py) |
| [simulated_shops.csv](simulated_shops.csv) | 80 fictional shops over 12 weeks, with two possible sales trends | [Seeded simulation](../engine/panel.py), independent of Criteo |

## Field definitions

- **treatment** equals 1 for users assigned to the advertising group and 0 for controls.
- **exposure** equals 1 if an ad was actually delivered. It happens after assignment.
- **conversion** and **visit** flag the two recorded outcomes. The release gives no conversion value or reliable timeline.
- **f0 through f11** are anonymous, projected features. The models assume they are available before assignment. The release does not let us verify their original meaning or timing.
- **uplift** and **response** in the holdout file are rank groups, with 1 the highest tenth. Ties use the same seeded random ordering for both models.
- **total** and **squares** sum the adjusted effect scores and their squares in each cell. These allow estimates and paired intervals to be recomputed without raw features. **clipped** counts probabilities outside the chosen bounds.
- **shop**, **week**, **rollout** and **post** mark a fictional location, relative week, participation and weeks from launch onward. **parallel** and **drifting** are weekly sales in the two simulations.

## Source and changes

The archive is `criteo-research-uplift-v2.1.csv.gz` (311,422,618 bytes). Its SHA-256 digest is `2716e1bf0fd157a93b5bf86924d9088419dfbac2022c6cd90030220634f616dc`. The [pinned release](https://huggingface.co/datasets/criteo/criteo-uplift/tree/2424920019e49d52d72c13ac1143ec5d53af276b) gives the exact source. Counts here use the downloaded file and its 12 feature columns. Older figures may appear in the dataset introduction.

The raw file stays local. Preparation casts anonymous features to 32-bit floats, verifies counts, creates a row position for splitting and aggregates the results. There is no reliable user identifier for deduplication. Identical projected features can occur for different users.

Criteo AI Lab, *Criteo Uplift Prediction Dataset*, v2.1. Cite Diemert, Betlei, Renaudin and Amini (2018), *A Large Scale Benchmark for Uplift Modeling*. The source and Criteo-derived tables and results are shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Credit the creators, indicate changes, keep adaptations under the same licence and observe the noncommercial restriction.
