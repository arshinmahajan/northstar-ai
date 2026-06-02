"""
chat/copilot.py
Premium chat UI — consistent with app design, non-repetitive, conversational.
"""
import streamlit as st
import pandas as pd
from typing import Dict, List, Any
from openai import OpenAI
from config import OPENAI_API_KEY, OPENAI_MODEL
from core.data_profiler import summarize_profile
from core.kpi_engine import format_kpi_value
from core.anomaly_engine import anomalies_to_text

ACCENT = "#5C5FEF"

def _get_client():
    if not OPENAI_API_KEY or OPENAI_API_KEY.startswith("your-"):
        return None
    try:
        return OpenAI(api_key=OPENAI_API_KEY)
    except:
        return None


def _build_context(df, profile, kpis, anomaly_results) -> str:
    dataset_type = profile.get("dataset_type","Business Analytics")
    profile_text = summarize_profile(profile)
    kpi_lines    = [f"  {k}: {format_kpi_value(k,v)}" for k,v in kpis.items()
                    if isinstance(v,(int,float))][:20]
    anomaly_text = anomalies_to_text(anomaly_results)
    key_cols     = (profile.get("numeric_columns",[])[:4] +
                    profile.get("segment_columns",[])[:3] +
                    profile.get("date_columns",[])[:1])
    key_cols     = [c for c in key_cols if c in df.columns]
    sample       = df[key_cols].head(4).to_string(index=False) if key_cols else ""

    return f"""=== DATASET ===
Type: {dataset_type}
{profile_text}

=== KPIs ===
{chr(10).join(kpi_lines)}

=== ANOMALIES ===
{anomaly_text}

=== SAMPLE ROWS ===
{sample}"""


def _system_prompt(context, dataset_type) -> str:
    return f"""You are Northstar AI — an expert data analyst and product intelligence copilot.
You have already analyzed the user's {dataset_type} dataset. Use the context below.

{context}

Rules:
- Answer using ONLY data from the context
- Be specific — cite actual numbers and metrics
- Proactively mention risks or opportunities you spot
- Keep answers concise but insightful (3-6 sentences)
- Sound like a senior analyst, not a chatbot
- If asked for a chart/visual, describe what it shows in words (charts are rendered separately)
- Never repeat the same answer twice in a conversation"""


def _get_suggestions(profile: Dict) -> List[tuple]:
    dt = profile.get("dataset_type","")
    if "Marketing" in dt or "Campaign" in dt:
        return [
            ("📈 Revenue by channel", "What is total revenue broken down by channel?"),
            ("🎯 Best campaign type", "Which campaign type has the highest ROI?"),
            ("💡 Top segment", "Which customer segment generates the most conversions?"),
            ("⚠️ Biggest risk", "What are the biggest risks in this campaign data?"),
        ]
    elif "SaaS" in dt:
        return [
            ("📉 Why churn?", "Why is churn rate high and which plan is most affected?"),
            ("💰 MRR drivers", "What is driving MRR growth and where are the risks?"),
            ("🔄 Retention", "Which cohort has the best retention and why?"),
            ("⚠️ Anomalies", "What are the most critical anomalies in the data?"),
        ]
    elif "Fintech" in dt:
        return [
            ("🛡 Fraud hotspots", "Where is fraud rate highest and what's driving it?"),
            ("📈 Volume trends", "What does transaction volume trend look like?"),
            ("⚠️ Risk signals", "What are the top risk signals I should act on?"),
            ("🌍 By region", "Which region has the highest volume and fraud rate?"),
        ]
    elif "E-commerce" in dt or "Retail" in dt:
        return [
            ("💰 Top products", "Which product line generates the most revenue?"),
            ("⭐ Satisfaction", "What does customer satisfaction look like by branch?"),
            ("📊 Sales trend", "Show me the weekly revenue trend"),
            ("🏙️ By city", "Which city or branch has the highest sales?"),
        ]
    elif "Workforce" in dt:
        return [
            ("🧑 Attrition", "Which department has the highest attrition and why?"),
            ("💰 Labor cost", "What is the total labor cost breakdown by department?"),
            ("⭐ Performance", "Which level has the best performance scores?"),
            ("⚠️ Risk", "Who are the highest attrition risk employees?"),
        ]
    else:
        return [
            ("📊 Summarize", "Summarize this dataset for leadership"),
            ("⚠️ Risks", "What are the biggest risks in this data?"),
            ("🚀 Opportunities", "What growth opportunities do you see?"),
            ("📈 Top metric", "What is the most important metric to track?"),
        ]


def _call_gpt(system_prompt: str, history: List[Dict]) -> str:
    client = _get_client()
    if not client:
        return ("I'm in offline mode — add your OpenAI API key to the `.env` file to enable "
                "full AI responses. Your dashboard is still fully functional with computed KPIs, "
                "anomaly detection, and visualizations.")
    try:
        messages = [{"role":"system","content":system_prompt}] + history[-14:]
        r = client.chat.completions.create(
            model=OPENAI_MODEL, max_tokens=600,
            messages=messages, temperature=0.4,
        )
        return r.choices[0].message.content.strip()
    except Exception as e:
        return f"⚠️ AI error: {str(e)}"


def render_chat_interface(df, profile, kpis, anomaly_results, theme="light"):
    """Premium chat interface — clean, consistent, non-repetitive."""
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    context      = _build_context(df, profile, kpis, anomaly_results)
    dataset_type = profile.get("dataset_type","Analytics")
    sys_prompt   = _system_prompt(context, dataset_type)
    suggestions  = _get_suggestions(profile)

    # ── Suggestion chips (only show if chat is empty) ─────────────────────────
    if not st.session_state.chat_history:
        st.markdown(f"""
        <div style="background:#F7F8FC;border:1px solid #EAECF4;border-radius:14px;
                    padding:20px 22px;margin-bottom:16px">
          <div style="font-size:12px;font-weight:600;color:#667085;text-transform:uppercase;
                      letter-spacing:0.07em;margin-bottom:12px">Suggested questions</div>
          <div style="font-size:13px;color:#344054;line-height:1.6">
            Click any question below or type your own to start a conversation.
          </div>
        </div>""", unsafe_allow_html=True)

        c1, c2 = st.columns(2)
        for i, (label, question) in enumerate(suggestions):
            col = c1 if i % 2 == 0 else c2
            if col.button(label, key=f"sug_{i}", use_container_width=True):
                st.session_state.chat_history.append({"role":"user","content":question})
                with st.spinner("Analyzing..."):
                    reply = _call_gpt(sys_prompt, st.session_state.chat_history)
                st.session_state.chat_history.append({"role":"assistant","content":reply})
                st.rerun()

    # ── Chat history ──────────────────────────────────────────────────────────
    else:
        for msg in st.session_state.chat_history:
            if msg["role"] == "user":
                with st.chat_message("user", avatar="👤"):
                    st.markdown(msg["content"])
            else:
                with st.chat_message("assistant", avatar="🤖"):
                    st.markdown(msg["content"])

        # Clear button
        if st.button("🗑 Clear conversation", key="clear_chat"):
            st.session_state.chat_history = []
            st.rerun()

    # ── Input ─────────────────────────────────────────────────────────────────
    if prompt := st.chat_input(f"Ask anything about your {dataset_type} data...",
                                key="chat_input_main"):
        st.session_state.chat_history.append({"role":"user","content":prompt})
        with st.chat_message("user", avatar="👤"):
            st.markdown(prompt)
        with st.chat_message("assistant", avatar="🤖"):
            with st.spinner("Thinking..."):
                reply = _call_gpt(sys_prompt, st.session_state.chat_history)
            st.markdown(reply)
        st.session_state.chat_history.append({"role":"assistant","content":reply})
        st.rerun()
