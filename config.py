import os
from dotenv import load_dotenv

load_dotenv()

# ── OpenAI ────────────────────────────────────────────────
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL   = "gpt-4o-mini"          # cheap, fast, capable
MAX_TOKENS     = 1200

# ── App Meta ──────────────────────────────────────────────
APP_NAME    = "Northstar AI"
APP_TAGLINE = "Your AI-Powered Product Intelligence Copilot"
APP_VERSION = "1.0.0"

# ── Theme ─────────────────────────────────────────────────
DEFAULT_THEME = "dark"   # "dark" | "light"

# ── Chart Colors ──────────────────────────────────────────
COLORS = {
    "primary":   "#6C63FF",
    "secondary": "#00D4FF",
    "success":   "#00E676",
    "warning":   "#FFD740",
    "danger":    "#FF5252",
    "neutral":   "#90A4AE",
}

CHART_TEMPLATE_DARK  = "plotly_dark"
CHART_TEMPLATE_LIGHT = "plotly_white"

# ── Anomaly Detection ─────────────────────────────────────
ZSCORE_THRESHOLD          = 2.5
ISOLATION_FOREST_CONTAMINATION = 0.05
