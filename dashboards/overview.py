"""
dashboards/overview.py
Renders the main dashboard:
  - KPI metric cards
  - Trend line charts
  - Segment bar charts
  - Anomaly highlight overlays
  - Funnel charts
All charts use Plotly with dark/light theme support.
"""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from typing import Dict, Any
from config import COLORS, CHART_TEMPLATE_DARK, CHART_TEMPLATE_LIGHT
from core.kpi_engine import format_kpi_value


def get_template(theme: str) -> str:
    return CHART_TEMPLATE_DARK if theme == "dark" else CHART_TEMPLATE_LIGHT


def render_kpi_cards(kpis: Dict[str, Any]):
    """Render top-level KPI metric cards — skips dict/list values."""
    scalar_kpis = {
        k: v for k, v in kpis.items()
        if not isinstance(v, (dict, list)) and v != ""
    }
    items = list(scalar_kpis.items())
    if not items:
        return

    cols_per_row = 4
    for i in range(0, min(len(items), 12), cols_per_row):
        cols = st.columns(cols_per_row)
        for j, col in enumerate(cols):
            if i + j < len(items):
                key, val = items[i + j]
                formatted = format_kpi_value(key, val)
                if formatted:
                    col.metric(label=key, value=formatted)


def render_trend_chart(kpis: Dict, profile: Dict, theme: str = "dark"):
    """Render weekly/daily trend line charts from KPI time-series data."""
    template = get_template(theme)
    dataset_type = profile.get("dataset_type", "")

    # SaaS trends
    if "Weekly Active Users" in kpis and kpis["Weekly Active Users"]:
        df_trend = pd.DataFrame(kpis["Weekly Active Users"])
        df_trend["date"] = pd.to_datetime(df_trend["date"])
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=df_trend["date"], y=df_trend["count"],
            mode="lines+markers",
            name="Weekly Active Users",
            line=dict(color=COLORS["primary"], width=2.5),
            fill="tozeroy",
            fillcolor=f"rgba(108,99,255,0.12)",
        ))
        fig.update_layout(
            title="Weekly Active Users Trend",
            template=template,
            height=320,
            margin=dict(l=20, r=20, t=40, b=20),
        )
        st.plotly_chart(fig, use_container_width=True)

    if "Weekly MRR" in kpis and kpis["Weekly MRR"]:
        df_mrr = pd.DataFrame(kpis["Weekly MRR"])
        df_mrr["date"] = pd.to_datetime(df_mrr["date"])
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=df_mrr["date"], y=df_mrr["mrr"],
            mode="lines+markers",
            name="Weekly MRR",
            line=dict(color=COLORS["success"], width=2.5),
            fill="tozeroy",
            fillcolor="rgba(0,230,118,0.10)",
        ))
        fig2.update_layout(
            title="Weekly MRR Trend ($)",
            template=template,
            height=320,
            margin=dict(l=20, r=20, t=40, b=20),
        )
        st.plotly_chart(fig2, use_container_width=True)

    # Fintech trends
    if "Weekly Volume" in kpis and kpis["Weekly Volume"]:
        df_vol = pd.DataFrame(kpis["Weekly Volume"])
        df_vol["date"] = pd.to_datetime(df_vol["date"])
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=df_vol["date"], y=df_vol["volume"],
            mode="lines+markers", name="Weekly Volume",
            line=dict(color=COLORS["secondary"], width=2.5),
            fill="tozeroy", fillcolor="rgba(0,212,255,0.10)",
        ))
        fig.update_layout(title="Weekly Transaction Volume ($)", template=template, height=320,
                          margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig, use_container_width=True)

    if "Weekly Fraud Rate" in kpis and kpis["Weekly Fraud Rate"]:
        df_fraud = pd.DataFrame(kpis["Weekly Fraud Rate"])
        df_fraud["date"] = pd.to_datetime(df_fraud["date"])
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=df_fraud["date"], y=df_fraud["fraud_rate"],
            mode="lines+markers", name="Fraud Rate %",
            line=dict(color=COLORS["danger"], width=2.5),
        ))
        fig.update_layout(title="Weekly Fraud Rate (%)", template=template, height=320,
                          margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig, use_container_width=True)

    # E-commerce trends
    if "Weekly GMV" in kpis and kpis["Weekly GMV"]:
        df_gmv = pd.DataFrame(kpis["Weekly GMV"])
        df_gmv["date"] = pd.to_datetime(df_gmv["date"])
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=df_gmv["date"], y=df_gmv["gmv"],
            mode="lines+markers", name="Weekly GMV",
            line=dict(color=COLORS["warning"], width=2.5),
            fill="tozeroy", fillcolor="rgba(255,215,64,0.10)",
        ))
        fig.update_layout(title="Weekly GMV ($)", template=template, height=320,
                          margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig, use_container_width=True)


def render_segment_charts(kpis: Dict, profile: Dict, theme: str = "dark"):
    """Render bar/pie charts for segment breakdowns."""
    template = get_template(theme)

    breakdown_keys = [k for k in kpis if isinstance(kpis[k], dict)
                      and k not in ["Funnel"] and len(kpis[k]) <= 20]

    # Render in pairs
    for i in range(0, min(len(breakdown_keys), 8), 2):
        cols = st.columns(2)
        for j in range(2):
            if i + j >= len(breakdown_keys):
                break
            key = breakdown_keys[i + j]
            data = kpis[key]
            if not data:
                continue

            df_seg = pd.DataFrame(list(data.items()), columns=["Segment", "Value"])
            df_seg = df_seg.sort_values("Value", ascending=False)

            # Pie for plan/region breakdowns with few categories
            if len(df_seg) <= 6 and "breakdown" in key.lower():
                fig = px.pie(
                    df_seg, names="Segment", values="Value",
                    title=key,
                    color_discrete_sequence=px.colors.qualitative.Vivid,
                    template=template,
                )
                fig.update_traces(textposition="inside", textinfo="percent+label")
            else:
                fig = px.bar(
                    df_seg, x="Value", y="Segment",
                    orientation="h", title=key,
                    color="Value",
                    color_continuous_scale="Viridis",
                    template=template,
                )

            fig.update_layout(height=300, margin=dict(l=20, r=20, t=40, b=20),
                              showlegend=False)
            cols[j].plotly_chart(fig, use_container_width=True)


def render_funnel_chart(kpis: Dict, theme: str = "dark"):
    """Render conversion funnel chart if available."""
    if "Funnel" not in kpis:
        return

    template = get_template(theme)
    funnel_data = kpis["Funnel"]
    stages = list(funnel_data.keys())
    values = list(funnel_data.values())

    fig = go.Figure(go.Funnel(
        y=stages,
        x=values,
        textinfo="value+percent initial",
        marker=dict(color=[
            COLORS["primary"], COLORS["secondary"],
            COLORS["warning"], COLORS["success"],
        ]),
    ))
    fig.update_layout(
        title="Conversion Funnel",
        template=template,
        height=380,
        margin=dict(l=20, r=20, t=40, b=20),
    )
    st.plotly_chart(fig, use_container_width=True)


def render_anomaly_highlights(anomaly_results: Dict, theme: str = "dark"):
    """Render anomaly alert cards."""
    top = anomaly_results.get("top_anomalies", [])
    if not top:
        st.info("No significant anomalies detected in this dataset.")
        return

    severity_colors = {
        "critical": "🔴",
        "high":     "🟠",
        "medium":   "🟡",
        "low":      "🟢",
    }

    for a in top:
        sev   = a.get("severity", "medium")
        icon  = severity_colors.get(sev, "🟡")
        desc  = a.get("description", "")
        ctx   = a.get("context", {})
        ctx_str = " | ".join(f"**{k}**: {v}" for k, v in ctx.items()) if ctx else ""

        with st.container():
            st.markdown(f"{icon} **[{sev.upper()}]** {desc}")
            if ctx_str:
                st.markdown(f"&nbsp;&nbsp;&nbsp;{ctx_str}")
            st.divider()


def render_full_dashboard(df: pd.DataFrame, kpis: Dict, profile: Dict,
                           anomaly_results: Dict, theme: str = "dark"):
    """
    Master render function — called from app.py.
    Renders the complete dashboard in order.
    """
    st.subheader("📊 Key Performance Indicators")
    render_kpi_cards(kpis)

    st.divider()
    st.subheader("📈 Trends Over Time")
    render_trend_chart(kpis, profile, theme)

    st.divider()
    st.subheader("🧩 Segment Breakdowns")
    render_segment_charts(kpis, profile, theme)

    # Funnel if available
    if "Funnel" in kpis:
        st.divider()
        st.subheader("🔽 Conversion Funnel")
        render_funnel_chart(kpis, theme)

    st.divider()
    st.subheader("⚠️ Anomaly Detection")
    render_anomaly_highlights(anomaly_results, theme)
