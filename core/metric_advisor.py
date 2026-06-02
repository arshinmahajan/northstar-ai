"""
metric_advisor.py
Dynamic metric advisor — works with ANY dataset type.
GPT generates metric options for unknown themes.
Rule-based fallback when no API key.
"""
import pandas as pd
from typing import Dict, List, Any, Optional
from config import OPENAI_API_KEY, OPENAI_MODEL

# ── Known theme → metric map ──────────────────────────────────────────────────
KNOWN_THEMES = {
    "Marketing / Campaign Analytics": {
        "icon": "📣",
        "north_star_options": [
            {"id":"revenue",      "name":"Total Revenue",              "col_hint":"revenue",          "agg":"sum",  "why":"End revenue generated from all campaigns"},
            {"id":"roi",          "name":"Return on Investment (ROI)", "col_hint":"roi",              "agg":"mean", "why":"Efficiency of marketing spend"},
            {"id":"conversions",  "name":"Total Conversions",          "col_hint":"conversions",      "agg":"sum",  "why":"Campaigns turning prospects into customers"},
            {"id":"leads",        "name":"Total Leads Generated",      "col_hint":"leads",            "agg":"sum",  "why":"Top-of-funnel volume and pipeline health"},
            {"id":"ctr",          "name":"Click-Through Rate (CTR)",   "col_hint":"clicks",           "agg":"mean", "why":"Engagement quality of campaign creatives"},
            {"id":"acq_cost",     "name":"Avg Acquisition Cost",       "col_hint":"acquisition_cost", "agg":"mean", "why":"Cost efficiency per customer acquired"},
        ],
        "supporting": ["Total Conversions","Return on Investment (ROI)","Avg Acquisition Cost"],
        "questions": [
            "What's your main campaign goal — **maximising revenue**, **reducing acquisition cost**, or **improving conversions**?",
            "Who will act on these insights — **CMO/executive**, **campaign managers**, or **performance analysts**?",
        ],
    },
    "SaaS / Product Analytics": {
        "icon": "🚀",
        "north_star_options": [
            {"id":"mrr",        "name":"Monthly Recurring Revenue (MRR)", "col_hint":"mrr",       "agg":"sum",  "why":"Core revenue health for subscription businesses"},
            {"id":"dau",        "name":"Daily Active Users (DAU)",        "col_hint":"active",    "agg":"count","why":"Product engagement and stickiness"},
            {"id":"churn_rate", "name":"Churn Rate",                      "col_hint":"churned",   "agg":"mean", "why":"Predicts future revenue loss"},
            {"id":"conversion", "name":"Free → Paid Conversion Rate",     "col_hint":"converted", "agg":"mean", "why":"Monetization efficiency"},
            {"id":"nps",        "name":"Net Promoter Score (NPS)",        "col_hint":"nps",       "agg":"mean", "why":"Customer satisfaction signal"},
            {"id":"activation", "name":"Feature Adoption Score",          "col_hint":"feature",   "agg":"mean", "why":"Depth of usage — leading retention indicator"},
        ],
        "supporting": ["Churn Rate","Conversion Rate","Avg NPS"],
        "questions": [
            "What's your primary goal — **growing revenue**, **reducing churn**, or **improving engagement**?",
            "Who will use these insights — **executives**, **product managers**, or **the whole team**?",
        ],
    },
    "Fintech / Transactions": {
        "icon": "💳",
        "north_star_options": [
            {"id":"volume",       "name":"Total Transaction Volume",  "col_hint":"amount",  "agg":"sum",  "why":"Core business scale indicator"},
            {"id":"fraud_rate",   "name":"Fraud Rate",                "col_hint":"fraud",   "agg":"mean", "why":"Risk health — impacts trust and losses"},
            {"id":"success_rate", "name":"Transaction Success Rate",  "col_hint":"status",  "agg":"mean", "why":"Operational reliability"},
            {"id":"avg_tx",       "name":"Average Transaction Value", "col_hint":"amount",  "agg":"mean", "why":"Revenue per transaction efficiency"},
            {"id":"risk_score",   "name":"Average Risk Score",        "col_hint":"risk",    "agg":"mean", "why":"Predictive risk signal"},
        ],
        "supporting": ["Fraud Rate","Success Rate","Avg Risk Score"],
        "questions": [
            "Is your primary concern **revenue growth**, **fraud prevention**, or **operational reliability**?",
            "Who is the main audience — **risk teams**, **finance leadership**, or **operations**?",
        ],
    },
    "E-commerce / Retail": {
        "icon": "🛍️",
        "north_star_options": [
            {"id":"total_revenue","name":"Total Revenue (GMV)",         "col_hint":"total",        "agg":"sum",  "why":"Total money flowing through your store"},
            {"id":"avg_order",    "name":"Average Order Value (AOV)",   "col_hint":"total",        "agg":"mean", "why":"Revenue quality per transaction"},
            {"id":"gross_income", "name":"Gross Income / Profit",       "col_hint":"gross_income", "agg":"sum",  "why":"Actual profit after cost of goods"},
            {"id":"quantity",     "name":"Units Sold",                  "col_hint":"quantity",     "agg":"sum",  "why":"Volume metric — reflects demand"},
            {"id":"rating",       "name":"Customer Satisfaction Rating","col_hint":"rating",       "agg":"mean", "why":"NPS proxy — predicts repeat purchases"},
        ],
        "supporting": ["Average Order Value (AOV)","Units Sold","Customer Satisfaction Rating"],
        "questions": [
            "What's your biggest focus — **growing revenue**, **improving margins**, or **customer satisfaction**?",
            "Who will use these insights — **store management**, **executives**, or **operations**?",
        ],
    },
    "Workforce / HR Analytics": {
        "icon": "👥",
        "north_star_options": [
            {"id":"attrition",   "name":"Attrition Rate",            "col_hint":"attrited",    "agg":"mean", "why":"Talent retention — high cost if elevated"},
            {"id":"engagement",  "name":"Employee Engagement Score", "col_hint":"engagement",  "agg":"mean", "why":"Leading indicator of productivity"},
            {"id":"performance", "name":"Average Performance Score", "col_hint":"performance", "agg":"mean", "why":"Workforce output signal"},
            {"id":"labor_cost",  "name":"Total Labor Cost",          "col_hint":"salary",      "agg":"sum",  "why":"Largest cost line for most orgs"},
            {"id":"tenure",      "name":"Average Tenure",            "col_hint":"tenure",      "agg":"mean", "why":"Org stability indicator"},
        ],
        "supporting": ["Attrition Rate","Avg Engagement Score","Avg Performance Score"],
        "questions": [
            "What's the main HR challenge — **reducing attrition**, **improving performance**, or **controlling costs**?",
            "Who is the audience — **CHRO/executives**, **HR business partners**, or **department heads**?",
        ],
    },
    "Supply Chain / Operations": {
        "icon": "🏭",
        "north_star_options": [
            {"id":"fulfillment",  "name":"Order Fulfillment Rate",    "col_hint":"fulfillment", "agg":"mean", "why":"On-time delivery — core ops health"},
            {"id":"lead_time",    "name":"Avg Lead Time (days)",      "col_hint":"lead_time",   "agg":"mean", "why":"Speed of supply chain"},
            {"id":"inventory",    "name":"Inventory Turnover",        "col_hint":"inventory",   "agg":"mean", "why":"Efficiency of stock management"},
            {"id":"cost",         "name":"Total Operating Cost",      "col_hint":"cost",        "agg":"sum",  "why":"Cost base for operations"},
        ],
        "supporting": ["Avg Lead Time (days)","Order Fulfillment Rate","Total Operating Cost"],
        "questions": [
            "What's your ops priority — **reducing lead time**, **cutting costs**, or **improving fulfillment**?",
            "Who will use these insights — **COO/executive**, **operations managers**, or **procurement**?",
        ],
    },
    "Customer Support / CX Analytics": {
        "icon": "🎧",
        "north_star_options": [
            {"id":"csat",         "name":"Customer Satisfaction (CSAT)", "col_hint":"csat",           "agg":"mean", "why":"Core CX health signal"},
            {"id":"resolution",   "name":"First Contact Resolution Rate","col_hint":"resolution",     "agg":"mean", "why":"Quality of support interactions"},
            {"id":"response_time","name":"Avg Response Time",            "col_hint":"response_time",  "agg":"mean", "why":"Speed of support — directly affects CSAT"},
            {"id":"tickets",      "name":"Total Tickets Resolved",       "col_hint":"ticket",         "agg":"sum",  "why":"Volume and throughput metric"},
        ],
        "supporting": ["Customer Satisfaction (CSAT)","Avg Response Time","First Contact Resolution Rate"],
        "questions": [
            "What's your CX priority — **improving satisfaction**, **reducing response time**, or **scaling volume**?",
            "Who will use these — **CX director**, **support managers**, or **agents**?",
        ],
    },
}


def _get_client():
    if not OPENAI_API_KEY or OPENAI_API_KEY.startswith("your-"):
        return None
    try:
        from openai import OpenAI
        return OpenAI(api_key=OPENAI_API_KEY)
    except: return None


def _build_dynamic_metrics_gpt(df: pd.DataFrame, profile: Dict, theme: str) -> Dict:
    """Ask GPT to generate metric options for any unknown dataset."""
    client = _get_client()
    if not client:
        return None

    cols    = profile.get("numeric_columns", [])
    segs    = profile.get("segment_columns", [])
    sample  = df[cols[:6] + segs[:4]].head(3).to_string(index=False) if cols else ""

    try:
        import json
        prompt = f"""You are a data analytics expert. A user uploaded a dataset with this theme: "{theme}"

Numeric columns: {cols}
Segment columns: {segs}
Sample data:
{sample}

Generate a JSON response with metric recommendations for this specific dataset.
Respond ONLY with valid JSON, no markdown:
{{
  "icon": "single emoji representing {theme}",
  "north_star_options": [
    {{"id": "short_id", "name": "Metric Display Name", "col_hint": "column_name_hint", "agg": "sum|mean|count", "why": "1 sentence why this matters"}}
  ],
  "supporting": ["Metric Name 1", "Metric Name 2", "Metric Name 3"],
  "questions": [
    "What is your primary goal — **option A**, **option B**, or **option C**?",
    "Who will use these insights — **audience A**, **audience B**, or **audience C**?"
  ],
  "conversation_opener": "1 friendly sentence mentioning 2-3 column names from the data, then ask the first question above"
}}

Rules:
- north_star_options must reference ACTUAL columns from the dataset
- Generate exactly 5 north_star_options
- supporting must be 3 metric names that are subsets of north_star_options names
- Make it specific to {theme}, not generic"""

        r = client.chat.completions.create(
            model=OPENAI_MODEL, max_tokens=700,
            messages=[{"role":"user","content":prompt}],
            temperature=0.3,
        )
        text   = r.choices[0].message.content.strip()
        text   = text.replace("```json","").replace("```","").strip()
        parsed = json.loads(text)
        parsed["theme"]     = theme
        parsed["questions"] = parsed.get("questions", [])[:2]
        return parsed
    except Exception as e:
        return None


def _build_dynamic_metrics_rules(df: pd.DataFrame, profile: Dict, theme: str) -> Dict:
    """Rule-based fallback — builds metric options from actual numeric columns."""
    num_cols = profile.get("numeric_columns", [])
    seg_cols = profile.get("segment_columns", [])

    options = []
    seen = set()
    for col in num_cols[:6]:
        if col in seen: continue
        seen.add(col)
        # Guess aggregation
        col_lower = col.lower()
        if any(k in col_lower for k in ["rate","ratio","score","pct","percent","avg","mean","%"]):
            agg = "mean"
        elif any(k in col_lower for k in ["count","num","number","total","sum"]):
            agg = "sum"
        else:
            agg = "sum"

        options.append({
            "id":       col.lower().replace(" ","_")[:12],
            "name":     col.replace("_"," ").title(),
            "col_hint": col.lower(),
            "agg":      agg,
            "why":      f"Key {theme} performance indicator from your dataset",
        })

    supporting = [o["name"] for o in options[1:4]]
    col_sample = ", ".join(f"**{c}**" for c in (num_cols[:2] + seg_cols[:1]))

    return {
        "theme":    theme,
        "icon":     "📊",
        "north_star_options": options or [{"id":"records","name":"Total Records","col_hint":"","agg":"count","why":"Volume indicator"}],
        "supporting": supporting,
        "questions": [
            "What business outcome matters most — **growth**, **efficiency**, or **risk management**?",
            "Who will act on these insights — **executives**, **managers**, or **analysts**?",
        ],
        "conversation_opener": (
            f"I analyzed your {theme} dataset — I can see columns like {col_sample}. "
            f"Let's find your North Star metric. What business outcome matters most — "
            f"**growth**, **efficiency**, or **risk management**?"
        ),
    }


def detect_theme_and_suggest(df: pd.DataFrame, profile: Dict) -> Dict:
    dataset_type = profile.get("dataset_type", "Business Analytics")

    # 1. Check if we have a known theme with predefined metrics
    known = KNOWN_THEMES.get(dataset_type)
    if known:
        col_sample = ", ".join(f"**{c}**" for c in profile.get("columns", [])[:3])
        opener = (
            f"I analyzed your dataset — I can see columns like {col_sample}. "
            f"This looks like a **{dataset_type}** dataset. "
            f"{known['questions'][0]}"
        )
        return {
            "theme":               dataset_type,
            "icon":                known["icon"],
            "metric_options":      known["north_star_options"],
            "supporting":          known["supporting"],
            "questions":           known["questions"],
            "conversation_opener": opener,
        }

    # 2. Unknown theme — try GPT first
    client = _get_client()
    if client:
        dynamic = _build_dynamic_metrics_gpt(df, profile, dataset_type)
        if dynamic and dynamic.get("north_star_options"):
            return {
                "theme":               dataset_type,
                "icon":                dynamic.get("icon","📊"),
                "metric_options":      dynamic["north_star_options"],
                "supporting":          dynamic.get("supporting",[]),
                "questions":           dynamic.get("questions",[]),
                "conversation_opener": dynamic.get("conversation_opener",""),
            }

    # 3. Full rule-based fallback
    return _build_dynamic_metrics_rules(df, profile, dataset_type)


def guided_response(user_message, conversation_history, profile, kpis, theme_analysis, question_index) -> Dict:
    questions   = theme_analysis.get("questions", [])
    metric_opts = theme_analysis.get("metric_options", [])
    next_q_idx  = question_index + 1
    ready       = next_q_idx >= len(questions)
    rule_rec    = _rule_based_recommendation(user_message, profile.get("dataset_type",""), metric_opts)
    client      = _get_client()

    if client:
        try:
            kpi_lines = [f"  {k}: {v}" for k,v in kpis.items() if isinstance(v,(int,float))][:10]
            opts_text = "\n".join([f"- {m['name']}: {m['why']}" for m in metric_opts])
            hist      = "\n".join([f"{'User' if m['role']=='user' else 'AI'}: {m['content']}"
                                   for m in conversation_history[-4:]])
            if ready:
                instr = (f"Based on this conversation, recommend ONE specific metric as the North Star. "
                         f"State it in 2 sentences referencing their goals and data values.")
            else:
                nq    = questions[next_q_idx] if next_q_idx < len(questions) else ""
                instr = f"Acknowledge in 1 sentence. Then ask: {nq}"

            prompt = f"""Dataset: {profile.get('dataset_type','')}
KPIs: {chr(10).join(kpi_lines)}
Options: {opts_text}
History: {hist}
User said: {user_message}
{instr}
Be warm and concise (2-4 sentences)."""

            r = client.chat.completions.create(
                model=OPENAI_MODEL, max_tokens=200,
                messages=[{"role":"user","content":prompt}], temperature=0.4,
            )
            reply = r.choices[0].message.content.strip()
        except:
            reply = _fallback_reply(question_index, questions, ready, rule_rec, kpis)
    else:
        reply = _fallback_reply(question_index, questions, ready, rule_rec, kpis)

    return {"reply":reply,"next_question_index":next_q_idx,
            "ready_to_recommend":ready,"recommended_metric":rule_rec}


def _fallback_reply(q_idx, questions, ready, recommended, kpis):
    if ready:
        val     = kpis.get(recommended, "N/A")
        val_str = f"{val:,.2f}" if isinstance(val, float) else str(val)
        return (f"Based on what you've shared, I recommend **{recommended}** as your North Star. "
                f"Current value: **{val_str}**. "
                f"Confirm below to build your personalized dashboard.")
    nq = questions[q_idx+1] if q_idx+1 < len(questions) else "Ready to pick your North Star?"
    return f"Got it — that's really helpful context! {nq}"


def _rule_based_recommendation(user_message, dataset_type, metric_opts):
    msg = user_message.lower()
    keyword_map = {
        "revenue":       ["revenue","money","sales","grow","total","income"],
        "roi":           ["roi","return","efficiency","roas"],
        "conversions":   ["convert","conversion","leads","funnel"],
        "churn":         ["churn","retain","retention","cancel"],
        "engagement":    ["engage","active","dau","usage","session","click","impression"],
        "fraud":         ["fraud","risk","security"],
        "attrition":     ["attrition","turnover","quit","leave"],
        "performance":   ["performance","output","score"],
        "total_revenue": ["revenue","sales","total","gross","money"],
        "avg_order":     ["average","order","aov","basket"],
    }
    scores = {m["id"]: 0 for m in metric_opts}
    for concept, keywords in keyword_map.items():
        if any(kw in msg for kw in keywords):
            for m in metric_opts:
                if concept in m["id"] or concept in m["name"].lower().replace(" ","_"):
                    scores[m["id"]] = scores.get(m["id"],0) + 2
    best = max(scores, key=scores.get) if scores else None
    for m in metric_opts:
        if m["id"] == best and scores.get(best,0) > 0:
            return m["name"]
    return metric_opts[0]["name"] if metric_opts else "Total Records"


def chat_metric_advisor(user_message, conversation_history, profile, kpis, theme_analysis) -> str:
    client = _get_client()
    if not client:
        return ("I'm in offline mode — add your OpenAI key to `.env` for full AI responses. "
                "Your dashboard is ready with all computed metrics.")
    try:
        kpi_lines = [f"  {k}: {v}" for k,v in kpis.items() if isinstance(v,(int,float))][:12]
        system = f"""You are Northstar AI, an expert data analyst.
Dataset: {profile.get('dataset_type','')}
Available KPIs: {chr(10).join(kpi_lines)}
Answer in 3-5 sentences. Reference actual numbers. Sound like a senior analyst."""
        msgs = [{"role":"system","content":system}] + conversation_history[-8:]
        msgs.append({"role":"user","content":user_message})
        r = client.chat.completions.create(
            model=OPENAI_MODEL, max_tokens=350, messages=msgs, temperature=0.4)
        return r.choices[0].message.content.strip()
    except Exception as e:
        return f"AI error: {str(e)}"
