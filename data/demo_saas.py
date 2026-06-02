"""
demo_saas.py
Generates a realistic SaaS Product Analytics dataset.
Metrics: DAU, MAU, MRR, churn, conversion, plan, region, cohort.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def generate_saas_data(n_users: int = 1500, seed: int = 42) -> pd.DataFrame:
    np.random.seed(seed)
    rng = pd.date_range(end=datetime.today(), periods=180, freq="D")

    regions = ["North America", "Europe", "APAC", "LATAM", "Middle East"]
    plans   = ["Free", "Starter", "Growth", "Enterprise"]
    devices = ["Web", "iOS", "Android"]
    cohorts = ["2023-Q3", "2023-Q4", "2024-Q1", "2024-Q2", "2024-Q3"]

    region_weights = [0.40, 0.25, 0.20, 0.10, 0.05]
    plan_weights   = [0.45, 0.25, 0.20, 0.10]
    device_weights = [0.50, 0.30, 0.20]

    user_ids       = [f"USR-{str(i).zfill(5)}" for i in range(1, n_users + 1)]
    user_region    = np.random.choice(regions, n_users, p=region_weights)
    user_plan      = np.random.choice(plans,   n_users, p=plan_weights)
    user_device    = np.random.choice(devices, n_users, p=device_weights)
    user_cohort    = np.random.choice(cohorts, n_users)
    signup_offsets = np.random.randint(0, 180, n_users)

    rows = []
    for i, uid in enumerate(user_ids):
        signup_date  = rng[signup_offsets[i]]
        active_days  = np.random.randint(1, 90)
        plan         = user_plan[i]

        # MRR by plan
        mrr_map = {"Free": 0, "Starter": 29, "Growth": 99, "Enterprise": 499}
        base_mrr = mrr_map[plan]

        # Churn probability by plan
        churn_map = {"Free": 0.35, "Starter": 0.18, "Growth": 0.10, "Enterprise": 0.05}
        churned   = np.random.rand() < churn_map[plan]

        # Conversion (Free → paid)
        converted = plan != "Free"

        # Sessions per day (active days)
        sessions = np.random.poisson(lam=3 if converted else 1.2, size=active_days)

        # Feature adoption score 0–100
        feature_score = np.clip(np.random.normal(60 if converted else 30, 15), 0, 100)

        # NPS score
        nps = np.random.choice(range(0, 11), p=[
            0.02,0.02,0.03,0.04,0.05,0.07,0.10,0.15,0.20,0.17,0.15
        ])

        # Inject realistic anomalies: revenue dip in week 10
        anomaly_mrr = base_mrr * 0.4 if (signup_offsets[i] in range(65, 75) and plan == "Growth") else base_mrr

        rows.append({
            "user_id":          uid,
            "signup_date":      signup_date.date(),
            "region":           user_region[i],
            "plan":             plan,
            "device":           user_device[i],
            "cohort":           user_cohort[i],
            "active_days":      active_days,
            "avg_daily_sessions": round(float(np.mean(sessions)), 2),
            "feature_adoption_score": round(feature_score, 1),
            "mrr":              anomaly_mrr,
            "churned":          int(churned),
            "converted":        int(converted),
            "nps_score":        nps,
            "last_active_date": (signup_date + timedelta(days=active_days)).date(),
        })

    df = pd.DataFrame(rows)

    # Add a daily aggregated time-series layer (for trend charts)
    df["signup_date"] = pd.to_datetime(df["signup_date"])
    df["last_active_date"] = pd.to_datetime(df["last_active_date"])
    return df


def get_daily_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate daily KPI time-series from user-level data."""
    df = df.copy()
    df["date"] = df["last_active_date"].dt.to_period("D").dt.to_timestamp()

    daily = df.groupby("date").agg(
        dau          = ("user_id", "count"),
        daily_mrr    = ("mrr", "sum"),
        churned_users= ("churned", "sum"),
        new_signups  = ("signup_date", lambda x: (x.dt.date == x.dt.date).sum()),
    ).reset_index()

    daily["rolling_7d_dau"] = daily["dau"].rolling(7, min_periods=1).mean().round(1)
    daily["rolling_7d_mrr"] = daily["daily_mrr"].rolling(7, min_periods=1).mean().round(2)
    return daily


if __name__ == "__main__":
    df = generate_saas_data()
    print(df.head())
    print(df.dtypes)
    print(f"\nShape: {df.shape}")
