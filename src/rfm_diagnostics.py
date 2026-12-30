# Day 9: Explore skewness and flagged outliers; retain all customers.
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from src.week02_utils import (
    DATA, REPORTS, RFM, LOG_RFM, setup, read_rfm, save_csv, save_fig
)

def transform_rfm(df):
    df = df.copy()
    diagnostics = []
    for col, log_col in zip(RFM, LOG_RFM):
        q1, q3 = df[col].quantile([.25, .75])
        iqr = q3 - q1
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        flag = (df[col] < lower) | (df[col] > upper)
        df[f"{col}_iqr_flag"] = flag
        df[log_col] = np.log1p(df[col])
        diagnostics.append({
            "feature": col, "raw_skewness": df[col].skew(),
            "log_skewness": df[log_col].skew(),
            "q1": q1, "q3": q3, "lower_bound": lower, "upper_bound": upper,
            "flagged_customers": int(flag.sum()), "flagged_pct": 100 * flag.mean()
        })
    return df, pd.DataFrame(diagnostics)

def run():
    setup()
    raw = read_rfm()
    transformed, diagnostics = transform_rfm(raw)
    save_csv(transformed, DATA / "rfm_transformed.csv")
    save_csv(diagnostics, REPORTS / "day09_feature_diagnostics.csv")
    fig, axes = plt.subplots(2, 3, figsize=(13, 7))
    for j, (col, log_col) in enumerate(zip(RFM, LOG_RFM)):
        axes[0, j].hist(raw[col], bins=40, color="#537895")
        axes[0, j].set(title=f"Raw {col}", ylabel="Customers")
        axes[1, j].hist(transformed[log_col], bins=40, color="#16877c")
        axes[1, j].set(title=f"log1p({col})", xlabel="Transformed value", ylabel="Customers")
    save_fig(fig, "day09_raw_vs_log.png")
    print(diagnostics.to_string(index=False))
    print(f"Retained every customer: {len(transformed):,}")
    return transformed, diagnostics

if __name__ == "__main__":
    run()
