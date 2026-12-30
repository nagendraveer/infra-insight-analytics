"""
exploratory_analysis.py
EDA helper functions used by both the notebook and the dashboard.
"""
import pandas as pd
import numpy as np
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import CLEAN_METRICS, RAW_INCIDENTS


def load_metrics(path=CLEAN_METRICS) -> pd.DataFrame:
    df = pd.read_csv(path, low_memory=False)
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    return df


def load_incidents(path=RAW_INCIDENTS) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["incident_start"] = pd.to_datetime(df["incident_start"], errors="coerce")
    df["incident_end"]   = pd.to_datetime(df["incident_end"],   errors="coerce")
    return df


def hourly_avg(df: pd.DataFrame, col: str) -> pd.DataFrame:
    return df.groupby("hour")[col].mean().reset_index()


def daily_trend(df: pd.DataFrame, col: str) -> pd.DataFrame:
    df2 = df.copy()
    df2["date"] = df2["timestamp"].dt.date
    return df2.groupby("date")[col].mean().reset_index()


def service_summary(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby("service_name").agg(
        avg_cpu      =("cpu_usage_percent",    "mean"),
        avg_mem      =("memory_usage_percent",  "mean"),
        avg_latency  =("network_latency_ms",    "mean"),
        avg_error    =("error_rate_percent",    "mean"),
        total_records=("server_id",             "count"),
    ).round(2).reset_index()


def environment_summary(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby("environment").agg(
        avg_cpu     =("cpu_usage_percent",    "mean"),
        avg_mem     =("memory_usage_percent",  "mean"),
        avg_latency =("network_latency_ms",    "mean"),
        incident_pct=("incident_status",
                      lambda s: (s.isin(["OPEN","RESOLVED"])).mean() * 100),
    ).round(2).reset_index()


def top_servers_by_downtime(incidents: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    return (incidents.groupby("server_id")["duration_minutes"]
            .sum().nlargest(n).reset_index()
            .rename(columns={"duration_minutes": "total_downtime_min"}))


def incident_category_counts(incidents: pd.DataFrame) -> pd.DataFrame:
    return incidents["incident_category"].value_counts().reset_index()


def weekly_failure_pattern(incidents: pd.DataFrame) -> pd.DataFrame:
    inc = incidents.copy()
    inc["dow"] = pd.to_datetime(inc["incident_start"], errors="coerce").dt.dayofweek
    return inc.groupby("dow").size().reset_index(name="incident_count")
