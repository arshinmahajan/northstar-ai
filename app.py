"""
Find your Northstar — app.py  (final complete version)
Premium light-only UI. Zero errors. Full feature set.
"""
import streamlit as st
import pandas as pd
import sys, os, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data import DEMO_DATASETS
from core.data_profiler import profile_dataframe
from core.kpi_engine import compute_kpis, format_kpi_value
from core.anomaly_engine import detect_anomalies
from core.insight_engine import generate_executive_summary, generate_insights, generate_recommendations
from core.metric_advisor import detect_theme_and_suggest, guided_response, chat_metric_advisor
from core.north_star_chart import (
    render_north_star_chart, render_supporting_metric_cards,
    detect_granularity, smart_date_presets, fmt_val,
    build_time_series, _find_column_for_metric,
)
from dashboards.overview import render_segment_charts, render_funnel_chart
from chat.copilot import render_chat_interface

st.set_page_config(
    page_title="Find your Northstar",
    page_icon="⭐",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Session state ─────────────────────────────────────────────────────────────
DEFAULTS = dict(
    screen="landing", df=None, dataset_name=None,
    profile=None, kpis=None, anomalies=None, theme_analysis=None,
    advisor_chat=[], q_index=0, recommended_metric=None,
    recommended_supporting=[],
    north_star_metric=None, chosen_metrics=[],
    north_star_confirmed=False, onboarding_phase="analyzing",
    exec_summary=None, insights=None, recommendations=None,
    chat_history=[], dashboard_tab="summary",
    ai_query="", ai_answer="", ai_chart_data=None,
    show_ai_panel=False, _last_query="",
)
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Design tokens ─────────────────────────────────────────────────────────────
G = dict(
    bg="#FFFFFF", surface="#F7F8FC", card="#FFFFFF",
    border="#EAECF4", border2="#D5D9EB",
    text="#101828", text2="#344054", muted="#667085",
    subtle="#F0F1FB",
    accent="#5C5FEF", accent_d="#4649C9", accent_lt="#EEEFFE",
    green="#039855", green_lt="#ECFDF3",
    amber="#B54708", amber_lt="#FFFAEB",
    red="#B42318",   red_lt="#FEF3F2",
    shadow="0 1px 3px rgba(16,24,40,0.10),0 1px 2px rgba(16,24,40,0.06)",
    shadow_lg="0 12px 40px rgba(16,24,40,0.12)",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
html,body,[data-testid="stAppViewContainer"],
[data-testid="stAppViewContainer"]>.main{{
  background:{G['bg']}!important;
  font-family:'Inter',-apple-system,sans-serif!important;
  color:{G['text']}!important;-webkit-font-smoothing:antialiased;
}}
.main .block-container{{padding:0!important;max-width:100%!important}}
[data-testid="collapsedControl"],header[data-testid="stHeader"],
[data-testid="stSidebar"],section[data-testid="stSidebar"],
footer,.viewerBadge_container__r5tak{{display:none!important}}

/* ── Buttons ── */
.stButton>button{{
  font-family:'Inter',sans-serif!important;font-size:14px!important;
  font-weight:500!important;border-radius:8px!important;padding:9px 18px!important;
  border:1px solid {G['border2']}!important;background:{G['card']}!important;
  color:{G['text2']}!important;box-shadow:{G['shadow']}!important;
  transition:all 0.15s ease!important;cursor:pointer!important;
}}
.stButton>button:hover{{
  border-color:{G['accent']}!important;color:{G['accent']}!important;
  background:{G['accent_lt']}!important;
  box-shadow:0 0 0 3px rgba(92,95,239,0.10),{G['shadow']}!important;
}}
.stButton>button[kind="primary"]{{
  background:{G['accent']}!important;border-color:{G['accent']}!important;
  color:#fff!important;font-weight:600!important;
  box-shadow:0 1px 2px rgba(92,95,239,0.25)!important;
}}
.stButton>button[kind="primary"]:hover{{
  background:{G['accent_d']}!important;border-color:{G['accent_d']}!important;
  color:#fff!important;box-shadow:0 4px 12px rgba(92,95,239,0.30)!important;
}}
.stButton>button[kind="primary"] p,
.stButton>button[kind="primary"] span,
.stButton>button[kind="primary"] div{{color:#fff!important;}}

/* ── Inputs ── */
.stTextInput>div>div>input,.stChatInput textarea,textarea{{
  font-family:'Inter',sans-serif!important;background:{G['card']}!important;
  border:1px solid {G['border2']}!important;border-radius:10px!important;
  color:{G['text']}!important;font-size:14px!important;
  box-shadow:{G['shadow']}!important;transition:border-color 0.15s,box-shadow 0.15s!important;
}}
.stTextInput>div>div>input:focus,textarea:focus{{
  border-color:{G['accent']}!important;
  box-shadow:0 0 0 3px rgba(92,95,239,0.10),{G['shadow']}!important;outline:none!important;
}}
.stTextInput>div>div>input::placeholder{{color:{G['muted']}!important}}

/* ── Selectbox — pointer cursor ── */
.stSelectbox>div>div{{
  background:{G['card']}!important;border:1px solid {G['border2']}!important;
  border-radius:8px!important;color:{G['text']}!important;
  font-family:'Inter',sans-serif!important;box-shadow:{G['shadow']}!important;
  cursor:pointer!important;
}}
.stSelectbox>div>div:hover{{border-color:{G['accent']}!important}}
div[data-baseweb="select"],div[data-baseweb="select"] *{{cursor:pointer!important}}

/* ── File uploader ── */
[data-testid="stFileUploadDropzone"]{{
  background:{G['accent_lt']}!important;border:2px dashed {G['accent']}!important;
  border-radius:14px!important;cursor:pointer!important;
}}
[data-testid="stFileUploadDropzone"] *{{color:{G['accent']}!important;font-weight:500!important}}

/* ── Metric cards ── */
[data-testid="metric-container"]{{
  background:{G['card']}!important;border:1px solid {G['border']}!important;
  border-radius:14px!important;padding:20px 22px!important;
  box-shadow:{G['shadow']}!important;
}}
[data-testid="metric-container"] label{{
  font-size:11px!important;font-weight:600!important;color:{G['muted']}!important;
  text-transform:uppercase!important;letter-spacing:0.06em!important;
}}
[data-testid="metric-container"] [data-testid="stMetricValue"]{{
  font-size:26px!important;font-weight:700!important;color:{G['text']}!important;
  letter-spacing:-0.02em!important;
}}

/* ── Multiselect ── */
[data-baseweb="tag"]{{background:{G['accent_lt']}!important;border-color:{G['accent']}!important}}
[data-baseweb="tag"] span{{color:{G['accent']}!important}}

/* ── Dataframe ── */
[data-testid="stDataFrame"]{{border:1px solid {G['border']}!important;
  border-radius:12px!important;overflow:hidden!important}}

/* ── Expander ── */
.streamlit-expanderHeader{{
  background:{G['card']}!important;border:1px solid {G['border']}!important;
  border-radius:10px!important;font-weight:500!important;color:{G['text2']}!important;
  font-family:'Inter',sans-serif!important;cursor:pointer!important;
}}
.streamlit-expanderContent{{
  background:{G['surface']}!important;border:1px solid {G['border']}!important;
  border-top:none!important;border-radius:0 0 10px 10px!important;
}}

/* ── Chat ── */
[data-testid="stChatMessage"]{{
  background:{G['card']}!important;border:1px solid {G['border']}!important;
  border-radius:14px!important;margin-bottom:10px!important;
  box-shadow:{G['shadow']}!important;
}}
[data-testid="stChatInput"]>div{{
  background:{G['card']}!important;border:1.5px solid {G['border2']}!important;
  border-radius:14px!important;box-shadow:{G['shadow']}!important;
}}
[data-testid="stChatInput"]>div:focus-within{{
  border-color:{G['accent']}!important;
  box-shadow:0 0 0 3px rgba(92,95,239,0.10)!important;
}}

/* ── Misc ── */
hr{{border-color:{G['border']}!important;opacity:1!important;margin:0!important}}
.stAlert{{background:{G['accent_lt']}!important;
  border:1px solid rgba(92,95,239,0.20)!important;border-radius:10px!important}}
.stSpinner>div{{border-top-color:{G['accent']}!important}}
p,li{{color:{G['text2']}!important;font-family:'Inter',sans-serif!important;line-height:1.6!important}}
h1,h2,h3,h4{{color:{G['text']}!important;font-family:'Inter',sans-serif!important;
  letter-spacing:-0.02em!important}}
.stMarkdown p{{color:{G['text2']}!important}}

/* ── Atoms ── */
.g-badge{{display:inline-flex;align-items:center;gap:5px;background:{G['accent_lt']};
  color:{G['accent']};border:1px solid rgba(92,95,239,0.20);border-radius:99px;
  padding:4px 12px;font-size:12px;font-weight:600;}}
.g-card{{background:{G['card']};border:1px solid {G['border']};border-radius:16px;
  padding:28px 32px;box-shadow:{G['shadow']};}}
.sec-label{{font-size:11px;font-weight:700;color:{G['muted']};text-transform:uppercase;
  letter-spacing:0.08em;margin-bottom:14px;display:block;}}
.insight-card{{background:{G['card']};border:1px solid {G['border']};
  border-left:3px solid {G['accent']};border-radius:0 12px 12px 0;
  padding:20px 24px;font-size:14px;line-height:1.8;color:{G['text2']};
  box-shadow:{G['shadow']};}}
.ns-hero{{background:linear-gradient(135deg,{G['accent']},{G['accent_d']});
  border-radius:16px;padding:28px 32px;color:#fff;
  box-shadow:0 8px 32px rgba(92,95,239,0.28);}}
.ns-hero *{{color:#fff!important}}
.exec-card{{background:linear-gradient(135deg,{G['accent_lt']},rgba(92,95,239,0.03));
  border:1px solid rgba(92,95,239,0.15);border-radius:16px;padding:28px 32px;}}
.bubble-ai{{background:{G['surface']};border:1px solid {G['border']};
  border-radius:4px 14px 14px 14px;padding:14px 18px;margin:10px 0;
  max-width:92%;font-size:14px;color:{G['text2']};line-height:1.7;}}
.bubble-me{{background:{G['accent_lt']};border:1px solid rgba(92,95,239,0.15);
  border-radius:14px 4px 14px 14px;padding:14px 18px;
  margin:10px 0 10px auto;max-width:80%;font-size:14px;color:{G['text']};line-height:1.7;}}
.bubble-r{{display:flex;justify-content:flex-end;}}
.step-dot{{width:32px;height:32px;border-radius:50%;border:1.5px solid {G['border2']};
  background:{G['card']};color:{G['muted']};font-size:12px;font-weight:600;
  display:flex;align-items:center;justify-content:center;flex-shrink:0;}}
.step-dot.on{{border-color:{G['accent']};background:{G['accent_lt']};color:{G['accent']};}}
.step-dot.ok{{border-color:{G['green']};background:{G['green_lt']};color:{G['green']};}}
.logo-mark{{width:30px;height:30px;border-radius:7px;
  background:linear-gradient(135deg,{G['accent']},#8B5CF6);
  display:flex;align-items:center;justify-content:center;
  color:#fff;font-size:14px;font-weight:800;flex-shrink:0;}}
.feat-row{{display:flex;gap:8px;align-items:flex-start;margin-bottom:10px;}}
.feat-check{{width:20px;height:20px;border-radius:50%;background:{G['accent_lt']};
  color:{G['accent']};display:flex;align-items:center;justify-content:center;
  font-size:11px;font-weight:700;flex-shrink:0;margin-top:2px;}}

/* ── AI panel ── */
.ai-float-panel{{background:{G['card']};border:1px solid {G['border']};
  border-radius:16px;padding:20px 24px;box-shadow:{G['shadow_lg']};
  margin:0 40px 16px;animation:fadeDown 0.18s ease;}}
@keyframes fadeDown{{from{{opacity:0;transform:translateY(-6px)}}to{{opacity:1;transform:translateY(0)}}}}

/* ── Chat page ── */
.chat-container{{background:{G['surface']};border:1px solid {G['border']};
  border-radius:20px;padding:24px;}}
.chat-suggestion-card{{background:{G['card']};border:1px solid {G['border']};
  border-radius:12px;padding:16px 18px;cursor:pointer;transition:all 0.15s;
  box-shadow:{G['shadow']};}}
.chat-suggestion-card:hover{{border-color:{G['accent']};
  box-shadow:0 0 0 3px rgba(92,95,239,0.08);}}
</style>
""", unsafe_allow_html=True)

# ── Helpers ───────────────────────────────────────────────────────────────────
def _ukey(*parts) -> str:
    raw = "_".join(str(p)[:20] for p in parts)
    return "k" + hashlib.md5(raw.encode()).hexdigest()[:8]


def reset_all(df, name):
    for k, v in DEFAULTS.items():
        st.session_state[k] = v
    st.session_state.update({
        "df": df, "dataset_name": name,
        "screen": "onboarding", "onboarding_phase": "analyzing",
    })


def run_engines():
    df = st.session_state.get("df")
    if df is None:
        return
    if st.session_state.get("profile") is None:
        with st.spinner("Profiling dataset..."):
            st.session_state["profile"] = profile_dataframe(df)
    if st.session_state.get("kpis") is None:
        with st.spinner("Computing KPIs..."):
            st.session_state["kpis"] = compute_kpis(df, st.session_state["profile"])
    if st.session_state.get("anomalies") is None:
        with st.spinner("Detecting anomalies..."):
            st.session_state["anomalies"] = detect_anomalies(df, st.session_state["profile"])


def topbar(show_search=False):
    c1, c2, c3 = st.columns([2, 5, 2])
    with c1:
        st.markdown(f"""
        <div style="display:flex;align-items:center;gap:10px;padding:10px 0 10px 40px">
          <div class="logo-mark">N</div>
          <div style="font-size:14px;font-weight:700;color:{G['text']};
                      letter-spacing:-0.02em">Find your Northstar</div>
          <span style="font-size:11px;color:{G['muted']};background:{G['surface']};
                       border:1px solid {G['border']};border-radius:99px;
                       padding:2px 9px">AI Intelligence</span>
        </div>""", unsafe_allow_html=True)
    ai_submitted = None
    if show_search:
        with c2:
            ai_q = st.text_input("", key="global_ai_q",
                placeholder="✦  Ask anything — revenue by channel, trends, risks, anomalies...",
                label_visibility="collapsed")
            if ai_q and ai_q != st.session_state.get("_last_query", ""):
                st.session_state["_last_query"] = ai_q
                ai_submitted = ai_q
    with c3:
        st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
        if show_search:
            r1, r2 = st.columns(2)
            if r1.button("＋ New", key="tb_new", use_container_width=True):
                st.session_state.screen = "landing"
                st.rerun()
            if r2.button("⭐ Re-setup", key="tb_re", use_container_width=True):
                ta2 = st.session_state.get("theme_analysis") or {}
                st.session_state.q_index = len(ta2.get("questions", []))
                st.session_state.onboarding_phase = "questioning"
                st.session_state.screen = "onboarding"
                st.rerun()
    st.markdown(f'<div style="height:1px;background:{G["border"]}"></div>',
                unsafe_allow_html=True)
    return ai_submitted


def handle_ai_query(query: str):
    profile = st.session_state.get("profile") or {}
    kpis    = st.session_state.get("kpis") or {}
    ta      = st.session_state.get("theme_analysis") or {}
    df      = st.session_state.get("df")
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    st.session_state.chat_history.append({"role": "user", "content": query})
    with st.spinner("Analyzing..."):
        answer = chat_metric_advisor(query, st.session_state.chat_history, profile, kpis, ta)
    st.session_state.chat_history.append({"role": "assistant", "content": answer})
    st.session_state.ai_answer = answer
    st.session_state.ai_query  = query
    st.session_state.show_ai_panel = True
    st.session_state.ai_chart_data = _try_build_chart(query, df, profile, kpis)


def _try_build_chart(query, df, profile, kpis):
    if df is None or not profile:
        return None
    try:
        import plotly.graph_objects as go
        q         = query.lower()
        date_col  = profile.get("primary_date_col")
        seg_cols  = profile.get("segment_columns", [])
        num_cols  = profile.get("numeric_columns", [])
        reg_cols  = profile.get("region_columns", [])

        rev_col = next(
            (c for hint in ["revenue","total","amount","salary","mrr","gmv","value","gross","impressions","clicks","conversions"]
             for c in num_cols if hint in c.lower()), None
        ) or (num_cols[0] if num_cols else None)
        if not rev_col:
            return None

        # Time trend
        if any(w in q for w in ["trend","month","week","over time","rolling","period"]):
            if date_col:
                freq, _, _ = detect_granularity(df, date_col)
                ts = build_time_series(df, rev_col, date_col, freq)
                if len(ts) > 1:
                    return {"type":"line","x":ts["date"].tolist(),"y":ts["value"].tolist(),
                            "name":rev_col,"title":f"{rev_col} over time"}

        # By dimension
        dim_col = None
        for seg in seg_cols + reg_cols:
            if seg.lower().replace("_"," ") in q:
                dim_col = seg; break
        if not dim_col and any(w in q for w in ["by","region","location","department","segment",
                                                 "category","branch","city","channel","campaign"]):
            dim_col = (seg_cols + reg_cols)[0] if (seg_cols + reg_cols) else None

        if dim_col and dim_col in df.columns:
            from core.kpi_engine import _safe_sum
            grp = df.groupby(dim_col)[rev_col].apply(
                lambda x: float(pd.to_numeric(x, errors="coerce").sum())
            ).sort_values(ascending=False).head(8)
            return {"type":"bar","x":grp.index.tolist(),"y":grp.values.tolist(),
                    "name":rev_col,"title":f"{rev_col} by {dim_col}"}
        return None
    except Exception:
        return None


def render_ai_panel():
    if not st.session_state.get("show_ai_panel"):
        return
    import plotly.graph_objects as go
    answer     = st.session_state.get("ai_answer", "")
    query      = st.session_state.get("ai_query", "")
    chart_data = st.session_state.get("ai_chart_data")
    ACCENT     = G["accent"]

    st.markdown(f"""
    <div class="ai-float-panel">
      <div style="display:flex;align-items:center;gap:8px;margin-bottom:12px">
        <div style="width:24px;height:24px;border-radius:6px;background:{G['accent_lt']};
                    display:flex;align-items:center;justify-content:center;font-size:13px">✦</div>
        <span style="font-size:13px;font-weight:600;color:{G['accent']}">Northstar AI</span>
        <span style="font-size:12px;color:{G['muted']}">
          — {query[:55]}{'...' if len(query)>55 else ''}
        </span>
        <div style="margin-left:auto"></div>
      </div>
      <div style="font-size:14px;color:{G['text2']};line-height:1.8">{answer}</div>
    </div>""", unsafe_allow_html=True)

    if chart_data:
        fig = go.Figure()
        if chart_data["type"] == "line":
            fig.add_trace(go.Scatter(
                x=chart_data["x"], y=chart_data["y"],
                mode="lines+markers", name=chart_data["name"],
                line=dict(color=ACCENT, width=2.5),
                fill="tozeroy", fillcolor="rgba(92,95,239,0.07)",
            ))
        else:
            fig.add_trace(go.Bar(
                x=chart_data["x"], y=chart_data["y"],
                name=chart_data["name"],
                marker_color=ACCENT, marker_opacity=0.85,
            ))
        fig.update_layout(
            title=dict(text=chart_data.get("title",""), font=dict(size=13,color=G["text2"])),
            template="plotly_white", height=220,
            margin=dict(l=0,r=0,t=28,b=0),
            plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter, sans-serif"),
            showlegend=False,
            xaxis=dict(tickfont=dict(size=11,color=G["muted"]),showgrid=False),
            yaxis=dict(tickfont=dict(size=11,color=G["muted"]),gridcolor="rgba(0,0,0,0.04)"),
        )
        _, col, _ = st.columns([0,6,1])
        with col:
            st.markdown("<div style='margin:0 40px'>", unsafe_allow_html=True)
            st.plotly_chart(fig, use_container_width=True,
                            config={"displayModeBar":False},
                            key=_ukey("ai_panel_chart", query[:20]))
            st.markdown("</div>", unsafe_allow_html=True)

    # Follow-ups
    fups = ["Show breakdown by segment","Compare last 3 months",
            "What's the biggest risk?","Filter top performers"]
    st.markdown("<div style='margin:8px 40px 0;display:flex;gap:8px;flex-wrap:wrap'>",
                unsafe_allow_html=True)
    fc = st.columns(len(fups) + 1)
    for i, fq in enumerate(fups):
        if fc[i].button(fq, key=f"fu_{i}_{_ukey(fq)}", use_container_width=True):
            handle_ai_query(fq); st.rerun()
    if fc[-1].button("✕ Close", key="close_ai", use_container_width=True):
        st.session_state.show_ai_panel = False; st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
# SCREEN 1 — LANDING
# ═══════════════════════════════════════════════════════════════════════════════
if st.session_state.screen == "landing":
    topbar()

    left, right = st.columns([1.1, 1], gap="large")

    with left:
        st.markdown("<div style='height:48px;padding-left:40px'>", unsafe_allow_html=True)
        st.markdown(f"""
        <div style="padding:0 32px 0 40px">
          <div class="g-badge" style="margin-bottom:22px">✦ &nbsp;AI Product Intelligence Copilot</div>
          <h1 style="font-size:50px;font-weight:800;line-height:1.08;
                     letter-spacing:-0.03em;color:{G['text']};margin-bottom:18px">
            Understand your<br>business data<br>
            <span style="color:{G['accent']}">instantly.</span>
          </h1>
          <p style="font-size:17px;color:{G['text2']};line-height:1.7;
                    max-width:420px;margin-bottom:30px">
            Upload any dataset. Northstar AI discovers your KPIs, detects patterns,
            and generates executive intelligence in under 60 seconds.
          </p>
          {"".join([f'<div class="feat-row"><div class="feat-check">✓</div><div style="font-size:14px;color:{G["text2"]}">{f}</div></div>' for f in [
            "Auto-detects KPIs from any schema — SaaS, Fintech, Marketing, Retail, HR, and more",
            "Asks 2 smart questions to personalise your dashboard",
            "AI auto-selects your North Star + 3 supporting metrics",
            "Generates executive summaries, insights, and strategic recommendations",
          ]])}
        </div>""", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown("<div style='height:48px;padding-right:40px'>", unsafe_allow_html=True)
        st.markdown(f"""
        <div style="background:{G['card']};border:1px solid {G['border']};border-radius:20px;
                    padding:28px 28px 16px;box-shadow:{G['shadow_lg']};margin-bottom:12px">
          <div style="font-size:16px;font-weight:600;color:{G['text']};margin-bottom:3px">
            Upload your dataset</div>
          <div style="font-size:13px;color:{G['muted']};margin-bottom:16px">
            CSV or Excel &nbsp;·&nbsp; Any schema &nbsp;·&nbsp; Instant analysis</div>
        </div>""", unsafe_allow_html=True)

        uploaded = st.file_uploader("", type=["csv","xlsx"],
                                    label_visibility="collapsed", key="land_up")
        if uploaded:
            with st.spinner("Reading your data..."):
                try:
                    df = (pd.read_excel(uploaded) if uploaded.name.endswith(".xlsx")
                          else pd.read_csv(uploaded))
                    reset_all(df, uploaded.name)
                    st.rerun()
                except Exception as e:
                    st.error(f"Could not read file: {e}")

        st.markdown(f"""
        <div style="display:flex;align-items:center;gap:10px;margin:14px 0">
          <div style="flex:1;height:1px;background:{G['border']}"></div>
          <span style="font-size:12px;color:{G['muted']}">or try a demo</span>
          <div style="flex:1;height:1px;background:{G['border']}"></div>
        </div>""", unsafe_allow_html=True)

        demos = [
            ("💳","Fintech Transactions","Fintech Transactions","2,000 transactions"),
            ("🚀","SaaS Analytics","SaaS Product Analytics","1,500 users"),
            ("🛍️","Retail Analytics","E-commerce Funnel","2,000 sessions"),
            ("👥","Workforce HR","Workforce Analytics","800 employees"),
        ]
        for ico, lbl, key, sub in demos:
            c1, c2 = st.columns([4, 2])
            c1.markdown(f"""
            <div style="display:flex;align-items:center;gap:10px;padding:7px 0">
              <div style="width:34px;height:34px;border-radius:8px;background:{G['subtle']};
                          display:flex;align-items:center;justify-content:center;
                          font-size:16px">{ico}</div>
              <div>
                <div style="font-size:13px;font-weight:600;color:{G['text']}">{lbl}</div>
                <div style="font-size:11px;color:{G['muted']}">{sub}</div>
              </div>
            </div>""", unsafe_allow_html=True)
            btn_key = f"d_{lbl}"
            if c2.button("Launch →", key=btn_key, use_container_width=True, type="primary"):
                with st.spinner(f"Loading {lbl}..."):
                    if key and key in DEMO_DATASETS:
                        reset_all(DEMO_DATASETS[key](), f"{lbl} Demo")
                    else:
                        # Fallback to first available demo
                        reset_all(list(DEMO_DATASETS.values())[0](), f"{lbl} Demo")
                st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
# SCREEN 2 — ONBOARDING
# ═══════════════════════════════════════════════════════════════════════════════
elif st.session_state.screen == "onboarding":
    topbar()
    run_engines()

    if st.session_state.get("df") is None:
        st.session_state.screen = "landing"; st.rerun()

    df      = st.session_state["df"]
    profile = st.session_state["profile"]
    kpis    = st.session_state["kpis"]
    phase   = st.session_state.onboarding_phase

    _, center, _ = st.columns([1, 2.6, 1])
    with center:
        st.markdown("<div style='height:32px'></div>", unsafe_allow_html=True)

        # Progress stepper
        PHASES = [("analyzing","Analyzing"),("questioning","Questions"),
                  ("confirming","Confirm & Build")]
        p_idx  = [p[0] for p in PHASES].index(phase)
        prog   = '<div style="display:flex;align-items:center;gap:8px;justify-content:center;margin-bottom:32px">'
        for i, (pk, pl) in enumerate(PHASES):
            done   = i < p_idx
            active = i == p_idx
            cls    = "ok" if done else ("on" if active else "")
            c2     = G["green"] if done else (G["accent"] if active else G["muted"])
            fw     = "600" if active else "400"
            prog  += (f'<div style="display:flex;align-items:center;gap:7px">'
                      f'<div class="step-dot {cls}">{"✓" if done else i+1}</div>'
                      f'<span style="font-size:13px;font-weight:{fw};color:{c2}">{pl}</span></div>')
            if i < len(PHASES)-1:
                prog += f'<div style="flex:1;max-width:48px;height:1px;background:{G["border2"]}"></div>'
        prog += '</div>'
        st.markdown(prog, unsafe_allow_html=True)

        # ── ANALYZING ─────────────────────────────────────────────────────────
        if phase == "analyzing":
            st.markdown(f"""
            <div class="g-card" style="text-align:center;padding:52px 32px">
              <div style="width:52px;height:52px;border-radius:14px;background:{G['accent_lt']};
                          display:flex;align-items:center;justify-content:center;
                          font-size:24px;margin:0 auto 20px">🔍</div>
              <h2 style="font-size:22px;font-weight:700;color:{G['text']};margin-bottom:8px">
                Analyzing your dataset</h2>
              <p style="font-size:14px;color:{G['muted']};max-width:300px;margin:0 auto">
                Detecting theme, KPIs, time patterns, and anomalies</p>
            </div>""", unsafe_allow_html=True)
            if st.session_state.get("theme_analysis") is None:
                with st.spinner("AI is analyzing..."):
                    ta = detect_theme_and_suggest(df, profile)
                    st.session_state["theme_analysis"] = ta
                st.session_state.advisor_chat = []
                st.session_state.q_index      = 0
            st.session_state.onboarding_phase = "questioning"
            st.rerun()

        # ── QUESTIONING ────────────────────────────────────────────────────────
        elif phase == "questioning":
            ta          = st.session_state["theme_analysis"]
            metric_opts = ta.get("metric_options", [])
            questions   = ta.get("questions", [])
            q_idx       = st.session_state.get("q_index", 0)
            ready       = q_idx >= len(questions)

            # Dataset detection card
            icon     = profile.get("theme_icon") or ta.get("icon","📊")
            detected = (profile.get("numeric_columns",[])[:3]
                      + profile.get("segment_columns",[])[:2]
                      + profile.get("date_columns",[])[:1])
            chips    = "".join([
                f'<span style="background:{G["subtle"]};border:1px solid {G["border"]};'
                f'border-radius:6px;padding:3px 10px;font-size:12px;color:{G["accent"]};'
                f'font-weight:500;display:inline-block;margin:2px">✓ {c}</span>'
                for c in detected])

            st.markdown(f"""
            <div class="g-card" style="margin-bottom:20px">
              <div style="display:flex;align-items:flex-start;gap:14px">
                <div style="width:44px;height:44px;border-radius:12px;background:{G['accent_lt']};
                            display:flex;align-items:center;justify-content:center;
                            font-size:20px;flex-shrink:0">{icon}</div>
                <div style="flex:1">
                  <div style="font-size:15px;font-weight:600;color:{G['text']};margin-bottom:2px">
                    I analyzed <strong>{st.session_state.get('dataset_name','your dataset')}</strong>
                  </div>
                  <div style="font-size:13px;color:{G['muted']};margin-bottom:10px">
                    {profile['shape'][0]:,} rows &nbsp;·&nbsp; {profile['shape'][1]} cols &nbsp;·&nbsp;
                    <span style="color:{G['accent']};font-weight:500">{ta.get('theme','')}</span>
                  </div>
                  <div style="display:flex;flex-wrap:wrap;gap:4px">{chips}</div>
                </div>
              </div>
            </div>""", unsafe_allow_html=True)

            # Chat bubbles — render markdown properly
            import re as _re2
            for msg in st.session_state.get("advisor_chat", []):
                raw = msg["content"]
                rendered = _re2.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', raw)
                rendered = _re2.sub(r'\*(.+?)\*', r'<em>\1</em>', rendered)
                if msg["role"] == "assistant":
                    st.markdown(
                        f'<div class="bubble-ai">'
                        f'<span style="font-weight:600;color:{G["accent"]}">Northstar AI</span>'
                        f'<br>{rendered}</div>', unsafe_allow_html=True)
                else:
                    st.markdown(
                        f'<div class="bubble-r"><div class="bubble-me">{rendered}</div></div>',
                        unsafe_allow_html=True)

            if ready:
                # Auto-pick recommended
                rec      = st.session_state.get("recommended_metric","")
                rec_ns   = rec or (metric_opts[0]["name"] if metric_opts else "")
                auto_sup = [m["name"] for m in metric_opts if m["name"] != rec_ns][:3]
                if not st.session_state.get("recommended_supporting"):
                    st.session_state.recommended_supporting = auto_sup

                st.markdown(f"""
                <div style="margin:20px 0 16px">
                  <div style="font-size:16px;font-weight:600;color:{G['text']};margin-bottom:4px">
                    Choose your North Star metric</div>
                  <div style="font-size:13px;color:{G['muted']}">
                    {'AI recommends: <strong style="color:'+G["accent"]+'">'+rec_ns+'</strong>' if rec_ns else ''}
                    &nbsp;·&nbsp; You can swap any metric.
                  </div>
                </div>""", unsafe_allow_html=True)

                for i in range(0, len(metric_opts), 2):
                    c1, c2 = st.columns(2)
                    for j, col in enumerate([c1, c2]):
                        if i+j < len(metric_opts):
                            m      = metric_opts[i+j]
                            is_rec = m["name"] == rec_ns
                            val    = kpis.get(m["name"])
                            suffix = f"  ·  {fmt_val(float(val))}" if isinstance(val,(int,float)) else ""
                            lbl    = f"{'⭐  ' if is_rec else ''}{m['name']}{suffix}"
                            if col.button(lbl, key=f"m_{m['id']}_{i}{j}",
                                         use_container_width=True,
                                         type="primary" if is_rec else "secondary"):
                                sup = ta.get("supporting",[]) or auto_sup
                                st.session_state.north_star_metric    = m["name"]
                                st.session_state.chosen_metrics       = [m["name"]] + sup
                                st.session_state.north_star_confirmed = True
                                st.session_state.onboarding_phase     = "confirming"
                                st.rerun()

                # Supporting metrics selector
                if auto_sup:
                    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
                    st.markdown(f"""
                    <div style="font-size:14px;font-weight:600;color:{G['text']};margin-bottom:8px">
                      Supporting metrics
                      <span style="font-size:12px;font-weight:400;color:{G['muted']}">
                        — AI selected 3, you can change</span>
                    </div>""", unsafe_allow_html=True)
                    all_names = [m["name"] for m in metric_opts]
                    cur_sup   = st.session_state.get("recommended_supporting", auto_sup)
                    new_sup   = st.multiselect(
                        "Supporting metrics", options=all_names,
                        default=[s for s in cur_sup if s in all_names][:3],
                        max_selections=3, label_visibility="collapsed",
                        key="sup_ms"
                    )
                    if new_sup != st.session_state.get("recommended_supporting"):
                        st.session_state.recommended_supporting = new_sup

            else:
                if q_idx < len(questions):
                    # Render markdown properly (converts **bold** to <strong>)
                    import re as _re
                    q_rendered = _re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', questions[q_idx])
                    st.markdown(
                        f'<div class="bubble-ai">'
                        f'<span style="font-weight:600;color:{G["accent"]}">Northstar AI</span>'
                        f'<br>{q_rendered}</div>', unsafe_allow_html=True)

                    ANSWERS = {
                        0: {
                            "Marketing / Campaign Analytics":
                                [("📈 Revenue","Growing revenue"),("🎯 Conversions","Improving conversions"),
                                 ("💰 Reduce Costs","Reducing acquisition cost"),("📊 ROI","Maximising ROI")],
                            "SaaS / Product Analytics":
                                [("📈 Revenue","Growing revenue"),("🔄 Churn","Reducing churn"),
                                 ("💡 Engagement","Improving engagement"),("⚙️ Efficiency","Efficiency")],
                            "Fintech / Transactions":
                                [("📈 Revenue","Revenue growth"),("🛡 Fraud","Fraud prevention"),
                                 ("⚙️ Reliability","Reliability"),("📊 Risk","Risk management")],
                            "E-commerce / Retail":
                                [("💰 Revenue","Growing revenue"),("📈 Margins","Improving margins"),
                                 ("⭐ Satisfaction","Customer satisfaction"),("⚙️ Operations","Operations")],
                            "Workforce / HR Analytics":
                                [("🧑 Attrition","Reducing attrition"),("⭐ Performance","Performance"),
                                 ("💰 Costs","Controlling costs"),("💡 Engagement","Engagement")],
                            "_":
                                [("📈 Revenue","Revenue"),("⚙️ Efficiency","Efficiency"),
                                 ("🛡 Risk","Risk"),("💡 Growth","Growth")],
                        },
                        1: {"_": [("👔 Executive","Executive leadership"),
                                  ("📋 Manager","Product/Operations managers"),
                                  ("📊 Analyst","Data analysts"),
                                  ("⚙️ Operations","Operations team")]},
                    }
                    dt_key  = ta.get("theme", "_")
                    row     = ANSWERS.get(q_idx, {})
                    achips  = row.get(dt_key) or row.get("_", [])

                    # Only show chips if no answer given yet for this question index
                    already_answered = len([m for m in st.session_state.get("advisor_chat",[]) if m["role"]=="user"]) > q_idx
                    if achips and not already_answered:
                        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
                        cc = st.columns(min(len(achips), 4))
                        for ci, (lbl, val) in enumerate(achips):
                            if cc[ci % 4].button(lbl, key=f"a_{q_idx}_{ci}_{len(st.session_state.get('advisor_chat',[]))}",
                                                  use_container_width=True):
                                st.session_state.advisor_chat.append(
                                    {"role":"user","content":val})
                                with st.spinner(""):
                                    res = guided_response(val,
                                        st.session_state.advisor_chat,
                                        profile, kpis, ta, q_idx)
                                st.session_state.advisor_chat.append(
                                    {"role":"assistant","content":res["reply"]})
                                st.session_state.q_index            = res["next_question_index"]
                                st.session_state.recommended_metric = res["recommended_metric"]
                                st.rerun()

        # ── CONFIRMING ─────────────────────────────────────────────────────────
        elif phase == "confirming":
            ta      = st.session_state["theme_analysis"]
            ns      = st.session_state.get("north_star_metric", "")
            sup     = (st.session_state.get("chosen_metrics",[]) or
                       [ns] + st.session_state.get("recommended_supporting",[]))[1:]
            ns_meta = next((m for m in ta.get("metric_options",[]) if m["name"]==ns), {})
            ns_val  = kpis.get(ns)

            if isinstance(ns_val,(int,float)):
                _cv = fmt_val(float(ns_val))
                _vs = f'<div style="font-size:44px;font-weight:800;color:#fff;letter-spacing:-0.03em;margin-top:14px">{_cv}</div>'
            else:
                _vs = ""
            _why = ns_meta.get("why","")
            st.markdown(
                f'<div class="ns-hero" style="margin-bottom:20px">' +
                f'<div style="font-size:11px;font-weight:700;color:rgba(255,255,255,0.60);text-transform:uppercase;letter-spacing:0.10em;margin-bottom:8px">⭐ Your North Star Metric</div>' +
                f'<div style="font-size:26px;font-weight:700;color:#fff;margin-bottom:4px">{ns}</div>' +
                f'<div style="font-size:13px;color:rgba(255,255,255,0.72)">{_why}</div>' +
                _vs + '</div>',
                unsafe_allow_html=True
            )

            if profile.get("primary_date_col"):
                st.markdown('<span class="sec-label">Historical Trend — Interactive</span>',
                            unsafe_allow_html=True)
                render_north_star_chart(df, profile, kpis, ns, "light",
                                        key_prefix="confirm")

            if sup:
                st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
                render_supporting_metric_cards(df, profile, kpis, sup, "light",
                                               key_prefix="confirm_sup")

            st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)
            ca, cb = st.columns([3, 1])
            with ca:
                if st.button("Build my personalized dashboard →", type="primary",
                             use_container_width=True, key="go_dash"):
                    st.session_state.screen = "dashboard"
                    st.rerun()
            with cb:
                if st.button("← Change metric", use_container_width=True, key="back_btn"):
                    st.session_state.onboarding_phase = "questioning"
                    ta2 = st.session_state.get("theme_analysis") or {}
                    st.session_state.q_index = len(ta2.get("questions",[]))
                    st.rerun()

        st.markdown("<div style='height:48px'></div>", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
# SCREEN 3 — DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════════
elif st.session_state.screen == "dashboard":
    if st.session_state.get("df") is None:
        st.session_state.screen = "landing"; st.rerun()

    run_engines()
    df    = st.session_state["df"]
    pro   = st.session_state.get("profile") or {}
    kpis  = st.session_state.get("kpis") or {}
    anoms = st.session_state.get("anomalies") or {}
    ta    = st.session_state.get("theme_analysis") or {}
    ns    = st.session_state.get("north_star_metric","")
    dname = st.session_state.get("dataset_name","Dataset")
    sup   = (st.session_state.get("chosen_metrics",[]) or
             [ns] + st.session_state.get("recommended_supporting",[]))[1:]
    icon  = pro.get("theme_icon") or ta.get("icon","📊")

    # ── COMPACT TOPBAR ────────────────────────────────────────────────────────
    st.markdown(f"""
    <div style="background:{G['bg']};padding:12px 32px 0;
                display:flex;align-items:center;gap:12px;flex-wrap:wrap">
      <div style="display:flex;align-items:center;gap:8px;flex-shrink:0">
        <div class="logo-mark">N</div>
        <span style="font-size:14px;font-weight:700;color:{G['text']};
                     letter-spacing:-0.02em">Find your Northstar</span>
      </div>
      <div style="flex:1;min-width:200px;"></div>
    </div>""", unsafe_allow_html=True)

    # ── FULL WIDTH AI SEARCH BAR ──────────────────────────────────────────────
    st.markdown("<div style='padding:10px 32px 0'>", unsafe_allow_html=True)
    ai_q = st.text_input("", key="global_ai_q",
        placeholder="✦  Ask anything — revenue by channel, trends, risks, anomalies, costs...",
        label_visibility="collapsed")
    if ai_q and ai_q != st.session_state.get("_last_query",""):
        st.session_state["_last_query"] = ai_q
        handle_ai_query(ai_q); st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    # ── AI ANSWER PANEL ───────────────────────────────────────────────────────
    if st.session_state.get("show_ai_panel"):
        render_ai_panel()

    # ── DATASET PILL + TABS ───────────────────────────────────────────────────
    st.markdown("<div style='padding:8px 32px 0'>", unsafe_allow_html=True)
    ns_pill = (f'<span style="background:linear-gradient(135deg,{G["accent"]},{G["accent_d"]});'
               f'color:#fff;border-radius:99px;padding:2px 12px;font-size:11px;'
               f'font-weight:600;margin-left:6px">⭐ {ns}</span>') if ns else ""
    st.markdown(f"""
    <div style="display:flex;align-items:center;justify-content:space-between;
                flex-wrap:wrap;gap:8px;margin-bottom:8px">
      <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
        <span style="font-size:15px;font-weight:700;color:{G['text']}">{icon} {dname}</span>
        <span style="background:{G['surface']};border:1px solid {G['border']};
                     border-radius:6px;padding:2px 8px;font-size:11px;color:{G['muted']}">
          {pro.get('dataset_type','Analytics')} &nbsp;·&nbsp; {pro.get('shape',('?',))[0]:,} rows
        </span>{ns_pill}
      </div>
      <div style="display:flex;gap:8px">
      </div>
    </div>""", unsafe_allow_html=True)

    # Tab buttons inline with dataset info
    tc = st.columns([1,1,1,5])
    for col,(tk,tl) in zip(tc[:3],[("summary","📊 Overview"),("insights","🤖 AI Insights"),("chat","💬 Chat")]):
        btype = "primary" if st.session_state.dashboard_tab==tk else "secondary"
        if col.button(tl, key=f"t_{tk}", type=btype, use_container_width=True):
            st.session_state.dashboard_tab=tk; st.rerun()

    # New + Re-setup in last column
    with tc[3]:
        x1,x2,_,_,_ = st.columns(5)
        if x1.button("＋ New", key="tb_new", use_container_width=True):
            st.session_state.screen="landing"; st.rerun()
        if x2.button("⭐ Re-setup", key="tb_re", use_container_width=True):
            ta2 = st.session_state.get("theme_analysis") or {}
            st.session_state.q_index = len(ta2.get("questions",[]))
            st.session_state.onboarding_phase="questioning"
            st.session_state.screen="onboarding"; st.rerun()

    st.markdown(f'<div style="height:1px;background:{G["border"]};margin:8px 0"></div>',
                unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    tab = st.session_state.dashboard_tab
    st.markdown("<div style='padding:0 32px 40px'>", unsafe_allow_html=True)

    # ══ OVERVIEW ══════════════════════════════════════════════════════════════
    if tab == "summary":
        dt     = pro.get("dataset_type","")
        anom_n = anoms.get("anomaly_count",0)
        top_a  = (anoms.get("top_anomalies") or [{}])[0].get("description","")

        def _kv(k, fallback=0):
            # Support fallback chain: _kv('key1', _kv('key2', 0))
            v = kpis.get(k)
            if v is None:
                v = fallback
            if isinstance(v, str) and v not in ("0", "0.0", ""):
                return v  # already formatted from nested _kv call
            return fmt_val(float(v)) if isinstance(v,(int,float)) else str(v)

        # Fix snap routing — also check for Retail
        def _snap_key(dt):
            for k in ["Marketing","SaaS","Fintech","Retail","E-commerce","Workforce"]:
                if k in dt:
                    return k
            return "other"
        _sk = _snap_key(dt)

        import re as _re_snap
        def _md(text):
            t = _re_snap.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', str(text))
            return t

        snap = {
            "Marketing": [
                f"Total Revenue <strong>{_kv('Total Revenue')}</strong> &nbsp;·&nbsp; Avg ROI <strong>{_kv('Avg ROI')}</strong> &nbsp;·&nbsp; Conversions <strong>{_kv('Total Conversions')}</strong>",
                f"Total Leads <strong>{_kv('Total Leads')}</strong> &nbsp;·&nbsp; Avg Acquisition Cost <strong>{_kv('Avg Acquisition Cost')}</strong>",
            ],
            "SaaS": [
                f"MRR <strong>{_kv('Total MRR')}</strong> &nbsp;·&nbsp; Churn <strong>{kpis.get('Churn Rate',0)}%</strong> &nbsp;·&nbsp; Conversion <strong>{kpis.get('Conversion Rate',0)}%</strong>",
            ],
            "Fintech": [
                f"Volume <strong>{_kv('Total Volume (USD)')}</strong> &nbsp;·&nbsp; Fraud <strong>{kpis.get('Fraud Rate',0)}%</strong> &nbsp;·&nbsp; Success <strong>{kpis.get('Success Rate',0)}%</strong>",
            ],
            "E-commerce": [
                f"Revenue <strong>{_kv('Total Revenue (GMV)', _kv('Total GMV (USD)', _kv('Total Revenue')))}</strong> &nbsp;·&nbsp; AOV <strong>{_kv('Average Order Value (AOV)', _kv('Avg Order Value (USD)'  ))}</strong>",
            ],
            "Retail": [
                f"Revenue <strong>{_kv('Total Revenue (GMV)', _kv('Total Revenue'))}</strong> &nbsp;·&nbsp; AOV <strong>{_kv('Average Order Value (AOV)', _kv('Avg Order Value (USD)'))}</strong> &nbsp;·&nbsp; Units <strong>{_kv('Units Sold')}</strong>",
            ],
            "Workforce": [
                f"Headcount <strong>{kpis.get('Total Headcount',0):,}</strong> &nbsp;·&nbsp; Attrition <strong>{kpis.get('Attrition Rate',0)}%</strong> &nbsp;·&nbsp; Engagement <strong>{kpis.get('Avg Engagement Score',0)}</strong>",
            ],
        }
        lines = snap.get(_sk, [f"<strong>{pro.get('shape',('?',))[0]:,}</strong> records &nbsp;·&nbsp; <strong>{anom_n}</strong> anomalies."])
        if anom_n:
            lines.append(f"<strong>{anom_n}</strong> anomalies detected across dataset.")

        # 1. Executive Summary — compact
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,{G['accent_lt']},rgba(92,95,239,0.02));
                    border:1px solid rgba(92,95,239,0.15);border-radius:16px;
                    padding:22px 26px;margin-bottom:16px">
          <div style="display:flex;align-items:center;gap:8px;margin-bottom:12px">
            <span style="background:{G['accent_lt']};border:1px solid rgba(92,95,239,0.20);
                         border-radius:99px;padding:3px 12px;font-size:11px;
                         font-weight:600;color:{G['accent']}">✦ AI Executive Summary</span>
          </div>
          <div style="font-size:15px;color:{G['text2']};line-height:1.8">
            {"<br>".join(lines)}
          </div>
          {f'<div style="margin-top:12px;padding:10px 14px;background:rgba(92,95,239,0.06);border:1px solid rgba(92,95,239,0.14);border-radius:10px;font-size:13px;color:{G["text2"]}"><strong style="color:{G["accent"]}">🎯 </strong>{top_a}</div>' if top_a else ''}
        </div>""", unsafe_allow_html=True)

        # 2. North Star — full width hero + chart
        if ns:
            ns_val  = kpis.get(ns)
            ns_meta = next((m for m in ta.get("metric_options",[]) if m["name"]==ns), {})
            if isinstance(ns_val,(int,float)):
                val_str = fmt_val(float(ns_val))
                val_section = f'<div style="font-size:48px;font-weight:800;color:#fff;letter-spacing:-0.03em;margin-top:10px;line-height:1">{val_str}</div>'
            else:
                val_section = ""
            why_text = ns_meta.get("why","")
            ns_html = (
                f'<div class="ns-hero" style="margin-bottom:16px">' +
                f'<div style="font-size:10px;font-weight:700;color:rgba(255,255,255,0.55);text-transform:uppercase;letter-spacing:0.10em;margin-bottom:6px">⭐ North Star Metric</div>' +
                f'<div style="font-size:22px;font-weight:700;color:#fff">{ns}</div>' +
                f'<div style="font-size:12px;color:rgba(255,255,255,0.68);margin-top:4px">{why_text}</div>' +
                val_section +
                f'</div>'
            )
            st.markdown(ns_html, unsafe_allow_html=True)

            if pro.get("primary_date_col"):
                st.markdown('<span class="sec-label">Historical Trend — Interactive</span>',
                            unsafe_allow_html=True)
                render_north_star_chart(df, pro, kpis, ns, "light", key_prefix="dash_ns")

        # 3. Supporting metrics
        if sup:
            st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
            render_supporting_metric_cards(df, pro, kpis, sup, "light", key_prefix="dash_sup")

        # 4. Two-column layout: KPI cards + segment charts
        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        scalar = {k:v for k,v in kpis.items()
                  if isinstance(v,(int,float)) and format_kpi_value(k,v)}
        items  = list(scalar.items())[:8]
        if items:
            st.markdown('<span class="sec-label">Key Metrics</span>', unsafe_allow_html=True)
            cols = st.columns(4)
            for i,(k,v) in enumerate(items):
                cols[i%4].metric(k, format_kpi_value(k,v))

        # 5. Charts grid
        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        st.markdown('<span class="sec-label">Segment Breakdown</span>', unsafe_allow_html=True)
        render_segment_charts(kpis, pro, "light")
        if "Funnel" in kpis:
            render_funnel_chart(kpis, "light")

        # 6. Anomalies collapsible
        if anoms.get("anomaly_summary"):
            st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)
            with st.expander(f"⚠️  {anom_n} anomalies detected", expanded=False):
                sev = {"critical":"🔴","high":"🟠","medium":"🟡","low":"🟢"}
                for a in anoms.get("anomaly_summary",[]):
                    st.markdown(f"{sev.get(a.get('severity','medium'),'🟡')}  {a.get('description','')}")
                if anoms.get("zscore_anomalies"):
                    st.dataframe(pd.DataFrame(anoms["zscore_anomalies"]),
                                 use_container_width=True, hide_index=True)

    # ══ AI INSIGHTS ═══════════════════════════════════════════════════════════
    elif tab == "insights":
        def _empty(icon, title, sub):
            st.markdown(f"""
            <div style="background:{G['surface']};border:1.5px dashed {G['border2']};
                        border-radius:14px;padding:40px;text-align:center;margin-top:12px">
              <div style="font-size:26px;margin-bottom:10px">{icon}</div>
              <div style="font-size:14px;font-weight:500;color:{G['text']}">{title}</div>
              <div style="font-size:12px;color:{G['muted']};margin-top:4px">{sub}</div>
            </div>""", unsafe_allow_html=True)

        cl, cr = st.columns(2, gap="large")
        with cl:
            st.markdown('<span class="sec-label">AI Insights</span>', unsafe_allow_html=True)
            if st.button("✨  Generate Insights", type="primary", key="gi", use_container_width=True):
                with st.spinner("Analyzing..."):
                    st.session_state.insights = generate_insights(pro, kpis, anoms)
            if st.session_state.get("insights"):
                st.markdown(f'<div class="insight-card">{st.session_state["insights"]}</div>',
                            unsafe_allow_html=True)
            else:
                _empty("🤖","Generate AI Insights","References your actual data values")

        with cr:
            st.markdown('<span class="sec-label">Strategic Recommendations</span>', unsafe_allow_html=True)
            if st.button("🎯  Generate Recommendations", type="primary", key="gr", use_container_width=True):
                with st.spinner("Generating..."):
                    st.session_state.recommendations = generate_recommendations(pro, kpis, anoms)
            if st.session_state.get("recommendations"):
                st.markdown(f'<div class="insight-card">{st.session_state["recommendations"]}</div>',
                            unsafe_allow_html=True)
            else:
                _empty("🎯","Generate Recommendations","Prioritised strategic actions")

        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
        st.markdown('<span class="sec-label">Executive Summary</span>', unsafe_allow_html=True)
        if st.button("📋  Generate Full Executive Summary", key="ge"):
            with st.spinner("Generating (15-20s)..."):
                st.session_state.exec_summary = generate_executive_summary(pro, kpis, anoms, df)
        if st.session_state.get("exec_summary"):
            st.markdown(f'<div class="insight-card">{st.session_state["exec_summary"]}</div>',
                        unsafe_allow_html=True)
            st.download_button("📥  Download",
                               data=st.session_state["exec_summary"],
                               file_name=f"{dname}_summary.txt", mime="text/plain")

        with st.expander("🔍  Data Explorer", expanded=False):
            c1,c2,c3,c4 = st.columns(4)
            c1.metric("Rows",    f"{pro.get('shape',('?',))[0]:,}")
            c2.metric("Columns", pro.get('shape',('?','?'))[1])
            c3.metric("Numeric", len(pro.get('numeric_columns',[])))
            c4.metric("Date",    len(pro.get('date_columns',[])))
            st.dataframe(df.head(50), use_container_width=True)

    # ══ CHAT ══════════════════════════════════════════════════════════════════
    elif tab == "chat":
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,{G['accent_lt']},rgba(92,95,239,0.02));
                    border:1px solid rgba(92,95,239,0.15);border-radius:16px;
                    padding:18px 22px;margin-bottom:16px;
                    display:flex;align-items:center;gap:12px">
          <div style="width:36px;height:36px;border-radius:10px;background:{G['accent']};
                      display:flex;align-items:center;justify-content:center;
                      color:#fff;font-size:16px;font-weight:700;flex-shrink:0">✦</div>
          <div>
            <div style="font-size:14px;font-weight:600;color:{G['text']}">
              Ask Northstar AI about {dname}</div>
            <div style="font-size:12px;color:{G['muted']}">
              Conversational analytics — trends, breakdowns, risks, comparisons</div>
          </div>
        </div>""", unsafe_allow_html=True)
        render_chat_interface(df, pro, kpis, anoms, "light")

    st.markdown("</div>", unsafe_allow_html=True)
