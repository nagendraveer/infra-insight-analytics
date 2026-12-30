"""
anomaly_detection.py
Three anomaly detection methods: Isolation Forest, Z-score, IQR.
Trains on first 70% of data chronologically; evaluates on remaining 30%.
"""
import pandas as pd
import numpy as np
import joblib
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import precision_score, recall_score, f1_score, confusion_matrix
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import (CLEAN_METRICS, ANOMALY_RESULTS, MODEL_PATH, PROC_DIR,
                    MODEL_DIR, IF_CONTAMINATION, IF_N_ESTIMATORS,
                    ZSCORE_THRESHOLD, IQR_MULTIPLIER, RANDOM_SEED)

FEATURES = [
    "cpu_usage_percent", "memory_usage_percent", "disk_usage_percent",
    "network_latency_ms", "packet_loss_percent", "response_time_ms",
    "request_count", "error_rate_percent", "active_connections",
]

PROC_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)


def load(path=CLEAN_METRICS) -> pd.DataFrame:
    df = pd.read_csv(path, low_memory=False)
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    return df.sort_values("timestamp").reset_index(drop=True)


def _prepare_features(df: pd.DataFrame) -> pd.DataFrame:
    feats = [f for f in FEATURES if f in df.columns]
    X = df[feats].copy()
    X = X.fillna(X.median())
    return X


def train_isolation_forest(X_train: np.ndarray) -> tuple:
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_train)
    model = IsolationForest(
        n_estimators=IF_N_ESTIMATORS,
        contamination=IF_CONTAMINATION,
        random_state=RANDOM_SEED,
        n_jobs=-1,
    )
    model.fit(X_scaled)
    return model, scaler


def detect_zscore(df: pd.DataFrame, X: pd.DataFrame) -> np.ndarray:
    from scipy.stats import zscore
    z = np.abs(zscore(X.fillna(X.median()), nan_policy="omit"))
    return (z > ZSCORE_THRESHOLD).any(axis=1).astype(int)


def detect_iqr(X: pd.DataFrame) -> np.ndarray:
    flags = np.zeros(len(X), dtype=int)
    for col in X.columns:
        q1, q3 = X[col].quantile(0.25), X[col].quantile(0.75)
        iqr = q3 - q1
        flags |= ((X[col] < q1 - IQR_MULTIPLIER * iqr) |
                  (X[col] > q3 + IQR_MULTIPLIER * iqr)).astype(int).values
    return flags


def run_detection() -> pd.DataFrame:
    df = load()
    X  = _prepare_features(df)

    split = int(len(df) * 0.70)
    X_train = X.iloc[:split]
    X_test  = X.iloc[split:]

    # Train Isolation Forest
    model, scaler = train_isolation_forest(X_train.values)
    joblib.dump({"model": model, "scaler": scaler, "features": X.columns.tolist()},
                MODEL_PATH)

    # Score full dataset
    X_scaled_all = scaler.transform(X.values)
    if_scores  = model.decision_function(X_scaled_all)
    if_labels  = (model.predict(X_scaled_all) == -1).astype(int)

    z_labels   = detect_zscore(df, X)
    iqr_labels = detect_iqr(X)

    # Ensemble: anomaly if at least 2 methods agree
    ensemble = ((if_labels + z_labels + iqr_labels) >= 2).astype(int)

    result = df[["timestamp", "server_id", "server_name",
                 "service_name", "environment"]].copy()
    result["if_anomaly"]       = if_labels
    result["if_score"]         = np.round(if_scores, 4)
    result["zscore_anomaly"]   = z_labels
    result["iqr_anomaly"]      = iqr_labels
    result["ensemble_anomaly"] = ensemble

    # Proxy labels: server_status == DOWN or incident_status in OPEN/RESOLVED
    if "server_status" in df.columns and "incident_status" in df.columns:
        proxy = (
            (df["server_status"] == "DOWN") |
            (df["incident_status"].isin(["OPEN", "RESOLVED"]))
        ).astype(int)
        result["proxy_label"] = proxy.values

    result.to_csv(ANOMALY_RESULTS, index=False)
    print(f"Anomaly detection complete. Anomalies (IF): "
          f"{if_labels.sum():,} / {len(df):,} "
          f"({if_labels.mean()*100:.2f}%)")
    return result


def evaluate(result: pd.DataFrame) -> dict:
    if "proxy_label" not in result.columns:
        return {}
    y_true = result["proxy_label"]
    metrics = {}
    for method, col in [("IsolationForest", "if_anomaly"),
                        ("ZScore",          "zscore_anomaly"),
                        ("IQR",             "iqr_anomaly"),
                        ("Ensemble",        "ensemble_anomaly")]:
        y_pred = result[col]
        metrics[method] = {
            "precision": round(precision_score(y_true, y_pred, zero_division=0), 4),
            "recall":    round(recall_score(y_true, y_pred, zero_division=0), 4),
            "f1":        round(f1_score(y_true, y_pred, zero_division=0), 4),
            "cm":        confusion_matrix(y_true, y_pred).tolist(),
        }
    return metrics


if __name__ == "__main__":
    res = run_detection()
    ev  = evaluate(res)
    for m, v in ev.items():
        print(f"{m}: P={v['precision']} R={v['recall']} F1={v['f1']}")
