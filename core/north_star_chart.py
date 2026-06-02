"""
north_star_chart.py
- All plotly_chart calls have unique keys — no duplicate ID errors
- Smart date presets
- Full interactive chart
- Safe fmt_val with no format specifier bugs
"""

import pandas as pd
import numpy as np
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from typing import Dict, Any, List, Optional, Tuple
import hashlib


def _chart_key(*parts) -> str:
    """Generate a unique stable key from any parts."""
    raw = "_".join(str(p)[:20] for p in parts)
    return "chart_" + hashlib.md5(raw.encode()).hexdigest()[:10]


def detect_granularity(df: pd.DataFrame, date_col: str) -> Tuple[str, str, int]:
    if not date_col or date_col not in df.columns:
        return ("W", "Weekly", 12)
    dates = pd.to_datetime(df[date_col], errors="coerce").dropna().sort_values()
    if len(dates) < 2:
        return ("W", "Weekly", 12)
    span_days  = (dates.max() - dates.min()).days
    median_gap = dates.diff().median().days if len(dates) > 1 else 30
    if median_gap <= 1:
        return ("W", "Weekly", 26)
    elif median_gap <= 10:
        return ("W", "Weekly", 12)
    elif median_gap <= 35:
        return ("MS", "Monthly", 12)
    else:
        return ("QS", "Quarterly", 8)


def smart_date_presets(df: pd.DataFrame, date_col: str) -> List[Dict]:
    if not date_col or date_col not in df.columns:
        return []
    dates = pd.to_datetime(df[date_col], errors="coerce").dropna()
    if len(dates) < 2:
        return []
    from datetime import timedelta
    d_min     = dates.min().date()
    d_max     = dates.max().date()
    span_days = (d_max - d_min).days

    if span_days >= 365:
        day_list = [30, 90, 180, 365, span_days]
    elif span_days >= 90:
        day_list = [7, 30, 60, span_days]
    else:
        day_list = [7, 15, 30, span_days]

    labels = {7:"Last 7 days",15:"Last 15 days",30:"Last 30 days",
              60:"Last 60 days",90:"Last 90 days",180:"Last 6 months",
              365:"Last 12 months"}

    result = []
    for d in day_list:
        lbl   = labels.get(d, "All time") if d != span_days else "All time"
        start = max(d_min, (d_max - timedelta(days=d)))
        result.append({"label": lbl, "start": start, "end": d_max})
    return result


def fmt_val(val) -> str:
    """Safe formatter — no inline format specifiers."""
    try:
        v = float(val)
    except (TypeError, ValueError):
        return str(val)
    if abs(v) >= 1_000_000:
        return f"${v/1_000_000:.1f}M"
    elif abs(v) >= 1_000:
        return f"${v/1_000:.1f}K"
    elif abs(v) < 10:
        return f"{v:.2f}"
    else:
        return f"{v:,.1f}"


def build_time_series(
    df: pd.DataFrame, value_col: str, date_col: str,
    freq: str, agg: str = "sum",
    dim_col: Optional[str] = None, dim_val: Optional[str] = None,
) -> pd.DataFrame:
    df = df.copy()
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
    df = df.dropna(subset=[date_col, value_col])
    df[value_col] = pd.to_numeric(df[value_col], errors="coerce")
    df = df.dropna(subset=[value_col])
    if dim_col and dim_val and dim_col in df.columns:
        df = df[df[dim_col].astype(str) == dim_val]
    df["_period"] = df[date_col].dt.to_period(freq).dt.to_timestamp()
    agg_fn = {"sum": "sum", "mean": "mean", "count": "count"}.get(agg, "sum")
    ts = df.groupby("_period")[value_col].agg(agg_fn).reset_index()
    ts.columns = ["date", "value"]
    ts["value"] = pd.to_numeric(ts["value"], errors="coerce").fillna(0)
    ts["rolling_avg"] = ts["value"].rolling(3, min_periods=1).mean()
    return ts


def build_breakdown_series(
    df: pd.DataFrame, value_col: str, date_col: str,
    freq: str, dim_col: str,
) -> pd.DataFrame:
    df = df.copy()
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
    df[value_col] = pd.to_numeric(df[value_col], errors="coerce")
    df = df.dropna(subset=[date_col, value_col])
    df["_period"] = df[date_col].dt.to_period(freq).dt.to_timestamp()
    top_vals = df[dim_col].value_counts().head(5).index.tolist()
    df = df[df[dim_col].isin(top_vals)]
    bd = df.groupby(["_period", dim_col])[value_col].sum().reset_index()
    bd.columns = ["date", "dimension", "value"]
    return bd


def _find_column_for_metric(metric_name: str, profile: Dict, kpis: Dict) -> Optional[str]:
    numeric_cols = profile.get("numeric_columns", [])
    metric_lower = metric_name.lower().replace(" ", "_").replace("(","").replace(")","").replace("/","")

    for cat, cols in profile.get("kpi_columns", {}).items():
        for col in cols:
            if col.lower().replace(" ","_") in metric_lower or metric_lower in col.lower().replace(" ","_"):
                return col

    keywords = [k for k in metric_lower.split("_") if len(k) > 2]
    best_col, best_score = None, 0
    for col in numeric_cols:
        col_lower = col.lower().replace(" ","_")
        score = sum(1 for kw in keywords if kw in col_lower)
        if score > best_score:
            best_score, best_col = score, col

    return best_col if best_score > 0 else (numeric_cols[0] if numeric_cols else None)


# ── North Star Chart ──────────────────────────────────────────────────────────
def render_north_star_chart(
    df: pd.DataFrame, profile: Dict, kpis: Dict,
    north_star_metric: str, theme: str = "light",
    key_prefix: str = "ns",
):
    ACCENT = "#5C5FEF"
    AMBER  = "#F59E0B"

    date_col    = profile.get("primary_date_col")
    seg_cols    = profile.get("segment_columns", [])
    region_cols = profile.get("region_columns", [])
    dim_options = seg_cols + region_cols
    ns_col      = _find_column_for_metric(north_star_metric, profile, kpis)

    if not ns_col or not date_col:
        st.info(f"No date column found to render trend chart.")
        return

    freq, freq_label, _ = detect_granularity(df, date_col)
    presets  = smart_date_presets(df, date_col)
    dates_all = pd.to_datetime(df[date_col], errors="coerce").dropna()
    d_min = dates_all.min().date()
    d_max = dates_all.max().date()

    # Controls
    c1, c2, c3 = st.columns([2, 2, 1])
    preset_labels = [p["label"] for p in presets] + ["Custom range"]

    with c1:
        sel = st.selectbox("📅 Time period", preset_labels,
                           index=len(preset_labels)-2,
                           key=f"{key_prefix}_preset_{ns_col[:8]}")
        if sel == "Custom range":
            dr = st.date_input("Custom", value=(d_min, d_max),
                               min_value=d_min, max_value=d_max,
                               key=f"{key_prefix}_custom_{ns_col[:8]}")
            start_dt = dr[0] if isinstance(dr, tuple) else d_min
            end_dt   = dr[1] if isinstance(dr, tuple) and len(dr)==2 else d_max
        else:
            p = next((x for x in presets if x["label"]==sel), None)
            start_dt = p["start"] if p else d_min
            end_dt   = p["end"]   if p else d_max

    with c2:
        dim_label = st.selectbox("📐 Distributed by", ["None (total)"] + dim_options,
                                 key=f"{key_prefix}_dim_{ns_col[:8]}")
        dim_col = None if dim_label == "None (total)" else dim_label

    with c3:
        agg_sel = st.selectbox("Aggregation", ["Sum","Average","Count"],
                               key=f"{key_prefix}_agg_{ns_col[:8]}")
        agg = {"Sum":"sum","Average":"mean","Count":"count"}[agg_sel]

    # Filter
    df_f = df.copy()
    df_f[date_col] = pd.to_datetime(df_f[date_col], errors="coerce")
    df_f = df_f[(df_f[date_col].dt.date >= start_dt) & (df_f[date_col].dt.date <= end_dt)]

    if len(df_f) == 0:
        st.warning("No data in selected date range.")
        return

    fig = go.Figure()

    if dim_col:
        bd     = build_breakdown_series(df_f, ns_col, date_col, freq, dim_col)
        colors = px.colors.qualitative.Safe
        for i, dval in enumerate(bd["dimension"].unique()):
            sub = bd[bd["dimension"] == dval]
            fig.add_trace(go.Scatter(
                x=sub["date"], y=sub["value"],
                mode="lines+markers", name=str(dval),
                line=dict(width=2.5, color=colors[i % len(colors)]),
                marker=dict(size=5),
                hovertemplate=f"<b>{dval}</b><br>%{{x|%b %Y}}<br>{agg_sel}: <b>%{{y:,.0f}}</b><extra></extra>",
            ))
    else:
        ts = build_time_series(df_f, ns_col, date_col, freq, agg)
        if len(ts) == 0:
            st.warning("Not enough data to build trend.")
            return
        fig.add_trace(go.Scatter(
            x=ts["date"], y=ts["value"],
            mode="lines+markers", name=north_star_metric,
            line=dict(color=ACCENT, width=2.5),
            marker=dict(size=6, color=ACCENT),
            fill="tozeroy", fillcolor="rgba(92,95,239,0.08)",
            hovertemplate=f"<b>{north_star_metric}</b><br>%{{x|%b %d, %Y}}<br>{agg_sel}: <b>%{{y:,.2f}}</b><extra></extra>",
        ))
        fig.add_trace(go.Scatter(
            x=ts["date"], y=ts["rolling_avg"],
            mode="lines", name="3-period avg",
            line=dict(color=AMBER, width=1.5, dash="dot"),
            hovertemplate="3-period avg: <b>%{y:,.2f}</b><extra></extra>",
        ))
        if len(ts) >= 3:
            peak_idx = ts["value"].idxmax()
            peak_row = ts.loc[peak_idx]
            fig.add_annotation(
                x=peak_row["date"], y=float(peak_row["value"]),
                text=f"Peak: {fmt_val(peak_row['value'])}",
                showarrow=True, arrowhead=2, arrowsize=1,
                arrowcolor=ACCENT, font=dict(size=11, color=ACCENT),
                bgcolor="rgba(255,255,255,0.9)",
                bordercolor=ACCENT, borderwidth=1, ay=-32,
            )

    fig.update_layout(
        template="plotly_white", height=300,
        margin=dict(l=0, r=0, t=16, b=0),
        legend=dict(orientation="h", y=-0.18, x=0, font=dict(size=12)),
        xaxis=dict(showgrid=False, tickfont=dict(size=11, color="#667085")),
        yaxis=dict(showgrid=True, gridcolor="rgba(0,0,0,0.05)",
                   tickfont=dict(size=11, color="#667085")),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        hovermode="x unified", font=dict(family="Inter, sans-serif"),
    )

    # Unique key using metric name + prefix
    chart_key = _chart_key(key_prefix, north_star_metric, ns_col)
    st.plotly_chart(fig, use_container_width=True,
                    config={"displayModeBar": False}, key=chart_key)

    # Delta
    if not dim_col:
        ts2 = build_time_series(df_f, ns_col, date_col, freq, agg)
        if len(ts2) >= 2:
            last  = float(ts2["value"].iloc[-1])
            prev  = float(ts2["value"].iloc[-2])
            delta = ((last - prev) / prev * 100) if prev != 0 else 0
            arrow = "↑" if delta >= 0 else "↓"
            color = "#039855" if delta >= 0 else "#DC2626"
            st.markdown(
                f'<p style="font-size:13px;color:#667085;margin-top:4px">'
                f'Last {freq_label}: <strong style="color:#101828">{fmt_val(last)}</strong>'
                f'&nbsp;&nbsp;<span style="color:{color};font-weight:600">'
                f'{arrow} {abs(delta):.1f}% vs prior {freq_label}</span></p>',
                unsafe_allow_html=True,
            )


# ── Supporting metric cards ───────────────────────────────────────────────────
def render_supporting_metric_cards(
    df: pd.DataFrame, profile: Dict, kpis: Dict,
    supporting_metrics: List[str], theme: str = "light",
    key_prefix: str = "sup",
):
    date_col = profile.get("primary_date_col")
    if not date_col:
        return

    freq, _, _ = detect_granularity(df, date_col)
    ACCENT = "#5C5FEF"

    renderable = []
    for metric in supporting_metrics:
        col = _find_column_for_metric(metric, profile, kpis)
        if col:
            renderable.append((metric, col))

    if not renderable:
        return

    st.markdown('<span class="sec-label">Supporting Metrics</span>', unsafe_allow_html=True)
    cols = st.columns(min(len(renderable), 3))

    for i, (metric_name, col_name) in enumerate(renderable[:3]):
        try:
            ts = build_time_series(df, col_name, date_col, freq)
        except Exception:
            ts = pd.DataFrame(columns=["date","value","rolling_avg"])

        current_val = kpis.get(metric_name)
        if current_val is None and len(ts) > 0:
            current_val = float(ts["value"].iloc[-1])

        delta_pct = None
        if len(ts) >= 2:
            prev_v = float(ts["value"].iloc[-2])
            curr_v = float(ts["value"].iloc[-1])
            if prev_v != 0:
                delta_pct = (curr_v - prev_v) / prev_v * 100

        # Sparkline figure
        fig = go.Figure()
        if len(ts) > 0:
            fig.add_trace(go.Scatter(
                x=ts["date"], y=ts["value"],
                mode="lines", fill="tozeroy",
                line=dict(color=ACCENT, width=2),
                fillcolor="rgba(92,95,239,0.08)",
                hovertemplate="%{y:,.2f}<extra></extra>",
            ))
        fig.update_layout(
            height=80, margin=dict(l=0,r=0,t=0,b=0),
            xaxis=dict(visible=False), yaxis=dict(visible=False),
            plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
            showlegend=False,
        )

        # Safe value display
        if isinstance(current_val, (int, float)):
            val_display = fmt_val(float(current_val))
        else:
            val_display = "—"

        delta_html = ""
        if delta_pct is not None:
            arrow = "↑" if delta_pct >= 0 else "↓"
            color = "#039855" if delta_pct >= 0 else "#DC2626"
            delta_html = (f'<span style="font-size:11px;color:{color};'
                          f'font-weight:600">{arrow} {abs(delta_pct):.1f}%</span>')

        with cols[i]:
            st.markdown(f"""
            <div style="background:#fff;border:1px solid #EAECF4;border-radius:12px;
                        padding:16px 16px 4px;box-shadow:0 1px 3px rgba(16,24,40,0.06)">
              <div style="display:flex;justify-content:space-between;
                          align-items:flex-start;margin-bottom:4px">
                <div style="font-size:11px;font-weight:600;color:#667085;
                            text-transform:uppercase;letter-spacing:0.06em;
                            max-width:70%;line-height:1.3">{metric_name}</div>
                {delta_html}
              </div>
              <div style="font-size:22px;font-weight:700;color:#101828;
                          letter-spacing:-0.02em;margin-bottom:4px">{val_display}</div>
            </div>""", unsafe_allow_html=True)

            # Unique key per card using prefix + metric name + index
            card_key = _chart_key(key_prefix, metric_name, col_name, i)
            st.plotly_chart(fig, use_container_width=True,
                            config={"displayModeBar": False}, key=card_key)
