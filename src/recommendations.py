"""
recommendations.py
Rule-based recommendation engine. All findings are derived from the dataset.
"""
import pandas as pd
import numpy as np
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import (CPU_WARN, CPU_CRIT, MEM_WARN, MEM_CRIT,
                    DISK_WARN, DISK_CRIT, LATENCY_WARN, LATENCY_CRIT,
                    PACKET_WARN, ERROR_WARN, UNDERUTIL_CPU, UNDERUTIL_MEM)


def generate(metrics: pd.DataFrame,
             incidents: pd.DataFrame,
             health_df: pd.DataFrame,
             dep_criticality: pd.DataFrame | None = None) -> pd.DataFrame:
    recs = []

    srv_grp = metrics.groupby("server_id").agg(
        server_name  =("server_name",  "first"),
        service_name =("service_name", "first"),
        avg_cpu      =("cpu_usage_percent",    "mean"),
        avg_mem      =("memory_usage_percent",  "mean"),
        avg_disk     =("disk_usage_percent",    "mean"),
        avg_latency  =("network_latency_ms",    "mean"),
        avg_packet   =("packet_loss_percent",   "mean"),
        avg_error    =("error_rate_percent",    "mean"),
    ).reset_index()

    for _, row in srv_grp.iterrows():
        srv = row["server_name"]
        svc = row["service_name"]

        if row["avg_cpu"] > CPU_CRIT:
            recs.append(_rec("High", srv, "CPU Usage",
                             f"{row['avg_cpu']:.1f}%",
                             "Review workload distribution or scale horizontally.",
                             "Reduce CPU-related failures by ~30%"))
        elif row["avg_cpu"] > CPU_WARN:
            recs.append(_rec("Medium", srv, "CPU Usage",
                             f"{row['avg_cpu']:.1f}%",
                             "Monitor CPU trend; plan capacity review.",
                             "Prevent future CPU saturation"))

        if row["avg_mem"] > MEM_CRIT:
            recs.append(_rec("High", srv, "Memory Usage",
                             f"{row['avg_mem']:.1f}%",
                             "Investigate memory leaks; consider memory upgrade.",
                             "Reduce OOM-related incidents"))
        if row["avg_disk"] > DISK_CRIT:
            recs.append(_rec("Critical", srv, "Disk Usage",
                             f"{row['avg_disk']:.1f}%",
                             "Immediate storage cleanup or capacity expansion required.",
                             "Prevent disk-full failures"))
        if row["avg_latency"] > LATENCY_CRIT:
            recs.append(_rec("High", srv, "Network Latency",
                             f"{row['avg_latency']:.1f} ms",
                             "Investigate network path; check for congestion.",
                             "Improve response time"))
        if row["avg_error"] > ERROR_WARN:
            recs.append(_rec("Medium", srv, "Error Rate",
                             f"{row['avg_error']:.2f}%",
                             "Review application logs for recurring errors.",
                             "Reduce user-facing errors"))
        if row["avg_cpu"] < UNDERUTIL_CPU and row["avg_mem"] < UNDERUTIL_MEM:
            recs.append(_rec("Low", srv, "Underutilisation",
                             f"CPU {row['avg_cpu']:.1f}% / MEM {row['avg_mem']:.1f}%",
                             "Consider right-sizing or consolidating this server.",
                             "Reduce infrastructure cost by ~40%"))

    # MTTR-based recommendations
    if not incidents.empty and "duration_minutes" in incidents.columns:
        high_mttr = incidents.groupby("service_name")["duration_minutes"].mean()
        for svc, avg_dur in high_mttr.items():
            if avg_dur > 120:
                recs.append(_rec("High", svc, "MTTR",
                                 f"{avg_dur:.0f} min avg recovery",
                                 "Improve runbooks and automate recovery procedures.",
                                 "Reduce MTTR by 50%"))

    # Dependency blast radius
    if dep_criticality is not None and not dep_criticality.empty:
        for _, row in dep_criticality.head(3).iterrows():
            if row["blast_radius_count"] >= 3:
                recs.append(_rec("High", row["service"],
                                 "Dependency Blast Radius",
                                 f"{row['blast_radius_count']} services affected",
                                 "Implement redundancy and circuit breakers.",
                                 "Reduce cascading failure risk"))

    df = pd.DataFrame(recs)
    if df.empty:
        return df
    priority_order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    df["_order"] = df["priority"].map(priority_order)
    return df.sort_values("_order").drop(columns="_order").reset_index(drop=True)


def _rec(priority, resource, metric, value, action, benefit):
    return {
        "priority":         priority,
        "affected_resource": resource,
        "metric":           metric,
        "observed_value":   value,
        "recommended_action": action,
        "estimated_benefit": benefit,
    }
