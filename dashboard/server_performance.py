"""
dashboard/server_performance.py – Server Performance Analytics page.
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.visualizations import (line_chart, scatter_chart, heatmap,
                                  box_plot, bar_chart, ACCENT, DARK_BG, CARD_BG)
from config import UNDERUTIL_CPU, UNDERUTIL_MEM


def render(metrics: pd.DataFrame, health_df: pd.DataFrame | None):
    st.markdown("## Server Performance Analytics")

    servers = sorted(metrics["server_id"].unique())
    sel = st.selectbox("Select Server", ["All"] + list(servers))

    df = metrics if sel == "All" else metrics[metrics["server_id"] == sel]
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["date"] = df["timestamp"].dt.date

    # ── KPIs ──────────────────────────────────────────────────────────────
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Avg CPU %",     f"{df['cpu_usage_percent'].mean():.1f}%")
    c2.metric("Avg Memory %",  f"{df['memory_usage_percent'].mean():.1f}%")
    c3.metric("Avg Latency",   f"{df['network_latency_ms'].mean():.1f} ms")
    c4.metric("Avg Error Rate",f"{df['error_rate_percent'].mean():.2f}%")

    st.divider()

    # ── Trend charts ──────────────────────────────────────────────────────
    daily = df.groupby("date")[["cpu_usage_percent","memory_usage_percent",
                                 "disk_usage_percent"]].mean().reset_index()
    fig1 = line_chart(daily, "date",
                      ["cpu_usage_percent","memory_usage_percent","disk_usage_percent"],
                      "Daily Resource Utilisation (%)")
    st.plotly_chart(fig1, use_container_width=True)

    col_a, col_b = st.columns(2)
    with col_a:
        lat_daily = df.groupby("date")["network_latency_ms"].mean().reset_index()
        fig2 = line_chart(lat_daily, "date", "network_latency_ms",
                          "Daily Avg Network Latency (ms)")
        st.plotly_chart(fig2, use_container_width=True)

    with col_b:
        fig3 = scatter_chart(df.sample(min(2000, len(df)), random_state=42),
                             "cpu_usage_percent", "memory_usage_percent",
                             color="environment",
                             title="CPU vs Memory Utilisation")
        st.plotly_chart(fig3, use_container_width=True)

    # ── Heatmap: avg CPU by server × hour ─────────────────────────────────
    if sel == "All":
        pivot = (df.groupby(["server_id","hour"])["cpu_usage_percent"]
                 .mean().unstack(fill_value=0).round(1))
        if not pivot.empty:
            fig4 = heatmap(pivot, "CPU Utilisation Heatmap (Server × Hour)")
            st.plotly_chart(fig4, use_container_width=True)

    # ── Underutilised servers ─────────────────────────────────────────────
    st.markdown("### Underutilised Servers")
    srv_avg = metrics.groupby(["server_id","server_name","service_name"]).agg(
        avg_cpu=("cpu_usage_percent","mean"),
        avg_mem=("memory_usage_percent","mean"),
        hourly_cost=("hourly_infrastructure_cost_inr","first"),
    ).reset_index()
    under = srv_avg[(srv_avg["avg_cpu"] < UNDERUTIL_CPU) &
                    (srv_avg["avg_mem"] < UNDERUTIL_MEM)]
    if under.empty:
        st.info("No underutilised servers found with current thresholds.")
    else:
        st.dataframe(under.round(2), use_container_width=True, hide_index=True)

    # ── Health ranking ────────────────────────────────────────────────────
    if health_df is not None:
        st.markdown("### Server Health Ranking")
        cols = ["server_name","service_name","health_score",
                "health_category","top_risk_factor","avg_cpu","avg_mem"]
        show = [c for c in cols if c in health_df.columns]
        st.dataframe(health_df[show].sort_values("health_score"),
                     use_container_width=True, hide_index=True)
