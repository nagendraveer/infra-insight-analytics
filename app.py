"""
app.py – InfraInsight Streamlit Dashboard entry point.
Run: streamlit run app.py
"""
import streamlit as st
import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config import (CLEAN_METRICS, RAW_INCIDENTS, ANOMALY_RESULTS,
                    SERVER_HEALTH, RAW_DEPS)

# ── Page config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="InfraInsight",
    page_icon="🖥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
    [data-testid="stAppViewContainer"] { background-color: #0d1117; }
    [data-testid="stSidebar"]          { background-color: #161b22; }
    [data-testid="metric-container"]   {
        background-color: #21262d;
        border: 1px solid #30363d;
        border-radius: 8px;
        padding: 12px;
    }
    h1,h2,h3,h4 { color: #c9d1d9; }
    .stDataFrame { background-color: #161b22; }
    div[data-testid="stMetricValue"] { color: #00b4d8; font-size: 1.4rem; }
</style>
""", unsafe_allow_html=True)


# ── Data loading with caching ──────────────────────────────────────────────
@st.cache_data(show_spinner="Loading metrics …")
def load_metrics():
    if not CLEAN_METRICS.exists():
        return pd.DataFrame()
    df = pd.read_csv(CLEAN_METRICS, low_memory=False)
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    return df


@st.cache_data(show_spinner="Loading incidents …")
def load_incidents():
    if not RAW_INCIDENTS.exists():
        return pd.DataFrame()
    df = pd.read_csv(RAW_INCIDENTS)
    df["incident_start"] = pd.to_datetime(df["incident_start"], errors="coerce")
    df["incident_end"]   = pd.to_datetime(df["incident_end"],   errors="coerce")
    return df


@st.cache_data(show_spinner="Loading anomaly results …")
def load_anomalies():
    if not ANOMALY_RESULTS.exists():
        return None
    return pd.read_csv(ANOMALY_RESULTS)


@st.cache_data(show_spinner="Loading health scores …")
def load_health():
    if not SERVER_HEALTH.exists():
        return None
    return pd.read_csv(SERVER_HEALTH)


# ── Sidebar ────────────────────────────────────────────────────────────────
def sidebar_filters(metrics: pd.DataFrame, incidents: pd.DataFrame):
    st.sidebar.markdown("# InfraInsight")
    st.sidebar.markdown("**IT Infrastructure Analytics**")
    st.sidebar.markdown("---")
    st.sidebar.markdown("### Global Filters")

    if metrics.empty:
        return metrics, incidents

    min_date = metrics["timestamp"].min().date()
    max_date = metrics["timestamp"].max().date()
    date_range = st.sidebar.date_input(
        "Date Range", value=(min_date, max_date),
        min_value=min_date, max_value=max_date)

    envs = ["All"] + sorted(metrics["environment"].dropna().unique().tolist())
    env  = st.sidebar.selectbox("Environment", envs)

    svcs = ["All"] + sorted(metrics["service_name"].dropna().unique().tolist())
    svc  = st.sidebar.selectbox("Service", svcs)

    srvs = ["All"] + sorted(metrics["server_name"].dropna().unique().tolist())
    srv  = st.sidebar.selectbox("Server", srvs)

    sevs = ["All"] + sorted(incidents["severity"].dropna().unique().tolist()) \
        if not incidents.empty else ["All"]
    sev  = st.sidebar.selectbox("Incident Severity", sevs)

    if st.sidebar.button("Reset Filters"):
        st.cache_data.clear()
        st.rerun()

    # Apply filters
    m = metrics.copy()
    i = incidents.copy()

    if len(date_range) == 2:
        start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
        m = m[(m["timestamp"] >= start) & (m["timestamp"] <= end)]
        if not i.empty:
            i = i[(i["incident_start"] >= start) & (i["incident_start"] <= end)]

    if env != "All":
        m = m[m["environment"] == env]
    if svc != "All":
        m = m[m["service_name"] == svc]
        if not i.empty:
            i = i[i["service_name"] == svc]
    if srv != "All":
        m = m[m["server_name"] == srv]
        if not i.empty and "server_id" in i.columns:
            srv_id = metrics[metrics["server_name"] == srv]["server_id"].iloc[0] \
                if not metrics[metrics["server_name"] == srv].empty else None
            if srv_id:
                i = i[i["server_id"] == srv_id]
    if sev != "All" and not i.empty:
        i = i[i["severity"] == sev]

    st.sidebar.markdown("---")
    st.sidebar.caption(f"Filtered: {len(m):,} metric records | {len(i):,} incidents")
    st.sidebar.caption("Synthetic Historical Dataset")

    return m, i


# ── Navigation ─────────────────────────────────────────────────────────────
PAGES = [
    "Executive Overview",
    "Server Performance",
    "Failure & Downtime",
    "Anomaly Detection",
    "Dependency Analytics",
    "Business Impact",
    "Failure Simulator",
    "Data Explorer",
]

page = st.sidebar.radio("Navigation", PAGES)


# ── Main ───────────────────────────────────────────────────────────────────
def main():
    metrics   = load_metrics()
    incidents = load_incidents()
    anomalies = load_anomalies()
    health    = load_health()

    if metrics.empty:
        st.error("No data found. Please run: `python run_pipeline.py`")
        st.code("python run_pipeline.py")
        return

    metrics_f, incidents_f = sidebar_filters(metrics, incidents)

    if metrics_f.empty:
        st.warning("No data matches the current filters. Please adjust the filters.")
        return

    if page == "Executive Overview":
        from dashboard.overview import render
        render(metrics_f, incidents_f, anomalies, health)

    elif page == "Server Performance":
        from dashboard.server_performance import render
        render(metrics_f, health)

    elif page == "Failure & Downtime":
        from dashboard.failure_analysis import render
        render(metrics_f, incidents_f)

    elif page == "Anomaly Detection":
        from dashboard.anomaly_dashboard import render
        render(anomalies)

    elif page == "Dependency Analytics":
        from dashboard.dependency_dashboard import render
        render(incidents_f)

    elif page == "Business Impact":
        from dashboard.business_dashboard import render
        render(metrics_f, incidents_f)

    elif page == "Failure Simulator":
        from dashboard.simulator import render
        render()

    elif page == "Data Explorer":
        from dashboard.data_explorer import render
        render(metrics_f, incidents_f, anomalies, health)


if __name__ == "__main__":
    main()
