"""
statistical_analysis.py
Pearson/Spearman correlations, Z-scores, IQR analysis, hypothesis tests.
"""
import pandas as pd
import numpy as np
from scipy import stats
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import CLEAN_METRICS, ZSCORE_THRESHOLD, IQR_MULTIPLIER

METRIC_COLS = [
    "cpu_usage_percent", "memory_usage_percent", "disk_usage_percent",
    "network_latency_ms", "packet_loss_percent", "response_time_ms",
    "error_rate_percent", "active_connections",
]


def load(path=CLEAN_METRICS) -> pd.DataFrame:
    return pd.read_csv(path, low_memory=False)


def descriptive_stats(df: pd.DataFrame) -> pd.DataFrame:
    cols = [c for c in METRIC_COLS if c in df.columns]
    desc = df[cols].describe(percentiles=[.25, .5, .75, .95, .99]).T
    desc["skewness"] = df[cols].skew()
    desc["kurtosis"] = df[cols].kurt()
    desc["iqr"]      = df[cols].quantile(0.75) - df[cols].quantile(0.25)
    return desc.round(4)


def pearson_correlation(df: pd.DataFrame) -> pd.DataFrame:
    cols = [c for c in METRIC_COLS if c in df.columns]
    return df[cols].corr(method="pearson").round(4)


def spearman_correlation(df: pd.DataFrame) -> pd.DataFrame:
    cols = [c for c in METRIC_COLS if c in df.columns]
    return df[cols].corr(method="spearman").round(4)


def zscore_outliers(df: pd.DataFrame, col: str,
                    threshold: float = ZSCORE_THRESHOLD) -> pd.Series:
    s = df[col].dropna()
    z = np.abs(stats.zscore(s))
    return pd.Series(z > threshold, index=s.index).reindex(df.index, fill_value=False)


def iqr_outliers(df: pd.DataFrame, col: str,
                 multiplier: float = IQR_MULTIPLIER) -> pd.Series:
    q1, q3 = df[col].quantile(0.25), df[col].quantile(0.75)
    iqr = q3 - q1
    return (df[col] < q1 - multiplier * iqr) | (df[col] > q3 + multiplier * iqr)


def incident_vs_normal(df: pd.DataFrame) -> pd.DataFrame:
    """Mann-Whitney U test comparing metrics during incidents vs normal."""
    if "incident_status" not in df.columns:
        return pd.DataFrame()
    inc  = df[df["incident_status"].isin(["OPEN", "RESOLVED"])]
    norm = df[df["incident_status"] == "NONE"]
    rows = []
    for col in METRIC_COLS:
        if col not in df.columns:
            continue
        a, b = inc[col].dropna(), norm[col].dropna()
        if len(a) < 5 or len(b) < 5:
            continue
        stat, p = stats.mannwhitneyu(a, b, alternative="two-sided")
        rows.append({
            "metric":          col,
            "incident_median": round(a.median(), 3),
            "normal_median":   round(b.median(), 3),
            "u_statistic":     round(stat, 2),
            "p_value":         round(p, 6),
            "significant":     p < 0.05,
        })
    return pd.DataFrame(rows)


def rolling_stats(df: pd.DataFrame, col: str,
                  window: int = 24) -> pd.DataFrame:
    s = df.sort_values("timestamp")[col]
    return pd.DataFrame({
        "rolling_mean": s.rolling(window, min_periods=1).mean(),
        "rolling_std":  s.rolling(window, min_periods=1).std(),
    })


if __name__ == "__main__":
    df = load()
    print(descriptive_stats(df))
    print("\nIncident vs Normal:")
    print(incident_vs_normal(df))
