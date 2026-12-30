# Day 10: Scale log-transformed RFM; save a reusable preprocessing pipeline.
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler, RobustScaler
from src.week02_utils import (
    DATA, REPORTS, MODELS, RFM, LOG_RFM, SCALED_RFM, setup,
    read_csv, require, validate_rfm, save_csv, save_fig
)

def make_preprocessor(scaler=None):
    return Pipeline([
        ("log1p", FunctionTransformer(np.log1p, validate=True)),
        ("scaler", StandardScaler() if scaler is None else scaler)
    ])

def run():
    setup()
    df = validate_rfm(read_csv(DATA / "rfm_transformed.csv", dtype={"customer_id": "string"}))
    x = df[RFM].to_numpy(dtype=float)
    require(np.allclose(np.log1p(x), df[LOG_RFM].to_numpy(dtype=float)),
            "Day 9 log values do not match raw features.")
    require((np.std(np.log1p(x), axis=0) > 0).all(), "Constant features cannot be scaled for clustering.")
    standard = make_preprocessor()
    scaled = standard.fit_transform(x)
    robust = make_preprocessor(RobustScaler()).fit_transform(x)
    require(np.isfinite(scaled).all(), "Nonfinite scaled values.")
    require(np.allclose(scaled.mean(axis=0), 0, atol=1e-9), "Scaled means are not zero.")
    require(np.allclose(scaled.std(axis=0), 1, atol=1e-9), "Scaled variances are not unit.")
    result = pd.concat([df[["customer_id", *RFM]].reset_index(drop=True),
                        pd.DataFrame(scaled, columns=SCALED_RFM)], axis=1)
    report = pd.DataFrame({
        "feature": RFM, "standard_mean": scaled.mean(axis=0),
        "standard_std_population": scaled.std(axis=0),
        "robust_median": np.median(robust, axis=0),
        "robust_iqr": np.quantile(robust, .75, axis=0) - np.quantile(robust, .25, axis=0)
    })
    joblib.dump(standard, MODELS / "rfm_preprocessor.joblib")
    save_csv(result, DATA / "rfm_scaled.csv")
    save_csv(report, REPORTS / "day10_scaling_summary.csv")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, values, title in zip(axes, [scaled, robust], ["StandardScaler (selected)", "RobustScaler (comparison)"]):
        ax.boxplot(values, showfliers=False)
        ax.set_xticks([1, 2, 3], RFM)
        ax.set_title(title)
        ax.set_ylabel("Scaled values")
    save_fig(fig, "day10_scaler_comparison.png")
    print(report.to_string(index=False))
    return result, report

if __name__ == "__main__":
    run()
