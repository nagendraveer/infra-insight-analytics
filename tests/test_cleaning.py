"""tests/test_cleaning.py"""
import pytest
import pandas as pd
import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def _sample_metrics():
    return pd.DataFrame({
        "timestamp":             ["2024-01-01 00:00", "2024-01-01 00:00",
                                  "2024-01-01 01:00", "2024-01-01 02:00"],
        "server_id":             ["SRV-001","SRV-001","SRV-001","SRV-002"],
        "server_name":           ["server-001","server-001","server-001","server-002"],
        "service_name":          ["API Gateway"]*4,
        "environment":           ["Production","Production","production","Development"],
        "region":                ["us-east-1"]*4,
        "operating_system":      ["Ubuntu 22.04"]*4,
        "cpu_usage_percent":     [50.0, 50.0, 120.0, np.nan],
        "memory_usage_percent":  [60.0, 60.0, 70.0, 55.0],
        "disk_usage_percent":    [40.0, 40.0, 45.0, 50.0],
        "network_latency_ms":    [20.0, 20.0, 25.0, 30.0],
        "network_in_mbps":       [10.0]*4,
        "network_out_mbps":      [5.0]*4,
        "packet_loss_percent":   [0.1]*4,
        "response_time_ms":      [100.0]*4,
        "request_count":         [1000]*4,
        "error_count":           [10]*4,
        "error_rate_percent":    [1.0]*4,
        "active_connections":    [50]*4,
        "disk_io_mbps":          [20.0]*4,
        "server_status":         ["UP"]*4,
        "incident_status":       ["NONE"]*4,
        "incident_id":           [None]*4,
        "downtime_minutes":      [0]*4,
        "hourly_infrastructure_cost_inr": [500]*4,
        "criticality_level":     ["High"]*4,
    })


def test_duplicate_removal():
    from src.data_cleaning import remove_duplicates
    df = _sample_metrics()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    cleaned, n_dup = remove_duplicates(df)
    assert n_dup == 1
    assert len(cleaned) == 3


def test_invalid_percentage_fix():
    from src.data_cleaning import fix_invalid_percentages
    df = _sample_metrics()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    cleaned, n_bad = fix_invalid_percentages(df)
    assert n_bad >= 1
    assert cleaned["cpu_usage_percent"].max() <= 100.0


def test_categorical_standardisation():
    from src.data_cleaning import standardise_categoricals
    df = _sample_metrics()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    cleaned = standardise_categoricals(df)
    assert all(e in {"Production","Development","Testing","Staging"}
               for e in cleaned["environment"].dropna())


def test_missing_value_fill():
    from src.data_cleaning import handle_missing_values
    df = pd.DataFrame({
        "timestamp":   pd.to_datetime(["2024-01-01 00:00","2024-01-01 01:00","2024-01-01 02:00"]),
        "server_id":   ["SRV-001","SRV-001","SRV-001"],
        "server_name": ["server-001"]*3,
        "cpu_usage_percent":    [50.0, np.nan, 55.0],
        "memory_usage_percent": [60.0, 62.0, 64.0],
        "disk_usage_percent":   [40.0, 41.0, 42.0],
        "network_latency_ms":   [20.0, 21.0, 22.0],
        "network_in_mbps":      [10.0]*3,
        "network_out_mbps":     [5.0]*3,
        "packet_loss_percent":  [0.1]*3,
        "response_time_ms":     [100.0]*3,
        "request_count":        [1000]*3,
        "error_count":          [10]*3,
        "error_rate_percent":   [1.0]*3,
        "active_connections":   [50]*3,
        "disk_io_mbps":         [20.0]*3,
        "downtime_minutes":     [0]*3,
    })
    df = df.sort_values(["server_id","timestamp"])
    cleaned = handle_missing_values(df)
    assert cleaned["cpu_usage_percent"].isna().sum() == 0


def test_feature_engineering_columns():
    from src.data_cleaning import engineer_features
    df = _sample_metrics()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values(["server_id","timestamp"])
    result = engineer_features(df)
    for col in ["hour","day","month","is_weekend","is_business_hour",
                "resource_utilization_score","server_health_score","risk_level"]:
        assert col in result.columns, f"Missing column: {col}"


def test_health_score_bounds():
    from src.data_cleaning import engineer_features, handle_missing_values
    df = _sample_metrics()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values(["server_id","timestamp"])
    df = handle_missing_values(df)
    result = engineer_features(df)
    # Drop NaN rows before checking bounds (NaN from single-server groups is acceptable)
    scores = result["server_health_score"].dropna()
    assert scores.between(0, 100).all()
