"""
visualizations.py
Reusable Plotly chart builders for the dashboard.
"""
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

DARK_BG    = "#0d1117"
CARD_BG    = "#161b22"
ACCENT     = "#00b4d8"
ACCENT2    = "#0077b6"
GREEN      = "#2ecc71"
ORANGE     = "#f39c12"
RED        = "#e74c3c"
GRAY       = "#8b949e"
TEXT_COLOR = "#c9d1d9"

LAYOUT_BASE = dict(
    paper_bgcolor=DARK_BG,
    plot_bgcolor=CARD_BG,
    font=dict(color=TEXT_COLOR, family="Inter, sans-serif", size=12),
    margin=dict(l=40, r=20, t=50, b=40),
)


def _apply(fig: go.Figure, title: str = "") -> go.Figure:
    fig.update_layout(**LAYOUT_BASE, title=dict(text=title, font=dict(size=14)))
    fig.update_xaxes(gridcolor="#21262d", zerolinecolor="#21262d")
    fig.update_yaxes(gridcolor="#21262d", zerolinecolor="#21262d")
    return fig


def line_chart(df: pd.DataFrame, x: str, y: str | list,
               title: str = "", labels: dict = None) -> go.Figure:
    fig = px.line(df, x=x, y=y, labels=labels or {}, color_discrete_sequence=[ACCENT, ACCENT2, GREEN])
    return _apply(fig, title)


def bar_chart(df: pd.DataFrame, x: str, y: str,
              title: str = "", color: str = ACCENT,
              orientation: str = "v") -> go.Figure:
    fig = px.bar(df, x=x, y=y, orientation=orientation,
                 color_discrete_sequence=[color])
    return _apply(fig, title)


def scatter_chart(df: pd.DataFrame, x: str, y: str,
                  color: str = None, title: str = "") -> go.Figure:
    kwargs = dict(color=color) if color and color in df.columns else {}
    fig = px.scatter(df, x=x, y=y, **kwargs,
                     color_discrete_sequence=[ACCENT, ORANGE, RED, GREEN])
    return _apply(fig, title)


def heatmap(matrix: pd.DataFrame, title: str = "") -> go.Figure:
    fig = go.Figure(go.Heatmap(
        z=matrix.values, x=matrix.columns.tolist(),
        y=matrix.index.tolist(), colorscale="Blues",
        text=matrix.round(2).values, texttemplate="%{text}",
    ))
    return _apply(fig, title)


def donut_chart(labels: list, values: list, title: str = "") -> go.Figure:
    colors = [RED, ORANGE, ACCENT, GREEN, GRAY]
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=0.55,
        marker=dict(colors=colors[:len(labels)]),
    ))
    return _apply(fig, title)


def box_plot(df: pd.DataFrame, x: str, y: str, title: str = "") -> go.Figure:
    fig = px.box(df, x=x, y=y, color_discrete_sequence=[ACCENT])
    return _apply(fig, title)


def histogram(df: pd.DataFrame, col: str, title: str = "") -> go.Figure:
    fig = px.histogram(df, x=col, nbins=50,
                       color_discrete_sequence=[ACCENT])
    return _apply(fig, title)


def gauge(value: float, title: str = "",
          min_val: float = 0, max_val: float = 100) -> go.Figure:
    color = GREEN if value >= 75 else (ORANGE if value >= 50 else RED)
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        title={"text": title, "font": {"color": TEXT_COLOR}},
        gauge={
            "axis": {"range": [min_val, max_val],
                     "tickcolor": TEXT_COLOR},
            "bar":  {"color": color},
            "bgcolor": CARD_BG,
            "steps": [
                {"range": [0, 40],  "color": "#3d0000"},
                {"range": [40, 60], "color": "#3d2000"},
                {"range": [60, 75], "color": "#3d3d00"},
                {"range": [75, 100],"color": "#003d00"},
            ],
        },
        number={"font": {"color": TEXT_COLOR}},
    ))
    fig.update_layout(**LAYOUT_BASE)
    return fig


def dependency_graph(G: nx.DiGraph,
                     node_status: dict | None = None) -> go.Figure:
    """Interactive Plotly dependency graph."""
    try:
        pos = nx.spring_layout(G, seed=42, k=2)
    except Exception:
        pos = {n: (i, 0) for i, n in enumerate(G.nodes())}

    node_status = node_status or {}
    color_map = {"healthy": GREEN, "warning": ORANGE,
                 "critical": RED, "selected": ACCENT, "default": GRAY}

    edge_x, edge_y = [], []
    for u, v in G.edges():
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        edge_x += [x0, x1, None]
        edge_y += [y0, y1, None]

    edge_trace = go.Scatter(
        x=edge_x, y=edge_y, mode="lines",
        line=dict(width=1, color=GRAY),
        hoverinfo="none",
    )

    node_x = [pos[n][0] for n in G.nodes()]
    node_y = [pos[n][1] for n in G.nodes()]
    node_colors = [color_map.get(node_status.get(n, "default"), GRAY)
                   for n in G.nodes()]
    node_text = list(G.nodes())

    node_trace = go.Scatter(
        x=node_x, y=node_y, mode="markers+text",
        text=node_text, textposition="top center",
        hoverinfo="text",
        marker=dict(size=18, color=node_colors,
                    line=dict(width=1, color=TEXT_COLOR)),
    )

    fig = go.Figure(data=[edge_trace, node_trace])
    fig.update_layout(
        **LAYOUT_BASE,
        title="Service Dependency Graph",
        showlegend=False,
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
    )
    return fig


def anomaly_timeseries(df: pd.DataFrame, col: str = "cpu_usage_percent",
                       anomaly_col: str = "ensemble_anomaly") -> go.Figure:
    normal  = df[df[anomaly_col] == 0]
    anomaly = df[df[anomaly_col] == 1]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=normal["timestamp"], y=normal[col],
        mode="lines", name="Normal",
        line=dict(color=ACCENT, width=1),
    ))
    fig.add_trace(go.Scatter(
        x=anomaly["timestamp"], y=anomaly[col],
        mode="markers", name="Anomaly",
        marker=dict(color=RED, size=5, symbol="x"),
    ))
    return _apply(fig, f"Anomaly Detection – {col}")
