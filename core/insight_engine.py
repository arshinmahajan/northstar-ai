"""
insight_engine.py — lazy client init, no crash without API key
"""
import pandas as pd
from typing import Dict, Any
from config import OPENAI_API_KEY, OPENAI_MODEL, MAX_TOKENS
from core.data_profiler import summarize_profile
from core.anomaly_engine import anomalies_to_text


def _get_client():
    if not OPENAI_API_KEY or OPENAI_API_KEY.startswith("your-"):
        return None
    try:
        from openai import OpenAI
        return OpenAI(api_key=OPENAI_API_KEY)
    except:
        return None


def _kpi_summary(kpis: Dict) -> str:
    lines = []
    for k, v in kpis.items():
        if isinstance(v, (int, float)):
            lines.append(f"  {k}: {v}")
        elif isinstance(v, dict) and len(v) <= 8:
            inner = ", ".join(f"{sk}={sv}" for sk, sv in list(v.items())[:6])
            lines.append(f"  {k}: {{{inner}}}")
    return "\n".join(lines[:30])


def _system(dataset_type: str) -> str:
    return f"""You are a senior data analyst specialising in {dataset_type}.
Rules:
- Reference actual numbers from the data
- Explain WHY, not just WHAT
- Identify risks and opportunities
- Write in confident, professional business language
- Use structured paragraphs, not generic bullets
- Keep responses focused and actionable
- Never hallucinate numbers not present in the data"""


def _no_key_msg(feature: str) -> str:
    return (f"⚠️ **OpenAI API key required** to generate {feature}.\n\n"
            f"Add your key to the `.env` file:\n```\nOPENAI_API_KEY=sk-...\n```")


def generate_executive_summary(profile, kpis, anomaly_results, df) -> str:
    client = _get_client()
    if not client:
        return _no_key_msg("executive summary")
    dt = profile.get("dataset_type", "Business Analytics")
    prompt = f"""Dataset: {dt}

=== PROFILE ===
{summarize_profile(profile)}

=== KPIs ===
{_kpi_summary(kpis)}

=== ANOMALIES ===
{anomalies_to_text(anomaly_results)}

Generate a structured executive summary:
1. **Business Health Overview** (2-3 sentences)
2. **Key Findings** (3-4 specific insights with numbers)
3. **Risks & Concerns** (2-3 issues)
4. **Growth Opportunities** (2-3 opportunities)
5. **Recommended Next Steps** (3 concrete actions)

Be specific, use actual numbers, write as a senior analyst presenting to a CEO."""
    try:
        r = client.chat.completions.create(
            model=OPENAI_MODEL, max_tokens=MAX_TOKENS,
            messages=[{"role":"system","content":_system(dt)},
                      {"role":"user","content":prompt}],
            temperature=0.4,
        )
        return r.choices[0].message.content
    except Exception as e:
        return f"⚠️ Error: {e}"


def generate_insights(profile, kpis, anomaly_results) -> str:
    client = _get_client()
    if not client:
        return _no_key_msg("AI insights")
    dt = profile.get("dataset_type", "Business Analytics")
    prompt = f"""Dataset: {dt}

KPIs:
{_kpi_summary(kpis)}

Anomalies:
{anomalies_to_text(anomaly_results)}

Generate 4-5 specific numbered insights. Each should:
- Reference a specific metric or anomaly
- Explain what it means for the business
- Be 2-3 sentences maximum
- Sound like a senior PM or analyst"""
    try:
        r = client.chat.completions.create(
            model=OPENAI_MODEL, max_tokens=800,
            messages=[{"role":"system","content":_system(dt)},
                      {"role":"user","content":prompt}],
            temperature=0.4,
        )
        return r.choices[0].message.content
    except Exception as e:
        return f"⚠️ Error: {e}"


def generate_recommendations(profile, kpis, anomaly_results) -> str:
    client = _get_client()
    if not client:
        return _no_key_msg("recommendations")
    dt = profile.get("dataset_type", "Business Analytics")
    prompt = f"""Dataset: {dt}

KPIs:
{_kpi_summary(kpis)}

Generate 5 prioritised strategic recommendations.
Format each as:
**[Priority: High/Medium/Low] Recommendation Title**
Rationale: Why this matters based on the data.
Action: Specific step to take.

Focus on growth, risk mitigation, operational improvements, and quick wins."""
    try:
        r = client.chat.completions.create(
            model=OPENAI_MODEL, max_tokens=900,
            messages=[{"role":"system","content":_system(dt)},
                      {"role":"user","content":prompt}],
            temperature=0.5,
        )
        return r.choices[0].message.content
    except Exception as e:
        return f"⚠️ Error: {e}"
