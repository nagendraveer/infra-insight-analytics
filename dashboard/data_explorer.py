"""
dashboard/data_explorer.py – Data Explorer page.
"""
import streamlit as st
import pandas as pd
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import RAW_METRICS, CLEAN_METRICS, RAW_INCIDENTS


def _download_csv(df: pd.DataFrame, filename: str):
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button(f"Download {filename}", csv,
                       file_name=filename, mime="text/csv")


def _download_excel(dfs: dict, filename: str):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        for sheet, df in dfs.items():
            df.to_excel(writer, sheet_name=sheet[:31], index=False)
    st.download_button("Download Excel Report", buf.getvalue(),
                       file_name=filename,
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


def render(metrics: pd.DataFrame, incidents: pd.DataFrame,
           anomaly_df: pd.DataFrame | None, health_df: pd.DataFrame | None):
    st.markdown("## Data Explorer")

    tab1, tab2, tab3, tab4 = st.tabs(
        ["Metrics", "Incidents", "Anomalies", "Data Quality"])

    with tab1:
        st.markdown(f"**Cleaned Metrics** – {len(metrics):,} rows × {len(metrics.columns)} cols")
        search = st.text_input("Search server / service", key="m_search")
        df_show = metrics
        if search:
            mask = (metrics["server_name"].str.contains(search, case=False, na=False) |
                    metrics["service_name"].str.contains(search, case=False, na=False))
            df_show = metrics[mask]
        st.dataframe(df_show.head(500), use_container_width=True, hide_index=True)
        _download_csv(df_show, "cleaned_metrics.csv")

    with tab2:
        st.markdown(f"**Incidents** – {len(incidents):,} rows")
        sev_filter = st.multiselect("Filter by Severity",
                                    incidents["severity"].unique().tolist(),
                                    default=incidents["severity"].unique().tolist(),
                                    key="sev_filter")
        inc_show = incidents[incidents["severity"].isin(sev_filter)]
        st.dataframe(inc_show.head(500), use_container_width=True, hide_index=True)
        _download_csv(inc_show, "incidents.csv")

    with tab3:
        if anomaly_df is not None:
            st.markdown(f"**Anomaly Results** – {len(anomaly_df):,} rows")
            st.dataframe(anomaly_df.head(500), use_container_width=True, hide_index=True)
            _download_csv(anomaly_df, "anomaly_results.csv")
        else:
            st.info("Anomaly results not available.")

    with tab4:
        st.markdown("### Summary Statistics")
        num_cols = metrics.select_dtypes(include="number").columns.tolist()
        st.dataframe(metrics[num_cols].describe().round(3),
                     use_container_width=True)

        st.markdown("### Missing Values")
        mv = metrics.isna().sum().reset_index()
        mv.columns = ["column","missing_count"]
        mv["missing_pct"] = (mv["missing_count"] / len(metrics) * 100).round(3)
        st.dataframe(mv[mv["missing_count"] > 0], use_container_width=True, hide_index=True)

        st.markdown("### Download Full Excel Report")
        sheets = {"Metrics": metrics.head(5000),
                  "Incidents": incidents}
        if anomaly_df is not None:
            sheets["Anomalies"] = anomaly_df.head(5000)
        if health_df is not None:
            sheets["ServerHealth"] = health_df
        _download_excel(sheets, "infrasight_report.xlsx")
