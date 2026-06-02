"""
anomaly_engine.py
Detects anomalies using two complementary methods:
  1. Z-score — fast, good for univariate time-series spikes
  2. Isolation Forest — multivariate, catches subtle pattern breaks
Returns structured anomaly results for dashboard + AI engine.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Any
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from config import ZSCORE_THRESHOLD, ISOLATION_FOREST_CONTAMINATION


def detect_anomalies(df: pd.DataFrame, profile: Dict[str, Any]) -> Dict[str, Any]:
    """
    Master anomaly detection function.
    Runs both Z-score and Isolation Forest, returns unified results.
    """
    results = {
        "zscore_anomalies":     [],
        "isolation_anomalies":  [],
        "anomaly_summary":      [],
        "anomaly_count":        0,
        "top_anomalies":        [],
    }

    numeric_cols = [c for c in profile.get("numeric_columns", [])
                    if c not in profile.get("id_columns", [])]

    if not numeric_cols:
        return results

    # ── 1. Z-score anomaly detection (per column) ─────────────────────────────
    zscore_records = []
    for col in numeric_cols:
        series = df[col].dropna()
        if len(series) < 10:
            continue
        mean, std = series.mean(), series.std()
        if std == 0:
            continue
        zscores = ((df[col] - mean) / std).abs()
        anomaly_mask = zscores > ZSCORE_THRESHOLD
        anomaly_indices = df.index[anomaly_mask].tolist()

        for idx in anomaly_indices[:20]:   # cap per column
            zscore_records.append({
                "index":     idx,
                "column":    col,
                "value":     round(float(df.loc[idx, col]), 4),
                "zscore":    round(float(zscores.loc[idx]), 2),
                "mean":      round(float(mean), 4),
                "std":       round(float(std), 4),
                "direction": "high" if df.loc[idx, col] > mean else "low",
            })

    results["zscore_anomalies"] = sorted(zscore_records, key=lambda x: -x["zscore"])

    # ── 2. Isolation Forest (multivariate) ────────────────────────────────────
    try:
        feature_df = df[numeric_cols].dropna()
        if len(feature_df) >= 20:
            scaler   = StandardScaler()
            X_scaled = scaler.fit_transform(feature_df)

            iso = IsolationForest(
                contamination=ISOLATION_FOREST_CONTAMINATION,
                random_state=42,
                n_estimators=100,
            )
            preds  = iso.fit_predict(X_scaled)
            scores = iso.score_samples(X_scaled)

            iso_df = feature_df.copy()
            iso_df["_anomaly"]       = preds == -1
            iso_df["_anomaly_score"] = scores
            iso_anomalies = iso_df[iso_df["_anomaly"]].copy()

            records = []
            for idx in iso_anomalies.index[:30]:
                row = {
                    "index":         idx,
                    "anomaly_score": round(float(iso_anomalies.loc[idx, "_anomaly_score"]), 4),
                }
                for col in numeric_cols[:5]:
                    if col in iso_anomalies.columns:
                        row[col] = round(float(iso_anomalies.loc[idx, col]), 4)
                records.append(row)

            results["isolation_anomalies"] = sorted(records, key=lambda x: x["anomaly_score"])
    except Exception as e:
        results["isolation_error"] = str(e)

    # ── 3. Build unified summary ───────────────────────────────────────────────
    summary = _build_anomaly_summary(results, df, profile)
    results["anomaly_summary"] = summary
    results["anomaly_count"]   = len(results["zscore_anomalies"]) + len(results["isolation_anomalies"])
    results["top_anomalies"]   = summary[:5]

    return results


def _build_anomaly_summary(results: Dict, df: pd.DataFrame, profile: Dict) -> List[Dict]:
    """Build human-readable anomaly summary records."""
    summary = []

    segment_cols = profile.get("segment_columns", [])
    date_col     = profile.get("primary_date_col")

    for rec in results["zscore_anomalies"][:15]:
        idx = rec["index"]
        context = {}

        # Add segment context if available
        for seg_col in segment_cols[:2]:
            if seg_col in df.columns:
                try:
                    context[seg_col] = str(df.loc[idx, seg_col])
                except Exception:
                    pass

        # Add date context
        if date_col and date_col in df.columns:
            try:
                context["date"] = str(df.loc[idx, date_col])[:10]
            except Exception:
                pass

        direction_word = "spike" if rec["direction"] == "high" else "dip"

        summary.append({
            "type":        "zscore",
            "severity":    _severity(rec["zscore"]),
            "column":      rec["column"],
            "value":       rec["value"],
            "zscore":      rec["zscore"],
            "direction":   rec["direction"],
            "description": (
                f"{direction_word.title()} detected in {rec['column']}: "
                f"value {rec['value']:,} is {rec['zscore']}σ from mean ({rec['mean']:,})"
            ),
            "context":     context,
        })

    for rec in results["isolation_anomalies"][:10]:
        summary.append({
            "type":        "isolation_forest",
            "severity":    "medium",
            "anomaly_score": rec["anomaly_score"],
            "description": (
                f"Multivariate anomaly detected (score: {rec['anomaly_score']:.3f}) — "
                f"unusual combination of feature values"
            ),
            "context":     {k: v for k, v in rec.items()
                            if k not in ["index", "anomaly_score"]},
        })

    return summary


def _severity(zscore: float) -> str:
    if zscore >= 4.0:
        return "critical"
    elif zscore >= 3.0:
        return "high"
    elif zscore >= 2.5:
        return "medium"
    return "low"


def anomalies_to_text(anomaly_results: Dict) -> str:
    """Serialize anomaly summary to text for the AI insight engine."""
    lines = [f"Total anomalies detected: {anomaly_results['anomaly_count']}"]
    for a in anomaly_results.get("top_anomalies", []):
        sev  = a.get("severity", "").upper()
        desc = a.get("description", "")
        ctx  = a.get("context", {})
        ctx_str = ", ".join(f"{k}={v}" for k, v in ctx.items()) if ctx else ""
        lines.append(f"[{sev}] {desc}" + (f" | Context: {ctx_str}" if ctx_str else ""))
    return "\n".join(lines)
