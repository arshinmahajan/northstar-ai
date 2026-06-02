"""
data_profiler.py
Smart theme detection — open-ended, handles any dataset type.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any

KPI_KEYWORDS = {
    "revenue":    ["revenue","mrr","arr","gmv","sales","income","amount","value","total","gross","cogs","roi"],
    "churn":      ["churn","attrited","churned","cancelled","unsubscribed"],
    "conversion": ["converted","conversion","purchased","purchase","signed_up","conversions","leads"],
    "engagement": ["sessions","dau","mau","active","visits","pageviews","views","rating","engagement","clicks","impressions"],
    "retention":  ["retention","returning","repeat"],
    "risk":       ["fraud","risk","flagged","anomaly"],
    "cost":       ["cost","salary","spend","expense","labor","acquisition_cost","cpc","cpm"],
    "performance":["performance","score","nps","rating","margin","roi","roas"],
}

DATE_KEYWORDS    = ["date","time","timestamp","created","updated","signup","hire","at"]
ID_KEYWORDS      = ["id","uuid","key","code","ref","number","invoice"]
REGION_KEYWORDS  = ["region","country","location","city","state","office","geo","branch"]
SEGMENT_KEYWORDS = ["plan","tier","segment","category","type","level","device","channel",
                    "department","cohort","gender","source","status","payment","product",
                    "line","customer","campaign_type","target_audience","language","channel_used"]

# ── Theme scoring map ─────────────────────────────────────────────────────────
THEME_RULES = [
    {
        "name":     "Marketing / Campaign Analytics",
        "icon":     "📣",
        "keywords": ["campaign","impression","click","lead","conversion","acquisition_cost",
                     "roi","roas","ctr","cpc","cpm","channel_used","campaign_type",
                     "target_audience","ad_spend","creative"],
        "weight":   3,
    },
    {
        "name":     "SaaS / Product Analytics",
        "icon":     "🚀",
        "keywords": ["mrr","arr","churn","plan","subscription","activation","feature",
                     "cohort","trial","saas","dau","mau"],
        "weight":   3,
    },
    {
        "name":     "Fintech / Transactions",
        "icon":     "💳",
        "keywords": ["transaction","fraud","transfer","payment_method","swift","iban",
                     "wallet","crypto","risk_score","fraud_flag","transaction_type","account"],
        "weight":   3,
    },
    {
        "name":     "E-commerce / Retail",
        "icon":     "🛍️",
        "keywords": ["product","quantity","unit price","total","invoice","cogs","gross",
                     "sku","order","cart","checkout","customer type","branch","rating",
                     "payment","supermarket","retail","shop","store","purchase","item"],
        "weight":   2,
    },
    {
        "name":     "Workforce / HR Analytics",
        "icon":     "👥",
        "keywords": ["salary","employee","department","tenure","attrition","hire",
                     "headcount","performance_score","overtime","position","manager"],
        "weight":   3,
    },
    {
        "name":     "Supply Chain / Operations",
        "icon":     "🏭",
        "keywords": ["inventory","shipment","supplier","warehouse","lead_time","sku",
                     "stock","delivery","logistics","procurement","fulfillment"],
        "weight":   3,
    },
    {
        "name":     "Healthcare / Clinical Analytics",
        "icon":     "🏥",
        "keywords": ["patient","diagnosis","treatment","hospital","clinical","medication",
                     "doctor","prescription","icd","procedure","admission"],
        "weight":   3,
    },
    {
        "name":     "Financial / Accounting Analytics",
        "icon":     "💰",
        "keywords": ["balance","ledger","debit","credit","p&l","profit","loss",
                     "fiscal","quarter","expense","budget","forecast","asset","liability"],
        "weight":   2,
    },
    {
        "name":     "Customer Support / CX Analytics",
        "icon":     "🎧",
        "keywords": ["ticket","resolution","sla","csat","nps","support","agent",
                     "complaint","response_time","escalation","satisfaction"],
        "weight":   3,
    },
]


def profile_dataframe(df: pd.DataFrame) -> Dict[str, Any]:
    profile: Dict[str, Any] = {
        "shape": df.shape, "columns": list(df.columns),
        "dtypes": {}, "semantic_types": {}, "kpi_columns": {},
        "date_columns": [], "numeric_columns": [], "categorical_columns": [],
        "segment_columns": [], "region_columns": [], "id_columns": [],
        "null_rates": {}, "summary_stats": {}, "cardinality": {}, "sample_values": {},
    }

    for col in df.columns:
        col_lower = col.lower().replace(" ","_")
        series    = df[col]
        profile["dtypes"][col]        = str(series.dtype)
        profile["null_rates"][col]    = round(float(series.isna().mean()), 4)
        profile["cardinality"][col]   = int(series.nunique())
        profile["sample_values"][col] = series.dropna().unique()[:5].tolist()

        sem = _infer_semantic_type(col_lower, series)
        profile["semantic_types"][col] = sem

        if sem == "date":
            profile["date_columns"].append(col)
            try: df[col] = pd.to_datetime(df[col], errors="coerce")
            except: pass
        elif sem == "numeric":
            profile["numeric_columns"].append(col)
            try:
                s = pd.to_numeric(series, errors="coerce")
                profile["summary_stats"][col] = {
                    "mean":   round(float(s.mean(skipna=True)), 4),
                    "median": round(float(s.median(skipna=True)), 4),
                    "std":    round(float(s.std(skipna=True)),  4),
                    "min":    round(float(s.min(skipna=True)),  4),
                    "max":    round(float(s.max(skipna=True)),  4),
                }
            except: pass
        elif sem == "segment":
            profile["segment_columns"].append(col)
            profile["categorical_columns"].append(col)
        elif sem == "region":
            profile["region_columns"].append(col)
            profile["categorical_columns"].append(col)
        elif sem == "categorical":
            profile["categorical_columns"].append(col)
        elif sem == "id":
            profile["id_columns"].append(col)

    profile["kpi_columns"]      = _infer_kpis(profile["numeric_columns"] + profile["categorical_columns"], df)
    profile["primary_date_col"] = profile["date_columns"][0] if profile["date_columns"] else None
    profile["dataset_type"]     = _guess_dataset_type(profile, df)
    profile["theme_icon"]       = _get_theme_icon(profile["dataset_type"])
    return profile


def _infer_semantic_type(col_lower: str, series: pd.Series) -> str:
    if any(kw in col_lower for kw in ID_KEYWORDS) and series.nunique() > 50:
        return "id"
    if any(kw in col_lower for kw in DATE_KEYWORDS):
        return "date"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "date"
    if series.dtype == object:
        sample = series.dropna().head(5)
        try:
            pd.to_datetime(sample, errors="raise")
            return "date"
        except: pass
    if any(kw in col_lower for kw in REGION_KEYWORDS):
        return "region"
    if any(kw in col_lower for kw in SEGMENT_KEYWORDS):
        return "segment"
    if pd.api.types.is_numeric_dtype(series):
        return "numeric"
    if series.dtype == object:
        return "categorical"
    return "other"


def _infer_kpis(columns: List[str], df: pd.DataFrame) -> Dict[str, List[str]]:
    kpi_map = {cat: [] for cat in KPI_KEYWORDS}
    for col in columns:
        col_lower = col.lower().replace(" ","_")
        for cat, keywords in KPI_KEYWORDS.items():
            if any(kw in col_lower for kw in keywords):
                kpi_map[cat].append(col)
    return {k: v for k,v in kpi_map.items() if v}


def _guess_dataset_type(profile: Dict, df: pd.DataFrame) -> str:
    """
    Open-ended theme detection via keyword scoring.
    Handles any dataset type — not limited to predefined list.
    """
    all_cols   = " ".join(c.lower() for c in profile["columns"])
    all_sample = " ".join(
        " ".join(str(v).lower() for v in profile["sample_values"].get(c, []))
        for c in profile["segment_columns"][:5]
    )
    combined = all_cols + " " + all_sample

    scores = {}
    for rule in THEME_RULES:
        score = sum(rule["weight"] for kw in rule["keywords"] if kw in combined)
        # Boost for exact column name matches
        for kw in rule["keywords"]:
            if any(kw == c.lower().replace(" ","_") for c in profile["columns"]):
                score += rule["weight"] * 2
        if score > 0:
            scores[rule["name"]] = score

    if not scores:
        return "Business Analytics"

    best = max(scores, key=scores.get)
    # Only return if meaningfully scored (avoid false positives)
    if scores[best] >= rule["weight"]:
        return best
    return "Business Analytics"


def _get_theme_icon(dataset_type: str) -> str:
    for rule in THEME_RULES:
        if rule["name"] == dataset_type:
            return rule["icon"]
    return "📊"


def summarize_profile(profile: Dict) -> str:
    lines = [
        f"Dataset Type: {profile['dataset_type']}",
        f"Shape: {profile['shape'][0]:,} rows × {profile['shape'][1]} columns",
        f"Date columns: {profile['date_columns'] or 'None'}",
        f"Numeric KPI columns: {profile['numeric_columns']}",
        f"Segment columns: {profile['segment_columns']}",
        f"Detected KPI categories: {list(profile['kpi_columns'].keys())}",
    ]
    if profile["summary_stats"]:
        lines.append("\nKey statistics:")
        for col, stats in list(profile["summary_stats"].items())[:6]:
            lines.append(f"  {col}: mean={stats['mean']}, min={stats['min']}, max={stats['max']}")
    return "\n".join(lines)
