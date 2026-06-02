"""
demo_fintech.py
Generates a realistic Fintech Transactions dataset.
Metrics: transaction volume, fraud rate, revenue, risk scores, regions.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def generate_fintech_data(n_transactions: int = 2000, seed: int = 42) -> pd.DataFrame:
    np.random.seed(seed)

    start = datetime.today() - timedelta(days=180)
    dates = [start + timedelta(days=np.random.randint(0, 180)) for _ in range(n_transactions)]

    tx_types  = ["Transfer", "Payment", "Withdrawal", "Deposit", "Refund"]
    regions   = ["North America", "Europe", "APAC", "LATAM", "Middle East"]
    channels  = ["Mobile App", "Web", "ATM", "POS", "API"]
    statuses  = ["Success", "Failed", "Pending", "Flagged"]

    tx_weights     = [0.35, 0.30, 0.15, 0.15, 0.05]
    region_weights = [0.38, 0.27, 0.20, 0.10, 0.05]
    channel_weights= [0.40, 0.30, 0.12, 0.13, 0.05]
    status_weights = [0.80, 0.08, 0.07, 0.05]

    rows = []
    for i in range(n_transactions):
        tx_type = np.random.choice(tx_types,  p=tx_weights)
        region  = np.random.choice(regions,   p=region_weights)
        channel = np.random.choice(channels,  p=channel_weights)
        status  = np.random.choice(statuses,  p=status_weights)

        # Realistic transaction amounts
        amount_map = {
            "Transfer":   np.random.lognormal(6.5, 1.0),
            "Payment":    np.random.lognormal(4.5, 0.8),
            "Withdrawal": np.random.lognormal(5.0, 0.7),
            "Deposit":    np.random.lognormal(6.0, 1.2),
            "Refund":     np.random.lognormal(4.0, 0.6),
        }
        amount = round(amount_map[tx_type], 2)

        # Fraud flag — higher for Flagged + certain regions
        fraud_prob = 0.25 if status == "Flagged" else 0.02
        if region == "LATAM": fraud_prob *= 1.5
        is_fraud = int(np.random.rand() < fraud_prob)

        # Risk score 0–100
        risk_score = np.clip(np.random.normal(30 + 40 * is_fraud, 15), 0, 100)

        # Inject anomaly: spike in failed transactions on day 90
        date = dates[i]
        if 88 <= (date - start).days <= 92:
            if np.random.rand() < 0.4:
                status = "Failed"

        rows.append({
            "transaction_id": f"TXN-{str(i+1).zfill(6)}",
            "date":           date.date(),
            "transaction_type": tx_type,
            "region":         region,
            "channel":        channel,
            "status":         status,
            "amount_usd":     amount,
            "is_fraud":       is_fraud,
            "risk_score":     round(risk_score, 1),
            "processing_time_ms": int(np.random.lognormal(5.5, 0.5)),
        })

    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"])
    return df


if __name__ == "__main__":
    df = generate_fintech_data()
    print(df.head())
    print(f"\nShape: {df.shape}")
