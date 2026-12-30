# Week 2 – Customer Segmentation Report

## Results

- Customers segmented: 5,878
- Selected clusters: 2
- Sampled silhouette score: 0.4444
- Davies–Bouldin score: 0.8719
- Identified historical monetary total: £17,374,804.25
- Validation: 12/12 checks passed.

## Segment profiles

| Segment | Customers | Median recency (days) | Median frequency | Median monetary (£) | Revenue share |
|---|---:|---:|---:|---:|---:|
| Champions (C1) | 2,332 | 24.0 | 8.0 | 2,852.51 | 87.52% |
| Longer-inactive lower-engagement (C0) | 3,546 | 291.5 | 2.0 | 414.17 | 12.48% |

## Recommended experiments

- **Longer-inactive lower-engagement (C0):** Test low-cost reactivation; avoid over-spending.
- **Champions (C1):** Reward and retain with VIP benefits.

## Method and limitations

- RFM uses positive paid purchase orders through the common Day 7 snapshot. It excludes anonymous transactions and does not measure profit or net revenue.
- Scores are percentile-based with ties kept together. Clustering uses only log1p-transformed, standardized raw RFM, not the scores or customer identifiers.
- IQR flags are diagnostic; no high-value customers are removed.
- K selection uses sampled silhouette and a minimum relative cluster size heuristic. Scores are internal descriptive measures, not supervised prediction accuracy.
- Segment names use medians relative to the full customer base; inactivity is not proven churn. Cluster IDs are arbitrary and may change if the model is retrained.
- This is a descriptive end-of-period snapshot. Do not use it as historical churn-training data. Rebuild features as of each observation cutoff in Week 3.
- Revenue per customer was rounded to two decimals in the Day 7 snapshot; totals may differ slightly from unrounded SQL sums.

## Next week

Build leakage-safe historical snapshots and a future 30-day inactivity target; evaluate classifiers with temporal splits.
