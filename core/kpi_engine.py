"""
kpi_engine.py — fully fixed with type safety on all numeric ops
"""
import pandas as pd
import numpy as np
from typing import Dict, Any


def _safe_mean(series) -> float:
    try:
        s = pd.to_numeric(series, errors='coerce')
        v = s.mean(skipna=True)
        return float(v) if pd.notna(v) else 0.0
    except: return 0.0

def _safe_sum(series) -> float:
    try:
        s = pd.to_numeric(series, errors='coerce')
        v = s.sum(skipna=True)
        return float(v) if pd.notna(v) else 0.0
    except: return 0.0

def _safe_val(val) -> float:
    try:
        return float(val) if pd.notna(val) else 0.0
    except: return 0.0


def compute_kpis(df: pd.DataFrame, profile: Dict[str, Any]) -> Dict[str, Any]:
    dataset_type = profile.get("dataset_type", "")
    if "Marketing" in dataset_type or "Campaign" in dataset_type:
        return _marketing_kpis(df, profile)
    elif "SaaS" in dataset_type:
        return _saas_kpis(df, profile)
    elif "Fintech" in dataset_type:
        return _fintech_kpis(df, profile)
    elif "E-commerce / Retail" in dataset_type or "Retail" in dataset_type:
        # If it has funnel columns, use funnel engine
        funnel_cols = {"purchased","added_to_cart","reached_checkout","order_value_usd"}
        if funnel_cols.issubset(set(df.columns)):
            return _ecommerce_kpis(df, profile)
        return _retail_kpis(df, profile)
    elif "E-commerce" in dataset_type:
        return _ecommerce_kpis(df, profile)
    elif "Workforce" in dataset_type:
        return _workforce_kpis(df, profile)
    else:
        return _generic_kpis(df, profile)


def _saas_kpis(df: pd.DataFrame, profile: Dict) -> Dict:
    kpis = {}
    total = len(df)
    kpis["Total Users"]       = total

    if "churned" in df.columns:
        ch = pd.to_numeric(df["churned"], errors="coerce").fillna(0)
        kpis["Churned Users"] = int(ch.sum())
        kpis["Churn Rate"]    = round(float(ch.mean()) * 100, 2)
    else:
        kpis["Churned Users"] = 0; kpis["Churn Rate"] = 0

    if "converted" in df.columns:
        cv = pd.to_numeric(df["converted"], errors="coerce").fillna(0)
        kpis["Converted Users"]  = int(cv.sum())
        kpis["Conversion Rate"]  = round(float(cv.mean()) * 100, 2)

    if "mrr" in df.columns:
        kpis["Total MRR"]        = round(_safe_sum(df["mrr"]), 2)
        kpis["Avg MRR per User"] = round(_safe_mean(df["mrr"]), 2)

    if "feature_adoption_score" in df.columns:
        kpis["Avg Feature Score"] = round(_safe_mean(df["feature_adoption_score"]), 1)

    if "nps_score" in df.columns:
        kpis["Avg NPS"] = round(_safe_mean(df["nps_score"]), 1)

    if "active_days" in df.columns:
        kpis["Avg Active Days"] = round(_safe_mean(df["active_days"]), 1)

    if "plan" in df.columns:
        kpis["Plan Breakdown"] = df["plan"].value_counts().to_dict()

    if "region" in df.columns:
        kpis["Region Breakdown"] = df["region"].value_counts().to_dict()

    if "plan" in df.columns and "churned" in df.columns:
        ch2 = pd.to_numeric(df["churned"], errors="coerce").fillna(0)
        kpis["Churn by Plan"] = df.assign(_ch=ch2).groupby("plan")["_ch"].mean().mul(100).round(2).to_dict()

    if "region" in df.columns and "mrr" in df.columns:
        kpis["MRR by Region"] = df.groupby("region")["mrr"].apply(lambda x: round(_safe_sum(x),2)).to_dict()

    if "plan" in df.columns and "mrr" in df.columns:
        kpis["MRR by Plan"] = df.groupby("plan")["mrr"].apply(lambda x: round(_safe_sum(x),2)).to_dict()

    if "cohort" in df.columns and "churned" in df.columns:
        ch3 = pd.to_numeric(df["churned"], errors="coerce").fillna(0)
        kpis["Retention by Cohort"] = df.assign(_ch=ch3).groupby("cohort")["_ch"].apply(
            lambda x: round((1-float(x.mean()))*100,1)).to_dict()

    for date_col in ["last_active_date","signup_date"]:
        if date_col in df.columns:
            try:
                df["_date"] = pd.to_datetime(df[date_col], errors="coerce").dt.to_period("W").dt.to_timestamp()
                if "user_id" in df.columns:
                    kpis["Weekly Active Users"] = (
                        df.groupby("_date")["user_id"].count().reset_index()
                        .rename(columns={"_date":"date","user_id":"count"}).to_dict(orient="records"))
                if "mrr" in df.columns:
                    kpis["Weekly MRR"] = (
                        df.groupby("_date")["mrr"].apply(_safe_sum).reset_index()
                        .rename(columns={"_date":"date","mrr":"mrr"}).to_dict(orient="records"))
            except: pass
            break
    return kpis


def _fintech_kpis(df: pd.DataFrame, profile: Dict) -> Dict:
    kpis = {}
    kpis["Total Transactions"] = len(df)

    if "amount_usd" in df.columns:
        kpis["Total Volume (USD)"]    = round(_safe_sum(df["amount_usd"]), 2)
        kpis["Avg Transaction (USD)"] = round(_safe_mean(df["amount_usd"]), 2)

    if "is_fraud" in df.columns:
        fr = pd.to_numeric(df["is_fraud"], errors="coerce").fillna(0)
        kpis["Fraud Rate"] = round(float(fr.mean()) * 100, 2)

    if "status" in df.columns:
        kpis["Failed Transactions"] = int((df["status"] == "Failed").sum())
        kpis["Success Rate"]        = round((df["status"] == "Success").mean() * 100, 2)

    if "risk_score" in df.columns:
        kpis["Avg Risk Score"] = round(_safe_mean(df["risk_score"]), 1)

    if "region" in df.columns and "amount_usd" in df.columns:
        kpis["Volume by Region"] = df.groupby("region")["amount_usd"].apply(lambda x: round(_safe_sum(x),2)).to_dict()
    if "region" in df.columns and "is_fraud" in df.columns:
        fr2 = pd.to_numeric(df["is_fraud"], errors="coerce").fillna(0)
        kpis["Fraud by Region"]  = df.assign(_fr=fr2).groupby("region")["_fr"].mean().mul(100).round(2).to_dict()
    if "channel" in df.columns and "amount_usd" in df.columns:
        kpis["Volume by Channel"] = df.groupby("channel")["amount_usd"].apply(lambda x: round(_safe_sum(x),2)).to_dict()
    if "transaction_type" in df.columns and "amount_usd" in df.columns:
        kpis["Volume by Type"] = df.groupby("transaction_type")["amount_usd"].apply(lambda x: round(_safe_sum(x),2)).to_dict()

    for date_col in ["date","timestamp","created_at"]:
        if date_col in df.columns:
            try:
                df["_w"] = pd.to_datetime(df[date_col], errors="coerce").dt.to_period("W").dt.to_timestamp()
                if "amount_usd" in df.columns:
                    kpis["Weekly Volume"] = (
                        df.groupby("_w")["amount_usd"].apply(_safe_sum).round(2).reset_index()
                        .rename(columns={"_w":"date","amount_usd":"volume"}).to_dict(orient="records"))
                if "is_fraud" in df.columns:
                    fr3 = pd.to_numeric(df["is_fraud"], errors="coerce").fillna(0)
                    kpis["Weekly Fraud Rate"] = (
                        df.assign(_fr=fr3).groupby("_w")["_fr"].mean().mul(100).round(2).reset_index()
                        .rename(columns={"_w":"date","_fr":"fraud_rate"}).to_dict(orient="records"))
            except: pass
            break
    return kpis


def _ecommerce_kpis(df: pd.DataFrame, profile: Dict) -> Dict:
    kpis = {}
    kpis["Total Sessions"] = len(df)

    for col, key in [("purchased","Total Purchases"),("added_to_cart","Cart Adds"),("reached_checkout","Checkouts")]:
        if col in df.columns:
            v = pd.to_numeric(df[col], errors="coerce").fillna(0)
            kpis[key] = int(v.sum())
            kpis[f"{col.replace('_',' ').title()} Rate"] = round(float(v.mean())*100, 2)

    if "order_value_usd" in df.columns:
        kpis["Total GMV (USD)"]       = round(_safe_sum(df["order_value_usd"]), 2)
        purch = df[pd.to_numeric(df.get("purchased",pd.Series([1]*len(df))), errors="coerce").fillna(0) > 0]
        kpis["Avg Order Value (USD)"] = round(_safe_mean(purch["order_value_usd"]) if len(purch) else 0, 2)

    if "device" in df.columns and "purchased" in df.columns:
        pv = pd.to_numeric(df["purchased"], errors="coerce").fillna(0)
        kpis["Purchase Rate by Device"] = df.assign(_p=pv).groupby("device")["_p"].mean().mul(100).round(2).to_dict()
    if "category" in df.columns and "order_value_usd" in df.columns:
        kpis["GMV by Category"] = df.groupby("category")["order_value_usd"].apply(lambda x: round(_safe_sum(x),2)).to_dict()
    if "traffic_source" in df.columns and "purchased" in df.columns:
        pv2 = pd.to_numeric(df["purchased"], errors="coerce").fillna(0)
        kpis["Conversion by Source"] = df.assign(_p=pv2).groupby("traffic_source")["_p"].mean().mul(100).round(2).to_dict()

    if all(c in df.columns for c in ["viewed_product","added_to_cart","reached_checkout","purchased"]):
        kpis["Funnel"] = {
            "Viewed Product":   int(pd.to_numeric(df["viewed_product"],  errors="coerce").fillna(0).sum()),
            "Added to Cart":    int(pd.to_numeric(df["added_to_cart"],   errors="coerce").fillna(0).sum()),
            "Reached Checkout": int(pd.to_numeric(df["reached_checkout"],errors="coerce").fillna(0).sum()),
            "Purchased":        int(pd.to_numeric(df["purchased"],       errors="coerce").fillna(0).sum()),
        }

    for date_col in ["date","timestamp"]:
        if date_col in df.columns:
            try:
                df["_w"] = pd.to_datetime(df[date_col], errors="coerce").dt.to_period("W").dt.to_timestamp()
                if "order_value_usd" in df.columns:
                    kpis["Weekly GMV"] = (
                        df.groupby("_w")["order_value_usd"].apply(_safe_sum).round(2).reset_index()
                        .rename(columns={"_w":"date","order_value_usd":"gmv"}).to_dict(orient="records"))
            except: pass
            break
    return kpis


def _retail_kpis(df: pd.DataFrame, profile: Dict) -> Dict:
    kpis = {}
    # Revenue cols
    rev_col = next((c for c in ["Total","total","revenue","Revenue","sales","Sales"] if c in df.columns), None)
    if rev_col:
        kpis["Total Revenue (GMV)"]       = round(_safe_sum(df[rev_col]), 2)
        kpis["Average Order Value (AOV)"] = round(_safe_mean(df[rev_col]), 2)

    qty_col = next((c for c in ["Quantity","quantity","units","Units"] if c in df.columns), None)
    if qty_col:
        kpis["Units Sold"] = int(_safe_sum(df[qty_col]))

    gi_col = next((c for c in ["gross income","gross_income","Gross income","Gross Income"] if c in df.columns), None)
    if gi_col:
        kpis["Gross Income"] = round(_safe_sum(df[gi_col]), 2)

    gm_col = next((c for c in ["gross margin percentage","gross_margin_percentage","Gross margin percentage"] if c in df.columns), None)
    if gm_col:
        kpis["Gross Margin %"] = round(_safe_mean(df[gm_col]), 2)

    rat_col = next((c for c in ["Rating","rating","score","Score"] if c in df.columns), None)
    if rat_col:
        kpis["Avg Customer Rating"] = round(_safe_mean(df[rat_col]), 2)

    cogs_col = next((c for c in ["cogs","COGS","Cost","cost of goods"] if c in df.columns), None)
    if cogs_col:
        kpis["Total COGS"] = round(_safe_sum(df[cogs_col]), 2)

    # Breakdowns
    for seg in ["Product line","product_line","Category","category"]:
        if seg in df.columns:
            if rev_col:
                kpis[f"Revenue by {seg}"] = df.groupby(seg)[rev_col].apply(lambda x: round(_safe_sum(x),2)).to_dict()
            if qty_col:
                kpis[f"Units by {seg}"]   = df.groupby(seg)[qty_col].apply(lambda x: int(_safe_sum(x))).to_dict()
            break

    for reg in ["City","city","Branch","branch","Region","region"]:
        if reg in df.columns and rev_col:
            kpis[f"Revenue by {reg}"] = df.groupby(reg)[rev_col].apply(lambda x: round(_safe_sum(x),2)).to_dict()
            break

    for pay in ["Payment","payment","Payment Method"]:
        if pay in df.columns:
            kpis[f"By {pay}"] = df[pay].value_counts().to_dict()
            break

    for gen_col in ["Gender","gender","Customer type","customer_type"]:
        if gen_col in df.columns and rev_col:
            kpis[f"Revenue by {gen_col}"] = df.groupby(gen_col)[rev_col].apply(lambda x: round(_safe_sum(x),2)).to_dict()
            break

    for date_col in ["Date","date","Invoice Date"]:
        if date_col in df.columns:
            try:
                df["_w"] = pd.to_datetime(df[date_col], errors="coerce").dt.to_period("W").dt.to_timestamp()
                if rev_col:
                    kpis["Weekly Revenue"] = (
                        df.groupby("_w")[rev_col].apply(_safe_sum).round(2).reset_index()
                        .rename(columns={"_w":"date", rev_col:"revenue"}).to_dict(orient="records"))
            except: pass
            break
    return kpis


def _workforce_kpis(df: pd.DataFrame, profile: Dict) -> Dict:
    kpis = {}
    kpis["Total Headcount"] = len(df)

    if "attrited" in df.columns:
        at = pd.to_numeric(df["attrited"], errors="coerce").fillna(0)
        kpis["Attrition Rate"] = round(float(at.mean()) * 100, 2)

    if "annual_salary" in df.columns:
        kpis["Avg Salary (USD)"]       = round(_safe_mean(df["annual_salary"]), 2)
        kpis["Total Labor Cost (USD)"] = round(_safe_sum(df["annual_salary"]), 2)

    if "tenure_months" in df.columns:
        kpis["Avg Tenure (months)"] = round(_safe_mean(df["tenure_months"]), 1)

    if "performance_score" in df.columns:
        kpis["Avg Performance Score"] = round(_safe_mean(df["performance_score"]), 2)

    if "engagement_score" in df.columns:
        kpis["Avg Engagement Score"] = round(_safe_mean(df["engagement_score"]), 2)

    if "department" in df.columns:
        kpis["Headcount by Dept"] = df["department"].value_counts().to_dict()
        if "attrited" in df.columns:
            at2 = pd.to_numeric(df["attrited"], errors="coerce").fillna(0)
            kpis["Attrition by Dept"] = df.assign(_at=at2).groupby("department")["_at"].mean().mul(100).round(2).to_dict()
        if "annual_salary" in df.columns:
            kpis["Avg Salary by Dept"] = df.groupby("department")["annual_salary"].apply(lambda x: round(_safe_mean(x),2)).to_dict()

    if "level" in df.columns:
        kpis["Headcount by Level"] = df["level"].value_counts().to_dict()

    if "location" in df.columns:
        kpis["Headcount by Location"] = df["location"].value_counts().to_dict()

    return kpis



def _marketing_kpis(df: pd.DataFrame, profile: Dict) -> Dict:
    kpis = {}
    kpis["Total Campaigns"] = len(df)
    
    for col, key in [("Revenue","Total Revenue"),("revenue","Total Revenue")]:
        if col in df.columns:
            kpis["Total Revenue"]    = round(_safe_sum(df[col]), 2)
            kpis["Avg Revenue per Campaign"] = round(_safe_mean(df[col]), 2)
            break

    for col in ["ROI","roi"]:
        if col in df.columns:
            kpis["Avg ROI"] = round(_safe_mean(df[col]), 2)
            break

    for col in ["Conversions","conversions"]:
        if col in df.columns:
            kpis["Total Conversions"] = int(_safe_sum(df[col]))
            break

    for col in ["Leads","leads"]:
        if col in df.columns:
            kpis["Total Leads"] = int(_safe_sum(df[col]))
            break

    for col in ["Clicks","clicks"]:
        if col in df.columns:
            kpis["Total Clicks"] = int(_safe_sum(df[col]))
            break

    for col in ["Impressions","impressions"]:
        if col in df.columns:
            kpis["Total Impressions"] = int(_safe_sum(df[col]))
            if kpis.get("Total Clicks"):
                impr = _safe_sum(df[col])
                kpis["CTR %"] = round(kpis["Total Clicks"] / impr * 100, 2) if impr > 0 else 0
            break

    for col in ["Acquisition_Cost","acquisition_cost","CPA"]:
        if col in df.columns:
            kpis["Avg Acquisition Cost"] = round(_safe_mean(df[col]), 2)
            break

    for col in ["Engagement_Score","engagement_score"]:
        if col in df.columns:
            kpis["Avg Engagement Score"] = round(_safe_mean(df[col]), 2)
            break

    # Breakdowns
    for seg in ["Campaign_Type","campaign_type","Campaign Type"]:
        if seg in df.columns:
            rev_col = next((c for c in ["Revenue","revenue"] if c in df.columns), None)
            if rev_col:
                kpis[f"Revenue by {seg}"] = df.groupby(seg)[rev_col].apply(lambda x: round(_safe_sum(x),2)).to_dict()
            conv_col = next((c for c in ["Conversions","conversions"] if c in df.columns), None)
            if conv_col:
                kpis[f"Conversions by {seg}"] = df.groupby(seg)[conv_col].apply(lambda x: int(_safe_sum(x))).to_dict()
            break

    for seg in ["Channel_Used","channel_used","Channel"]:
        if seg in df.columns:
            rev_col = next((c for c in ["Revenue","revenue"] if c in df.columns), None)
            if rev_col:
                kpis[f"Revenue by {seg}"] = df.groupby(seg)[rev_col].apply(lambda x: round(_safe_sum(x),2)).to_dict()
            break

    for seg in ["Customer_Segment","customer_segment","Target_Audience"]:
        if seg in df.columns:
            rev_col = next((c for c in ["Revenue","revenue"] if c in df.columns), None)
            if rev_col:
                kpis[f"Revenue by {seg}"] = df.groupby(seg)[rev_col].apply(lambda x: round(_safe_sum(x),2)).to_dict()
            break

    for date_col in ["Date","date","timestamp"]:
        if date_col in df.columns:
            try:
                df["_w"] = pd.to_datetime(df[date_col], errors="coerce").dt.to_period("W").dt.to_timestamp()
                rev_col = next((c for c in ["Revenue","revenue"] if c in df.columns), None)
                if rev_col:
                    kpis["Weekly Revenue"] = (
                        df.groupby("_w")[rev_col].apply(_safe_sum).round(2).reset_index()
                        .rename(columns={"_w":"date",rev_col:"revenue"}).to_dict(orient="records"))
            except: pass
            break
    return kpis

def _generic_kpis(df: pd.DataFrame, profile: Dict) -> Dict:
    kpis = {"Total Records": len(df)}
    for col in profile.get("numeric_columns", [])[:8]:
        try:
            kpis[f"Avg {col}"]   = round(_safe_mean(df[col]), 2)
            kpis[f"Total {col}"] = round(_safe_sum(df[col]), 2)
        except: pass
    return kpis


def format_kpi_value(key: str, value) -> str:
    if isinstance(value, (dict, list)) or value == "":
        return ""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return str(value)
    key_lower = key.lower()
    if "rate" in key_lower or "%" in key_lower:
        return f"{v:.1f}%"
    if any(w in key_lower for w in ["mrr","revenue","cost","salary","gmv","volume","usd","income","total"]):
        if v >= 1_000_000: return f"${v/1_000_000:.1f}M"
        elif v >= 1_000:   return f"${v/1_000:.1f}K"
        return f"${v:,.2f}"
    if isinstance(value, float):
        return f"{v:,.1f}"
    return f"{int(v):,}"
