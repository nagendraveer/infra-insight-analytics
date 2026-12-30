"""
dashboard/anomaly_dashboard.py – Anomaly Detection page.
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.anomaly_detection import evaluate
from src.visualizations import (anomaly_timeseries, histogram, bar_chart,
                                  ACCENT, RED, ORANGE, GREEN, DARK_BG,
                                  CARD_BG, TEXT_COLOR)


def render(anomaly_df: pd.DataFrame):
    st.markdown("## Anomaly Detection")

    if anomaly_df is None or anomaly_df.empty:
        st.warning("Anomaly results not found. Run the pipeline first.")
        return

    total   = len(anomaly_df)
    n_if    = int(anomaly_df["if_anomaly"].sum())
    n_z     = int(anomaly_df["zscore_anomaly"].sum())
    n_iqr   = int(anomaly_df["iqr_anomaly"].sum())
    n_ens   = int(anomaly_df["ensemble_anomaly"].sum())

    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Isolation Forest",  f"{n_if:,}  ({n_if/total*100:.2f}%)")
    c2.metric("Z-Score",           f"{n_z:,}  ({n_z/total*100:.2f}%)")
    c3.metric("IQR",               f"{n_iqr:,} ({n_iqr/total*100:.2f}%)")
    c4.metric("Ensemble (≥2/3)",   f"{n_ens:,} ({n_ens/total*100:.2f}%)")

    st.divider()

    # ── Anomaly time-series ────────────────────────────────────────────────
    adf = anomaly_df.copy()
    adf["timestamp"] = pd.to_datetime(adf["timestamp"], errors="coerce")
    adf = adf.sort_values("timestamp")

    # Merge back a metric column for visualisation
    from config import CLEAN_METRICS
    try:
        metrics = pd.read_csv(CLEAN_METRICS, usecols=["timestamp","server_id",
                              "cpu_usage_percent"], low_memory=False)
        metrics["timestamp"] = pd.to_datetime(metrics["timestamp"], errors="coerce")
        adf = adf.merge(metrics, on=["timestamp","server_id"], how="left")
    except Exception:
        adf["cpu_usage_percent"] = 50.0

    fig1 = anomaly_timeseries(adf, "cpu_usage_percent", "ensemble_anomaly")
    st.plotly_chart(fig1, use_container_width=True)

    # ── Score distribution ─────────────────────────────────────────────────
    col_a, col_b = st.columns(2)
    with col_a:
        fig2 = histogram(anomaly_df, "if_score", "Isolation Forest Score Distribution")
        st.plotly_chart(fig2, use_container_width=True)

    with col_b:
        svc_anom = (anomaly_df[anomaly_df["ensemble_anomaly"]==1]
                    .groupby("service_name").size()
                    .reset_index(name="anomaly_count")
                    .sort_values("anomaly_count", ascending=False).head(10))
        fig3 = bar_chart(svc_anom, "anomaly_count", "service_name",
                         "Anomalies by Service", orientation="h")
        st.plotly_chart(fig3, use_container_width=True)

    # ── Method comparison ──────────────────────────────────────────────────
    st.markdown("### Method Comparison")
    comp = pd.DataFrame({
        "Method":  ["Isolation Forest","Z-Score","IQR","Ensemble"],
        "Anomalies": [n_if, n_z, n_iqr, n_ens],
        "Pct":     [n_if/total*100, n_z/total*100,
                    n_iqr/total*100, n_ens/total*100],
    })
    st.dataframe(comp.round(3), use_container_width=True, hide_index=True)

    # ── Evaluation metrics ─────────────────────────────────────────────────
    if "proxy_label" in anomaly_df.columns:
        st.markdown("### Model Evaluation (vs Proxy Labels)")
        ev = evaluate(anomaly_df)
        rows = []
        for method, vals in ev.items():
            rows.append({"Method": method, "Precision": vals["precision"],
                         "Recall": vals["recall"], "F1": vals["f1"]})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        st.caption("Proxy labels: server_status=DOWN or incident_status in OPEN/RESOLVED. "
                   "These are not ground-truth anomaly labels.")

    st.markdown("### Methodology")
    st.info(
        "**Isolation Forest** isolates anomalies by randomly partitioning features. "
        "Anomalies require fewer splits and receive lower scores. "
        "Trained on the first 70% of chronologically ordered data. "
        "**Z-Score** flags observations >3 standard deviations from the mean. "
        "**IQR** flags observations outside Q1−1.5×IQR or Q3+1.5×IQR. "
        "The **Ensemble** method flags a record as anomalous when at least 2 of 3 methods agree."
    )
