"""
demo_workforce.py
Generates a realistic Workforce Analytics dataset.
Metrics: headcount, attrition, labor cost, performance, tenure, department.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def generate_workforce_data(n_employees: int = 800, seed: int = 42) -> pd.DataFrame:
    np.random.seed(seed)

    departments  = ["Engineering", "Sales", "Marketing", "Operations", "HR", "Finance", "Product"]
    levels       = ["Junior", "Mid", "Senior", "Lead", "Manager", "Director"]
    locations    = ["HQ", "Remote", "APAC Office", "Europe Office", "LATAM Office"]
    genders      = ["Male", "Female", "Non-binary / Prefer not to say"]

    dept_weights  = [0.30, 0.20, 0.12, 0.14, 0.07, 0.08, 0.09]
    level_weights = [0.20, 0.28, 0.25, 0.12, 0.10, 0.05]
    loc_weights   = [0.35, 0.30, 0.15, 0.12, 0.08]
    gender_weights= [0.48, 0.46, 0.06]

    rows = []
    for i in range(n_employees):
        dept       = np.random.choice(departments, p=dept_weights)
        level      = np.random.choice(levels,      p=level_weights)
        location   = np.random.choice(locations,   p=loc_weights)
        gender     = np.random.choice(genders,     p=gender_weights)

        # Salary by level
        salary_map = {
            "Junior": np.random.normal(55000, 8000),
            "Mid":    np.random.normal(80000, 10000),
            "Senior": np.random.normal(110000, 15000),
            "Lead":   np.random.normal(130000, 15000),
            "Manager":np.random.normal(150000, 20000),
            "Director":np.random.normal(200000, 30000),
        }
        salary = max(30000, round(salary_map[level], -2))

        # Tenure in months
        tenure_months = int(np.random.exponential(36))

        # Performance score 1–5
        perf_score = np.clip(np.random.normal(3.4, 0.7), 1, 5)

        # Attrition risk: higher for Sales/Junior/low perf
        attrition_base = 0.12
        if dept == "Sales":      attrition_base += 0.08
        if level == "Junior":    attrition_base += 0.06
        if perf_score < 2.5:     attrition_base += 0.10
        if tenure_months < 12:   attrition_base += 0.08
        attrited = int(np.random.rand() < min(attrition_base, 0.45))

        # Hire date
        hire_date = datetime.today() - timedelta(days=tenure_months * 30)

        # Engagement score 1–10
        engagement = np.clip(np.random.normal(6.5, 1.5), 1, 10)

        rows.append({
            "employee_id":      f"EMP-{str(i+1).zfill(5)}",
            "hire_date":        hire_date.date(),
            "department":       dept,
            "level":            level,
            "location":         location,
            "gender":           gender,
            "annual_salary":    salary,
            "tenure_months":    tenure_months,
            "performance_score": round(perf_score, 2),
            "engagement_score": round(engagement, 2),
            "attrited":         attrited,
            "overtime_hours_monthly": max(0, int(np.random.normal(8, 6))),
        })

    df = pd.DataFrame(rows)
    df["hire_date"] = pd.to_datetime(df["hire_date"])
    return df


if __name__ == "__main__":
    df = generate_workforce_data()
    print(df.head())
    print(f"Shape: {df.shape}")
    print(f"Attrition rate: {df['attrited'].mean():.1%}")
