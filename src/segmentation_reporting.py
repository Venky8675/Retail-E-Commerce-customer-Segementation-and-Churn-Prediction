# Day 14: Validate deliverables, export dashboard-ready outputs and report.
import json
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from src.week02_utils import (
    DATA, REPORTS, MODELS, RFM, setup, read_rfm, read_csv, require, save_csv, save_fig
)

def run():
    setup()
    source = read_rfm()
    segments = read_csv(DATA / "customer_segments.csv", dtype={"customer_id": "string"})
    profiles = read_csv(REPORTS / "day13_segment_profiles.csv")
    metrics = read_csv(REPORTS / "day12_model_metrics.csv").iloc[0]
    model = joblib.load(MODELS / "kmeans.joblib")
    mapping = json.loads((REPORTS / "day13_segment_mapping.json").read_text(encoding="utf-8"))
    merged = source.merge(segments, on="customer_id", how="outer",
                          suffixes=("_source", ""), indicator=True, validate="one_to_one")
    same_customers = merged["_merge"].eq("both").all()
    same_features = same_customers and all(
        np.allclose(merged[col + "_source"], merged[col], atol=1e-8, rtol=0)
        for col in RFM)
    predicted = model.predict(segments[RFM].to_numpy(dtype=float))
    actual_profile = segments.groupby("cluster").agg(customers=("customer_id", "size"), revenue=("monetary", "sum"))
    profile_rows = profiles.set_index("cluster").sort_index()
    actual_profile = actual_profile.sort_index()
    profile_match = actual_profile.index.equals(profile_rows.index) and np.array_equal(
        actual_profile.customers, profile_rows.customers) and np.allclose(
        actual_profile.revenue, profile_rows.revenue, atol=.011, rtol=0)
    checks = {
        "All customers retained": same_customers,
        "Unique customer IDs": segments.customer_id.is_unique,
        "Unmodified RFM values": same_features,
        "No missing labels": segments[["cluster", "segment"]].notna().all().all(),
        "Expected number of clusters": segments.cluster.nunique() == int(metrics.k),
        "Saved model reproduces clusters": np.array_equal(predicted, segments.cluster),
        "Segment mapping matches": segments.cluster.astype(str).map(mapping).equals(segments.segment),
        "Profile counts and revenue match": profile_match,
        "Customer counts reconcile": profiles.customers.sum() == len(source),
        "Monetary values reconcile": np.isclose(profiles.revenue.sum(), source.monetary.sum(), rtol=0, atol=.011),
        "Customer shares sum to 100%": np.isclose(profiles.customer_share_pct.sum(), 100),
        "Revenue shares sum to 100%": np.isclose(profiles.revenue_share_pct.sum(), 100)
    }
    validation = pd.DataFrame([{"check": key, "status": "PASS" if ok else "FAIL"} for key, ok in checks.items()])
    save_csv(validation, REPORTS / "day14_validation.csv")
    require(validation.status.eq("PASS").all(), "Day 14 validation failed. Review the report.")
    # One row per segment for dashboard charts; one row per customer in customer_segments.csv.
    save_csv(profiles, DATA / "segment_summary.csv")
    fig, ax = plt.subplots(figsize=(10, max(4, .55 * len(profiles))))
    ordered = profiles.sort_values("revenue_share_pct", ascending=True)
    ax.barh(ordered.segment, ordered.revenue_share_pct, color="#16877c")
    ax.set(title="Identified gross purchase revenue by segment", xlabel="Revenue share (%)")
    save_fig(fig, "day14_segment_revenue.png")

    lines = [
        "# Week 2 – Customer Segmentation Report", "",
        "## Results", "",
        f"- Customers segmented: {len(segments):,}",
        f"- Selected clusters: {int(metrics.k)}",
        f"- Sampled silhouette score: {metrics.sampled_silhouette:.4f}",
        f"- Davies–Bouldin score: {metrics.davies_bouldin:.4f}",
        f"- Identified historical monetary total: £{segments.monetary.sum():,.2f}",
        f"- Validation: {len(validation)}/{len(validation)} checks passed.", "",
        "## Segment profiles", "",
        "| Segment | Customers | Median recency (days) | Median frequency | Median monetary (£) | Revenue share |",
        "|---|---:|---:|---:|---:|---:|"
    ]
    for row in profiles.sort_values("revenue", ascending=False).itertuples(index=False):
        lines.append(f"| {row.segment} | {row.customers:,} | {row.median_recency:.1f} | {row.median_frequency:.1f} | {row.median_monetary:,.2f} | {row.revenue_share_pct:.2f}% |")
    lines += ["", "## Recommended experiments", ""]
    for row in profiles.itertuples(index=False):
        lines.append(f"- **{row.segment}:** {row.recommendation}")
    lines += ["", "## Method and limitations", "",
        "- RFM uses positive paid purchase orders through the common Day 7 snapshot. It excludes anonymous transactions and does not measure profit or net revenue.",
        "- Scores are percentile-based with ties kept together. Clustering uses only log1p-transformed, standardized raw RFM, not the scores or customer identifiers.",
        "- IQR flags are diagnostic; no high-value customers are removed.",
        "- K selection uses sampled silhouette and a minimum relative cluster size heuristic. Scores are internal descriptive measures, not supervised prediction accuracy.",
        "- Segment names use medians relative to the full customer base; inactivity is not proven churn. Cluster IDs are arbitrary and may change if the model is retrained.",
        "- This is a descriptive end-of-period snapshot. Do not use it as historical churn-training data. Rebuild features as of each observation cutoff in Week 3.",
        "- Revenue per customer was rounded to two decimals in the Day 7 snapshot; totals may differ slightly from unrounded SQL sums.",
        "", "## Next week", "", "Build leakage-safe historical snapshots and a future 30-day inactivity target; evaluate classifiers with temporal splits."]
    (REPORTS / "week02_final_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(validation.to_string(index=False))
    print("Week 2 outputs generated successfully.")
    return validation, profiles

if __name__ == "__main__":
    run()
