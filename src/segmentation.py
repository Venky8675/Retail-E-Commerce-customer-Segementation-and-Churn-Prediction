# Day 12: Fit K-Means and save the end-to-end clustering pipeline.
import json
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
from sklearn.pipeline import Pipeline
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score, davies_bouldin_score, calinski_harabasz_score
from src.week02_utils import (
    DATA, REPORTS, MODELS, RFM, SCALED_RFM, setup, read_rfm,
    read_csv, require, save_csv, save_fig
)

def run():
    setup()
    rfm = read_rfm()
    scaled = read_csv(DATA / "rfm_scaled.csv", dtype={"customer_id": "string"})
    require(rfm.customer_id.equals(scaled.customer_id), "Day 8 and Day 10 customer order differs.")
    x = rfm[RFM].to_numpy(dtype=float)
    preprocessor = joblib.load(MODELS / "rfm_preprocessor.joblib")
    x_scaled = preprocessor.transform(x)
    require(np.allclose(x_scaled, scaled[SCALED_RFM]), "Saved scaler differs from Day 10 values.")
    config = json.loads((REPORTS / "day11_selected_k.json").read_text(encoding="utf-8"))
    k, seed, n_init = config["selected_k"], config["random_state"], config["n_init"]
    clusterer = KMeans(n_clusters=k, random_state=seed, n_init=n_init)
    labels = clusterer.fit_predict(x_scaled)
    require(len(np.unique(labels)) == k, "K-Means returned fewer clusters than configured.")
    model = Pipeline([("preprocessor", preprocessor), ("kmeans", clusterer)])
    require(np.array_equal(model.predict(x), labels), "Pipeline predictions differ from fitted labels.")
    joblib.dump(model, MODELS / "kmeans.joblib")
    segmented = rfm.copy()
    segmented["cluster"] = labels
    save_csv(segmented, DATA / "customer_clusters.csv")
    sample = np.random.default_rng(seed).choice(len(x), min(config["silhouette_sample_size"],len(x)), replace=False)
    sample_labels = labels[sample]
    score = silhouette_score(x_scaled[sample], sample_labels) if 1 < len(np.unique(sample_labels)) < len(sample) else np.nan
    metrics = pd.DataFrame([{
        "k": k, "customers": len(x), "inertia": clusterer.inertia_,
        "sampled_silhouette": score,
        "davies_bouldin": davies_bouldin_score(x_scaled, labels),
        "calinski_harabasz": calinski_harabasz_score(x_scaled, labels),
        "smallest_cluster": int(np.bincount(labels).min())
    }])
    save_csv(metrics, REPORTS / "day12_model_metrics.csv")
    centers = pd.DataFrame(np.expm1(preprocessor.named_steps["scaler"].inverse_transform(
        clusterer.cluster_centers_)), columns=["center_recency", "center_frequency", "center_monetary"])
    centers.insert(0, "cluster", range(k))
    save_csv(centers, REPORTS / "day12_cluster_centers.csv")
    pca = PCA(n_components=2)
    coords = pca.fit_transform(x_scaled)
    fig, ax = plt.subplots(figsize=(9, 6))
    for label in range(k):
        mask = labels == label
        ax.scatter(coords[mask, 0], coords[mask, 1], s=9, alpha=.5, label=f"Cluster {label}")
    ax.set(title="K-Means clusters (PCA projection)",
           xlabel=f"PC1 ({pca.explained_variance_ratio_[0]:.1%} variance)",
           ylabel=f"PC2 ({pca.explained_variance_ratio_[1]:.1%} variance)")
    ax.legend(ncol=2, markerscale=2)
    save_fig(fig, "day12_cluster_pca.png")
    print(metrics.to_string(index=False))
    return segmented, metrics

if __name__ == "__main__":
    run()
