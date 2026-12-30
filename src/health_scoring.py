"""
health_scoring.py
Transparent server health scoring (0–100) with configurable weights.
"""
import pandas as pd
import numpy as np
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import (CLEAN_METRICS, ANOMALY_RESULTS, SERVER_HEALTH, PROC_DIR,
                    HEALTH_WEIGHTS, CPU_CRIT, MEM_CRIT, DISK_CRIT,
                    LATENCY_CRIT, PACKET_CRIT, ERROR_CRIT)

PROC_DIR.mkdir(parents=True, exist_ok=True)

HEALTH_LABELS = {
    (90, 100): "Excellent",
    (75,  89): "Healthy",
    (60,  74): "Warning",
    (40,  59): "High Risk",
    ( 0,  39): "Critical",
}


def _classify(score: float) -> str:
    for (lo, hi), label in HEALTH_LABELS.items():
        if lo <= score <= hi:
            return label
    return "Critical"


def _normalise_metric(value, threshold: float):
    """Returns 0 (worst) to 1 (best). Works with both scalars and Series."""
    return (1.0 - value / (threshold * 1.5)).clip(lower=0.0)


def compute_server_health(metrics: pd.DataFrame,
                          anomaly_df: pd.DataFrame | None = None) -> pd.DataFrame:
    grp = metrics.groupby("server_id").agg(
        server_name   =("server_name",   "first"),
        service_name  =("service_name",  "first"),
        environment   =("environment",   "first"),
        avg_cpu       =("cpu_usage_percent",    "mean"),
        avg_mem       =("memory_usage_percent",  "mean"),
        avg_disk      =("disk_usage_percent",    "mean"),
        avg_latency   =("network_latency_ms",    "mean"),
        avg_packet    =("packet_loss_percent",   "mean"),
        avg_error     =("error_rate_percent",    "mean"),
        incident_count=("incident_status",
                        lambda s: (s.isin(["OPEN","RESOLVED"])).sum()),
        obs_count     =("server_id", "count"),
    ).reset_index()

    if anomaly_df is not None and "if_anomaly" in anomaly_df.columns:
        anom_rate = anomaly_df.groupby("server_id")["if_anomaly"].mean().reset_index()
        anom_rate.columns = ["server_id", "anomaly_rate"]
        grp = grp.merge(anom_rate, on="server_id", how="left")
        grp["anomaly_rate"] = grp["anomaly_rate"].fillna(0)
    else:
        grp["anomaly_rate"] = 0.0

    grp["incident_rate"] = grp["incident_count"] / grp["obs_count"].clip(lower=1)

    w = HEALTH_WEIGHTS
    grp["health_score"] = (
        _normalise_metric(grp["avg_cpu"],     CPU_CRIT)    * w["cpu"]           * 100 +
        _normalise_metric(grp["avg_mem"],     MEM_CRIT)    * w["memory"]        * 100 +
        _normalise_metric(grp["avg_disk"],    DISK_CRIT)   * w["disk"]          * 100 +
        _normalise_metric(grp["avg_latency"], LATENCY_CRIT)* w["latency"]       * 100 +
        _normalise_metric(grp["avg_packet"],  PACKET_CRIT) * w["packet_loss"]   * 100 +
        _normalise_metric(grp["avg_error"],   ERROR_CRIT)  * w["error_rate"]    * 100 +
        (1 - grp["anomaly_rate"])                          * w["anomaly_freq"]  * 100 +
        (1 - grp["incident_rate"].clip(0, 1))              * w["incident_freq"] * 100
    ).clip(0, 100).round(2)

    grp["health_category"] = grp["health_score"].apply(_classify)
    grp["top_risk_factor"] = grp.apply(_top_risk, axis=1)

    grp.to_csv(SERVER_HEALTH, index=False)
    return grp


def _top_risk(row) -> str:
    factors = {
        "High CPU":     row["avg_cpu"],
        "High Memory":  row["avg_mem"],
        "High Disk":    row["avg_disk"],
        "High Latency": row["avg_latency"] / 10,
        "Packet Loss":  row["avg_packet"] * 10,
        "Error Rate":   row["avg_error"] * 5,
    }
    return max(factors, key=factors.get)


if __name__ == "__main__":
    metrics = pd.read_csv(CLEAN_METRICS, low_memory=False)
    anom    = pd.read_csv(ANOMALY_RESULTS) if ANOMALY_RESULTS.exists() else None
    result  = compute_server_health(metrics, anom)
    print(result[["server_id","health_score","health_category","top_risk_factor"]])
