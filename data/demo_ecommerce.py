"""
demo_ecommerce.py
Generates a realistic E-commerce Funnel dataset.
Metrics: sessions, add-to-cart, checkout, purchase, GMV, drop-off rates.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def generate_ecommerce_data(n_sessions: int = 2000, seed: int = 42) -> pd.DataFrame:
    np.random.seed(seed)

    start = datetime.today() - timedelta(days=180)
    dates = [start + timedelta(days=np.random.randint(0, 180)) for _ in range(n_sessions)]

    categories  = ["Electronics", "Fashion", "Home & Garden", "Sports", "Beauty", "Books"]
    regions     = ["North America", "Europe", "APAC", "LATAM"]
    devices     = ["Desktop", "Mobile", "Tablet"]
    traffic_src = ["Organic", "Paid Search", "Social", "Email", "Direct", "Referral"]

    cat_weights     = [0.25, 0.22, 0.18, 0.15, 0.12, 0.08]
    region_weights  = [0.40, 0.28, 0.22, 0.10]
    device_weights  = [0.45, 0.42, 0.13]
    traffic_weights = [0.30, 0.25, 0.20, 0.12, 0.08, 0.05]

    rows = []
    for i in range(n_sessions):
        category   = np.random.choice(categories,  p=cat_weights)
        region     = np.random.choice(regions,     p=region_weights)
        device     = np.random.choice(devices,     p=device_weights)
        traffic    = np.random.choice(traffic_src, p=traffic_weights)

        # Funnel step conversion probabilities
        viewed_product  = 1
        add_to_cart_p   = 0.38 if device != "Tablet" else 0.28
        checkout_p      = 0.55
        purchase_p      = 0.65

        # Inject anomaly: mobile conversion drop on days 60–75
        date = dates[i]
        day_offset = (date - start).days
        if device == "Mobile" and 60 <= day_offset <= 75:
            add_to_cart_p *= 0.55  # simulate friction event

        added_to_cart  = int(np.random.rand() < add_to_cart_p)
        reached_checkout = int(added_to_cart and np.random.rand() < checkout_p)
        purchased      = int(reached_checkout and np.random.rand() < purchase_p)

        # Order value
        price_map = {
            "Electronics": np.random.lognormal(5.0, 0.6),
            "Fashion":     np.random.lognormal(4.2, 0.5),
            "Home & Garden": np.random.lognormal(4.5, 0.6),
            "Sports":      np.random.lognormal(4.3, 0.5),
            "Beauty":      np.random.lognormal(3.8, 0.5),
            "Books":       np.random.lognormal(3.2, 0.4),
        }
        order_value = round(price_map[category], 2) if purchased else 0.0

        # Time on site (seconds)
        time_on_site = int(np.random.lognormal(6.5, 0.8)) if viewed_product else 0

        rows.append({
            "session_id":       f"SES-{str(i+1).zfill(6)}",
            "date":             date.date(),
            "category":         category,
            "region":           region,
            "device":           device,
            "traffic_source":   traffic,
            "viewed_product":   viewed_product,
            "added_to_cart":    added_to_cart,
            "reached_checkout": reached_checkout,
            "purchased":        purchased,
            "order_value_usd":  order_value,
            "time_on_site_sec": time_on_site,
            "pages_viewed":     int(np.random.poisson(4.5)),
        })

    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"])
    return df


if __name__ == "__main__":
    df = generate_ecommerce_data()
    print(df.head())
    print(f"Shape: {df.shape}")
    print(f"Purchase rate: {df['purchased'].mean():.1%}")
