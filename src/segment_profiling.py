# Day 13: Profile clusters in original units and assign transparent business labels.
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from src.week02_utils import DATA, REPORTS, RFM, setup, read_csv, require, validate_rfm, save_csv, save_fig

def label_profile(row, overall):
    recent = row.median_recency <= overall["recency"]
    frequent = row.median_frequency > overall["frequency"]
    high_value = row.median_monetary > overall["monetary"]
    # Relative to overall customer medians, not verified acquisition/churn labels.
    if recent and frequent and high_value:
        return "Champions", "Reward and retain with VIP benefits."
    if not recent and high_value:
        return "High-value inactive", "Test a targeted win-back campaign; review purchase cadence."
    if recent and frequent:
        return "Active repeat buyers", "Use relevant cross-selling and loyalty offers."
    if recent and high_value:
        return "Recent high spenders", "Encourage a repeat purchase with relevant recommendations."
    if recent:
        return "Recent lower-engagement", "Nurture engagement with onboarding or product suggestions."
    if frequent:
        return "Less-recent repeat buyers", "Test reminders based on typical purchase intervals."
    return "Longer-inactive lower-engagement", "Test low-cost reactivation; avoid over-spending."

def run():
    setup()
    df = validate_rfm(read_csv(DATA / "customer_clusters.csv", dtype={"customer_id": "string"}))
    require(df.cluster.notna().all(), "Missing cluster labels.")
    profile = df.groupby("cluster", as_index=False).agg(
        customers=("customer_id", "size"),
        median_recency=("recency", "median"), mean_recency=("recency", "mean"),
        median_frequency=("frequency", "median"), mean_frequency=("frequency", "mean"),
        median_monetary=("monetary", "median"), mean_monetary=("monetary", "mean"),
        revenue=("monetary", "sum"),
        repeat_customers=("frequency", lambda s: int(s.gt(1).sum()))
    )
    overall = df[RFM].median().to_dict()
    names_actions = [label_profile(row, overall) for row in profile.itertuples(index=False)]
    profile["segment"] = [f"{name} (C{cluster})" for (name, _), cluster in zip(names_actions, profile.cluster)]
    profile["recommendation"] = [action for _, action in names_actions]
    profile["customer_share_pct"] = 100 * profile.customers / len(df)
    profile["revenue_share_pct"] = 100 * profile.revenue / df.monetary.sum()
    profile["repeat_purchase_rate_pct"] = 100 * profile.repeat_customers / profile.customers
    result = df.merge(profile[["cluster", "segment", "recommendation"]],
                      on="cluster", how="left", validate="many_to_one")
    require(result.segment.notna().all() and len(result) == len(df), "Unassigned segment.")
    save_csv(profile, REPORTS / "day13_segment_profiles.csv")
    save_csv(result, DATA / "customer_segments.csv")
    mapping = {str(row.cluster): row.segment for row in profile.itertuples(index=False)}
    (REPORTS / "day13_segment_mapping.json").write_text(json.dumps(mapping, indent=2), encoding="utf-8")
    ordered = profile.sort_values("median_monetary")
    fig, axes = plt.subplots(1, 2, figsize=(13, max(5, .5 * len(profile))))
    for ax, col, title, color in zip(axes, ["customers", "revenue_share_pct"],
        ["Customers by segment", "Identified revenue share (%)"], ["#287b91", "#16877c"]):
        ax.barh(ordered.segment, ordered[col], color=color)
        ax.set_title(title)
    save_fig(fig, "day13_segment_distribution.png")
    print(profile[["segment", "customers", "median_recency", "median_frequency", "median_monetary",
                   "revenue_share_pct"]].round(2).to_string(index=False))
    return result, profile

if __name__ == "__main__":
    run()
