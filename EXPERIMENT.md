# Before spending the campaign budget

The next decision is whether targeting by predicted conversion beats targeting by predicted uplift in a new campaign. A second question is whether either approach pays for itself.

## Proposed field test

1. Freeze the models, eligible customer list, prices and targeting cutoffs before launch. Exclude users without advertising consent. Assign at the account level to avoid putting the same customer in two groups.
2. Randomly split eligible accounts into response, uplift and no-campaign groups within each market. In the first two groups, target the highest-ranked 20% using the assigned strategy. Keep creative, bids, launch dates and frequency limits the same.
3. Count each account once, including people who never received an impression. Give everyone the same 14-day conversion window. Reconcile assignments, delivery records, missing outcomes and control contamination before interpreting results.
4. Use the difference in conversion rates across all accounts assigned to response versus uplift as the single primary comparison. Treat comparisons against no campaign as secondary and apply a Holm correction across those two tests. Record actual variable margins and costs, unsubscribes and complaint rates.
5. Decide on a minimum commercially useful improvement and lock the sample size before launch. Wait for every outcome window to close. Pause early only for pre-agreed harm or data-quality thresholds.

## Set the threshold using real costs

At $40 margin per additional conversion and $1,000 total spending, 25 extra conversions cover costs. Gross orders that would have happened anyway do not count toward this target. The benchmark does not contain these prices.

The dashboard's two-arm example assumes 200 baseline events and a 50-event increase per 100,000. That sensitivity would miss a gap as small as the 14.1-event difference between the two strategies in this study. For a more demanding illustration, try the following.

```bash
python -m engine plan --baseline 300 --extra 14 --power 0.8 --share 0.5
```

This gives 2,451,227 accounts per arm for the primary comparison. Budget separately for the third group and check power against the break-even threshold. Replace the illustrative baseline and target using a recent pilot. If there is insufficient traffic, first test the simpler strategy against no campaign.

## Decision rule

Expand only if the preferred strategy clears the pre-agreed financial threshold against no campaign after uncertainty and costs, with acceptable customer harm measures. For a close head-to-head result, report the uncertainty and consider the cost of maintaining two models. Keep a small randomized control after launch to detect changes in performance.
