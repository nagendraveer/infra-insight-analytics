"""tests/test_anomalies.py"""
import pytest
import pandas as pd
import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def _sample_features():
    rng = np.random.default_rng(42)
    n = 200
    df = pd.DataFrame({
        "cpu_usage_percent":    rng.uniform(20, 60, n),
        "memory_usage_percent": rng.uniform(30, 70, n),
        "disk_usage_percent":   rng.uniform(20, 50, n),
        "network_latency_ms":   rng.uniform(10, 80, n),
        "packet_loss_percent":  rng.uniform(0, 1, n),
        "response_time_ms":     rng.uniform(50, 200, n),
        "request_count":        rng.integers(100, 5000, n),
        "error_rate_percent":   rng.uniform(0, 2, n),
        "active_connections":   rng.integers(10, 200, n),
    })
    # Inject 5 obvious anomalies
    df.loc[0:4, "cpu_usage_percent"] = 99.0
    df.loc[0:4, "memory_usage_percent"] = 99.0
    return df


def test_isolation_forest_output_shape():
    from src.anomaly_detection import train_isolation_forest
    df = _sample_features()
    model, scaler = train_isolation_forest(df.values)
    from sklearn.preprocessing import StandardScaler
    X_scaled = scaler.transform(df.values)
    labels = model.predict(X_scaled)
    assert len(labels) == len(df)
    assert set(labels).issubset({1, -1})


def test_zscore_detection():
    from src.anomaly_detection import detect_zscore
    df = _sample_features()
    flags = detect_zscore(None, df)
    assert len(flags) == len(df)
    assert flags.sum() >= 1  # at least the injected anomalies


def test_iqr_detection():
    from src.anomaly_detection import detect_iqr
    df = _sample_features()
    flags = detect_iqr(df)
    assert len(flags) == len(df)
    assert flags.sum() >= 1


def test_anomaly_percentage_reasonable():
    from src.anomaly_detection import train_isolation_forest
    from sklearn.preprocessing import StandardScaler
    df = _sample_features()
    model, scaler = train_isolation_forest(df.values)
    X_scaled = scaler.transform(df.values)
    labels = (model.predict(X_scaled) == -1).astype(int)
    pct = labels.mean() * 100
    assert 1 <= pct <= 20  # reasonable anomaly percentage
