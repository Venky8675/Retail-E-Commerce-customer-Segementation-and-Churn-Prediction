from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
MODELS = ROOT / "models"
RFM = ["recency", "frequency", "monetary"]
LOG_RFM = ["log_recency", "log_frequency", "log_monetary"]
SCALED_RFM = ["scaled_recency", "scaled_frequency", "scaled_monetary"]
SEED = 42

def setup():
    for path in (DATA, REPORTS, FIGURES, MODELS):
        path.mkdir(parents=True, exist_ok=True)

def read_csv(path, **kwargs):
    if not path.is_file():
        raise FileNotFoundError(f"Missing input: {path}. Complete the preceding day first.")
    return pd.read_csv(path, **kwargs)

def require(condition, message):
    if not bool(condition):
        raise ValueError(message)

def validate_rfm(df):
    require(len(df) > 0, "RFM dataset is empty.")
    require(df["customer_id"].notna().all(), "Missing customer IDs.")
    require(df["customer_id"].is_unique, "Duplicate customer IDs.")
    values = df[RFM].to_numpy(dtype=float)
    require(np.isfinite(values).all(), "RFM contains missing or infinite values.")
    require((values > 0).all(), "RFM values must be positive.")
    for col in ("recency", "frequency"):
        require((df[col] % 1 == 0).all(), f"{col} must be an integer.")
    return df

def save_csv(df, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    print(f"Saved {path.relative_to(ROOT)} ({len(df):,} rows)")

def save_fig(fig, filename):
    import matplotlib.pyplot as plt
    path = FIGURES / filename
    fig.tight_layout()
    fig.savefig(path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Saved {path.relative_to(ROOT)}")

def read_rfm():
    return validate_rfm(read_csv(DATA / "rfm_features.csv", dtype={"customer_id": "string"}))
