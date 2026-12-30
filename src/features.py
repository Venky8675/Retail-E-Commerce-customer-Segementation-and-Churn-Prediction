# Day 8: Recalculate RFM from Day 7 order history and score customers.
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from src.week02_utils import (
    DATA, REPORTS, RFM, setup, read_csv, require,
    validate_rfm, save_csv, save_fig
)

def calculate_rfm(orders, reference_date):
    orders = orders.copy()
    orders["order_date"] = pd.to_datetime(orders["order_date"], errors="raise")
    require(orders["order_date"].notna().all(), "Missing order dates.")
    require(orders[["customer_id", "invoice"]].notna().all().all(),
            "Missing customer or invoice identifiers.")
    require(not orders.duplicated(["customer_id", "invoice"]).any(),
            "Expected one row per customer and invoice.")
    require(np.isfinite(orders["order_value"].astype(float)).all()
            and orders["order_value"].gt(0).all(), "Invalid order value.")
    reference_date = pd.Timestamp(reference_date).normalize()
    require((orders["order_date"] < reference_date).all(),
            "Order date falls outside the historical snapshot.")
    rfm = orders.groupby("customer_id", as_index=False).agg(
        last_purchase=("order_date", "max"),
        frequency=("invoice", "nunique"),
        monetary=("order_value", "sum")
    )
    rfm["recency"] = (reference_date - rfm["last_purchase"].dt.normalize()).dt.days
    rfm["monetary"] = rfm["monetary"].round(2)
    rfm["reference_date"] = reference_date.date().isoformat()
    return validate_rfm(rfm[["customer_id", "reference_date", *RFM]])

def add_rfm_scores(rfm):
    # Average percentile ranks keep ties together. Higher score = more
    # recent, frequent or higher spending. Ties may yield unequal bins.
    df = rfm.copy()
    for column, score, ascending in [
        ("recency", "r_score", False),
        ("frequency", "f_score", True),
        ("monetary", "m_score", True)
    ]:
        df[score] = np.ceil(
            df[column].rank(method="average", pct=True, ascending=ascending) * 5
        ).clip(1, 5).astype(int)
    df["rfm_score"] = df["r_score"] + df["f_score"] + df["m_score"]
    df["rfm_code"] = (
        df["r_score"].astype(str) + df["f_score"].astype(str) + df["m_score"].astype(str)
    )
    return df

def run():
    setup()
    features = read_csv(DATA / "customer_features.csv", dtype={"customer_id": "string"})
    orders = read_csv(DATA / "customer_order_history.csv",
                      dtype={"customer_id": "string", "invoice": "string"})
    require(features["reference_date"].nunique() == 1, "Expected a single reference date.")
    validate_rfm(features)
    rfm = calculate_rfm(orders, features["reference_date"].iloc[0])
    merged = rfm.merge(features[["customer_id", *RFM]], on="customer_id", how="outer",
                       suffixes=("", "_sql"), indicator=True, validate="one_to_one")
    require(merged["_merge"].eq("both").all(), "Customer IDs differ from Day 7.")
    checks = []
    for col in RFM:
        max_diff = (merged[col] - merged[col + "_sql"]).abs().max()
        tolerance = 0.011 if col == "monetary" else 0
        checks.append({"metric": col, "max_absolute_difference": max_diff,
                       "tolerance": tolerance, "status": "PASS" if max_diff <= tolerance else "FAIL"})
    report = pd.DataFrame(checks)
    save_csv(report, REPORTS / "day08_rfm_reconciliation.csv")
    require(report["status"].eq("PASS").all(), "RFM reconciliation failed.")
    scored = add_rfm_scores(rfm).sort_values("customer_id").reset_index(drop=True)
    save_csv(scored, DATA / "rfm_features.csv")
    save_csv(scored[RFM].describe().T.reset_index(names="feature"),
             REPORTS / "day08_rfm_summary.csv")
    scores = scored["rfm_score"].value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(scores.index, scores.values, color="#287b91")
    ax.set(title="RFM combined score distribution", xlabel="Score (3–15)", ylabel="Customers")
    save_fig(fig, "day08_rfm_scores.png")
    print(f"Customers: {len(scored):,}; orders: {scored.frequency.sum():,}")
    print(report.to_string(index=False))
    return scored

if __name__ == "__main__":
    run()
