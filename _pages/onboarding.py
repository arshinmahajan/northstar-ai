"""
_pages/onboarding.py
Full North Star onboarding flow:
  Step 1: Upload CSV or pick demo
  Step 2: AI analyzes theme (with fallback)
  Step 3: Guided 2-3 question chat (chips for metric selection)
  Step 4: Summary confirmation card with North Star value + chart
  Step 5: Navigate to dashboard
"""

import streamlit as st
import pandas as pd
from typing import Dict

from data import DEMO_DATASETS
from core.data_profiler import profile_dataframe
from core.kpi_engine import compute_kpis, format_kpi_value
from core.anomaly_engine import detect_anomalies
from core.metric_advisor import detect_theme_and_suggest, guided_response
from core.north_star_chart import (
    render_north_star_chart,
    render_supporting_metric_cards,
    detect_granularity,
)


def _reset_session(df, name):
    st.session_state.update({
        "df": df, "dataset_name": name,
        "profile": None, "kpis": None, "anomalies": None,
        "exec_summary": None, "insights": None, "recommendations": None,
        "advisor_chat": [], "north_star_chosen": False,
        "chosen_metrics": [], "north_star_metric": None,
        "theme_analysis": None, "onboarding_step": "analyzing",
        "chat_history": [], "q_index": 0, "recommended_metric": None,
        "confirming": False,
    })


def render(T: Dict):
    """Main entry point called from app.py."""
    dark = T["dark"]

    st.markdown('<div class="ns-badge">⭐ North Star Setup — Interactive AI Onboarding</div>',
                unsafe_allow_html=True)
    st.markdown(f'<h2 style="color:{T["TEXT"]};font-size:20px;font-weight:600;margin-bottom:4px">'
                f"Let's find your most important metric</h2>", unsafe_allow_html=True)
    st.markdown(f'<p style="font-size:13px;color:{T["MUTED"]};margin-bottom:16px">'
                f"Upload any dataset. Northstar AI detects the theme, asks 2–3 focused questions, "
                f"then recommends your North Star metric and builds a personalized dashboard.</p>",
                unsafe_allow_html=True)

    # ── STEP 1: No data yet ───────────────────────────────────────────────────
    if "df" not in st.session_state or st.session_state.get("df") is None \
            or st.session_state.get("onboarding_step") == "upload":
        _render_upload(T)
        st.stop()

    # ── Run engines ───────────────────────────────────────────────────────────
    df           = st.session_state["df"]
    dataset_name = st.session_state.get("dataset_name", "Dataset")

    if st.session_state.get("profile") is None:
        with st.spinner("Profiling your dataset..."):
            st.session_state["profile"] = profile_dataframe(df)
    if st.session_state.get("kpis") is None:
        with st.spinner("Computing KPIs..."):
            st.session_state["kpis"] = compute_kpis(df, st.session_state["profile"])
    if st.session_state.get("anomalies") is None:
        with st.spinner("Detecting anomalies..."):
            st.session_state["anomalies"] = detect_anomalies(df, st.session_state["profile"])

    profile   = st.session_state["profile"]
    kpis      = st.session_state["kpis"]
    anomalies = st.session_state["anomalies"]

    # ── STEP 2: AI theme analysis ─────────────────────────────────────────────
    if st.session_state.get("theme_analysis") is None:
        with st.spinner("🧠 Analyzing your dataset theme and metrics..."):
            ta = detect_theme_and_suggest(df, profile)
            st.session_state["theme_analysis"] = ta
            st.session_state["advisor_chat"] = [
                {"role": "assistant", "content": ta["conversation_opener"]}
            ]
            st.session_state["onboarding_step"] = "chatting"
            st.session_state["q_index"] = 0
        st.rerun()

    ta = st.session_state["theme_analysis"]

    # ── Dataset detected card ─────────────────────────────────────────────────
    freq, freq_label, _ = detect_granularity(df, profile.get("primary_date_col", ""))
    col_det, col_change = st.columns([4, 1])
    with col_det:
        st.markdown(f"""
        <div style="background:{T['CARD']};border:1px solid {T['BORDER']};border-radius:14px;
                    padding:14px 18px;margin-bottom:14px;display:flex;align-items:center;gap:12px">
          <div style="font-size:22px">{ta['icon']}</div>
          <div>
            <div style="font-size:14px;font-weight:600;color:{T['TEXT']}">{ta['theme']}</div>
            <div style="font-size:12px;color:{T['MUTED']}">{dataset_name} · {profile['shape'][0]:,} rows · {freq_label} granularity detected</div>
          </div>
        </div>""", unsafe_allow_html=True)
    with col_change:
        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        if st.button("↺ Change dataset", use_container_width=True):
            for k in ["df","dataset_name","profile","kpis","anomalies","theme_analysis",
                      "advisor_chat","north_star_chosen","chosen_metrics","north_star_metric",
                      "q_index","recommended_metric","confirming","onboarding_step"]:
                st.session_state.pop(k, None)
            st.rerun()

    # ── STEP 4: Confirmation card ─────────────────────────────────────────────
    if st.session_state.get("confirming"):
        _render_confirmation(df, profile, kpis, ta, T)
        st.stop()

    # ── STEP 3: Guided chat ───────────────────────────────────────────────────
    _render_guided_chat(df, profile, kpis, ta, T)


# ─────────────────────────────────────────────────────────────────────────────
def _render_upload(T):
    up_col, demo_col = st.columns([1.2, 1])

    with up_col:
        st.markdown('<div class="ns-panel">', unsafe_allow_html=True)
        st.markdown(f'<div style="font-size:14px;font-weight:600;color:{T["TEXT"]};margin-bottom:8px">⬆️ Upload your CSV</div>', unsafe_allow_html=True)
        st.markdown(f'<p style="font-size:12px;color:{T["MUTED"]};margin-bottom:10px">Any CSV works — Kaggle, BI exports, spreadsheets. Northstar AI auto-detects schema, theme, and best metrics.</p>', unsafe_allow_html=True)
        uploaded = st.file_uploader("Drop CSV here", type=["csv"], label_visibility="collapsed")
        if uploaded:
            with st.spinner("Reading..."):
                df = pd.read_csv(uploaded)
                _reset_session(df, uploaded.name)
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    with demo_col:
        st.markdown('<div class="ns-panel">', unsafe_allow_html=True)
        st.markdown(f'<div style="font-size:14px;font-weight:600;color:{T["TEXT"]};margin-bottom:8px">🗂 Try a demo dataset</div>', unsafe_allow_html=True)
        demo_choice = st.selectbox("Choose demo", list(DEMO_DATASETS.keys()), label_visibility="collapsed")
        if st.button("🚀 Load Demo", type="primary", use_container_width=True):
            with st.spinner(f"Generating {demo_choice}..."):
                df = DEMO_DATASETS[demo_choice]()
                _reset_session(df, demo_choice)
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
def _render_guided_chat(df, profile, kpis, ta, T):
    metric_opts = ta.get("metric_options", [])
    ready       = st.session_state.get("q_index", 0) >= len(ta.get("questions", []))

    # ── Chat bubbles ──────────────────────────────────────────────────────────
    for msg in st.session_state.get("advisor_chat", []):
        if msg["role"] == "assistant":
            st.markdown(
                f'<div class="bubble-ai">🤖 <strong style="color:{T["ACCENT"]}">Northstar AI</strong>'
                f'<br>{msg["content"]}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<div class="bubble-wrap-me"><div class="bubble-me">{msg["content"]}</div></div>',
                unsafe_allow_html=True,
            )

    # ── Ready to recommend — show metric chips ────────────────────────────────
    if ready and not st.session_state.get("north_star_chosen"):
        st.markdown(f'<div style="font-size:12px;color:{T["MUTED"]};margin:14px 0 8px">'
                    f'Select your North Star metric:</div>', unsafe_allow_html=True)

        for i in range(0, len(metric_opts), 3):
            row_cols = st.columns(3)
            for j, col in enumerate(row_cols):
                if i + j < len(metric_opts):
                    m   = metric_opts[i + j]
                    rec = m["name"] == st.session_state.get("recommended_metric")
                    val = kpis.get(m["name"])
                    val_str = f" · {format_kpi_value(m['name'], val)}" if isinstance(val, (int, float)) else ""
                    label   = f"⭐ {m['name']}{val_str}" if rec else f"{m['name']}{val_str}"
                    btn_type = "primary" if rec else "secondary"
                    if col.button(label, key=f"chip_{m['id']}", use_container_width=True, type=btn_type):
                        st.session_state["north_star_metric"] = m["name"]
                        st.session_state["chosen_metrics"]    = [m["name"]] + ta.get("supporting", [])
                        st.session_state["north_star_chosen"] = True
                        st.session_state["confirming"]        = True
                        st.session_state.advisor_chat.append({
                            "role": "user",
                            "content": f"I've selected **{m['name']}** as my North Star metric."
                        })
                        st.rerun()

    # ── Still questioning — show answer chips ─────────────────────────────────
    elif not ready:
        q_idx   = st.session_state.get("q_index", 0)
        chips   = _get_answer_chips(q_idx, profile.get("dataset_type", ""))
        if chips:
            st.markdown(f'<div style="font-size:12px;color:{T["MUTED"]};margin:12px 0 6px">'
                        f'Quick answers:</div>', unsafe_allow_html=True)
            chip_cols = st.columns(len(chips))
            for ci, (chip_label, chip_val) in enumerate(chips):
                if chip_cols[ci].button(chip_label, key=f"ans_{q_idx}_{ci}", use_container_width=True):
                    _handle_answer(chip_val, profile, kpis, ta)
                    st.rerun()

        # Free-text only during questioning
        user_input = st.chat_input("Or type your answer...")
        if user_input:
            _handle_answer(user_input, profile, kpis, ta)
            st.rerun()


def _handle_answer(answer: str, profile, kpis, ta):
    st.session_state.advisor_chat.append({"role": "user", "content": answer})
    q_idx = st.session_state.get("q_index", 0)
    with st.spinner("Northstar AI is thinking..."):
        result = guided_response(answer, st.session_state.advisor_chat, profile, kpis, ta, q_idx)
    st.session_state.advisor_chat.append({"role": "assistant", "content": result["reply"]})
    st.session_state["q_index"]            = result["next_question_index"]
    st.session_state["recommended_metric"] = result["recommended_metric"]


def _get_answer_chips(q_idx: int, dataset_type: str):
    if q_idx == 0:
        if "SaaS" in dataset_type:
            return [("📈 Growing revenue","Growing revenue"),("🔄 Reducing churn","Reducing churn"),("💡 Improving engagement","Improving engagement")]
        elif "Fintech" in dataset_type:
            return [("📈 Revenue growth","Revenue growth"),("🛡 Fraud prevention","Fraud prevention"),("⚙️ Reliability","Operational reliability")]
        elif "E-commerce" in dataset_type:
            return [("🔝 Top of funnel","Top of funnel traffic"),("🛒 Cart abandonment","Cart abandonment"),("💳 Checkout drop-off","Checkout drop-off")]
        elif "Workforce" in dataset_type:
            return [("🧑 Reduce attrition","Reducing attrition"),("⭐ Performance","Improving performance"),("💰 Control costs","Controlling costs")]
        else:
            return [("📈 Revenue","Revenue growth"),("⚙️ Efficiency","Efficiency"),("🛡 Risk","Risk management")]
    elif q_idx == 1:
        return [("👔 C-Suite / Executives","C-Suite executives"),("📋 Product / Operations","Product and operations"),("📊 Analytics team","Analytics team")]
    return []


# ─────────────────────────────────────────────────────────────────────────────
def _render_confirmation(df, profile, kpis, ta, T):
    dark       = T["dark"]
    north_star = st.session_state.get("north_star_metric", "")
    supporting = st.session_state.get("chosen_metrics", [])[1:]
    metric_opts= ta.get("metric_options", [])
    ns_meta    = next((m for m in metric_opts if m["name"] == north_star), {})

    # Header
    st.markdown(f"""
    <div style="background:{T['CARD']};border:2px solid {T['ACCENT']};border-radius:18px;
                padding:20px 24px;margin-bottom:16px">
      <div style="font-size:11px;color:{T['ACCENT']};font-weight:600;
                  letter-spacing:0.08em;margin-bottom:6px">⭐ YOUR NORTH STAR METRIC</div>
      <div style="font-size:26px;font-weight:700;color:{T['TEXT']};margin-bottom:4px">{north_star}</div>
      <div style="font-size:13px;color:{T['MUTED']}">{ns_meta.get('why','Your primary performance indicator')}</div>
    </div>""", unsafe_allow_html=True)

    # Current value cards
    ns_val = kpis.get(north_star)
    if isinstance(ns_val, (int, float)):
        v1, v2, v3 = st.columns(3)
        v1.metric("Current value",     format_kpi_value(north_star, ns_val))
        v2.metric("Anomalies flagged", st.session_state["anomalies"].get("anomaly_count", 0))
        v3.metric("Dataset rows",      f"{profile['shape'][0]:,}")

    # Interactive North Star chart
    st.markdown(f'<div style="font-size:12px;font-weight:600;color:{T["MUTED"]};'
                f'text-transform:uppercase;letter-spacing:0.07em;margin:16px 0 8px">'
                f'Historical trend</div>', unsafe_allow_html=True)
    render_north_star_chart(df, profile, kpis, north_star, "dark" if dark else "light")

    # Supporting metric small cards
    if supporting:
        render_supporting_metric_cards(df, profile, kpis, supporting, "dark" if dark else "light")

    # Action buttons
    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([2, 1.5, 1])
    with c1:
        if st.button("🚀 Build my personalized dashboard →", type="primary", use_container_width=True):
            st.session_state.page = "dashboard"
            st.rerun()
    with c2:
        if st.button("↺ Choose a different metric", use_container_width=True):
            st.session_state["confirming"]        = False
            st.session_state["north_star_chosen"] = False
            st.session_state["north_star_metric"] = None
            st.session_state["q_index"]           = len(ta.get("questions", []))
            st.rerun()
    with c3:
        if st.button("💬 Keep chatting", use_container_width=True):
            st.session_state["confirming"] = False
            st.rerun()
