# Day 11: Evaluate candidate k values on the same scaled feature matrix.
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score, davies_bouldin_score
from src.week02_utils import (
    DATA, REPORTS, SCALED_RFM, SEED, setup, read_csv, require, save_csv, save_fig
)

def run():
    setup()
    df = read_csv(DATA / "rfm_scaled.csv", dtype={"customer_id": "string"})
    x = df[SCALED_RFM].to_numpy(dtype=float)
    require(np.isfinite(x).all(), "Scaled features contain invalid values.")
    require(df.customer_id.is_unique and len(x) >= 3, "Invalid scaled customer dataset.")
    max_k = min(10, len(x)-1, len(np.unique(x, axis=0)))
    require(max_k >= 2, "At least two distinct feature vectors are needed.")
    # Fixed sample across every candidate; all points are used for model fits.
    sample = np.random.default_rng(SEED).choice(len(x), min(2500, len(x)), replace=False)
    min_size = max(2, int(np.ceil(.01 * len(x))))
    results = []
    for k in range(2, max_k + 1):
        model = KMeans(n_clusters=k, n_init=20, random_state=SEED)
        labels = model.fit_predict(x)
        sizes = np.bincount(labels, minlength=k)
        sample_labels = labels[sample]
        score = np.nan
        if 1 < len(np.unique(sample_labels)) < len(sample_labels):
            score = silhouette_score(x[sample], sample_labels)
        db = davies_bouldin_score(x, labels) if 1 < len(np.unique(labels)) < len(x) else np.nan
        smallest = int(sizes.min())
        results.append({"k": k, "inertia": model.inertia_, "silhouette": score,
                        "davies_bouldin": db, "smallest_cluster": smallest,
                        "smallest_cluster_pct": 100 * smallest / len(x),
                        "eligible": smallest >= min_size and np.isfinite(score)})
        print(f"k={k}: silhouette={score:.4f}, smallest={smallest}")
    report = pd.DataFrame(results)
    candidates = report[report.eligible]
    fallback = candidates.empty
    if fallback:
        candidates = report[report.silhouette.notna()]
    require(not candidates.empty, "No valid silhouette score.")
    selected = int(candidates.sort_values(["silhouette", "k"], ascending=[False, True]).iloc[0].k)
    report["selected"] = report.k.eq(selected)
    save_csv(report, REPORTS / "day11_cluster_evaluation.csv")
    config = {"selected_k": selected, "random_state": SEED, "n_init": 20,
              "silhouette_sample_size": len(sample), "minimum_cluster_size": min_size,
              "fallback_used": fallback,
              "selection_rule": "Highest sampled silhouette among k=2..10 with every cluster at least 1% of customers (min 2); otherwise highest valid silhouette."}
    (REPORTS / "day11_selected_k.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].plot(report.k, report.inertia, "o-", color="#287b91")
    axes[0].set(title="Elbow method", xlabel="k", ylabel="Inertia")
    axes[1].plot(report.k, report.silhouette, "o-", color="#16877c")
    axes[1].set(title="Sampled silhouette", xlabel="k", ylabel="Silhouette score")
    for ax in axes:
        ax.axvline(selected, linestyle="--", color="#b66b25", label=f"Selected k={selected}")
        ax.legend()
    save_fig(fig, "day11_elbow_silhouette.png")
    print(f"Recommended k: {selected}; fallback used: {fallback}")
    return report, config

if __name__ == "__main__":
    run()
