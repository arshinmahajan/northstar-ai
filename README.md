# ⭐ Northstar AI Agent — AI KPI Product Intelligence Copilot

> **Find your most important business metric, automatically.**
> Upload any dataset. Northstar AI detects your KPIs, asks 2 smart questions,
> and generates a personalized executive dashboard — in under 60 seconds.

🔗 **[Live Demo →](https://arshin-northstar-ai.streamlit.app)**  &nbsp;|&nbsp;  

---

## 🎯 The Problem I Was Solving

Most business teams have data but no clarity on **what metric actually matters most**.

Traditional BI tools like Tableau or Power BI require:
- Manual dashboard configuration
- Technical setup by data engineers
- Domain knowledge to pick the right metrics
- Weeks before a non-technical executive sees value

**The result:** Data sits in spreadsheets. Decisions are made on gut feel.
Leadership asks "what does this mean?" and nobody has a fast answer.

---

## 💡 The Product Solution

Northstar AI flips the workflow:

```
Upload CSV  →  AI detects theme  →  2 guided questions  →  Personalized dashboard
   (5s)           (3s)                  (30s)                    (instant)
```

Instead of building dashboards, the user answers two questions and the AI builds it for them.

**Core insight:** The bottleneck isn't data. It's knowing which metric to care about.
Solving that first unlocks everything else.

---

## 🚀 Key Features

| Feature | What it does | Why it matters |
|---------|-------------|----------------|
| **Auto Theme Detection** | Detects SaaS, Fintech, Marketing, Retail, HR, and custom themes from column names | Works on any CSV without configuration |
| **North Star Advisor** | 2-question guided chat to find your most important metric | Reduces decision paralysis for non-technical users |
| **AI Metric Selection** | Auto-recommends North Star + 3 supporting metrics | Saves hours of metric framework debates |
| **Interactive Charts** | Smart date presets, "Distributed by" dimension selector, period-over-period delta | Answers follow-up questions without leaving the screen |
| **Conversational Analytics** | Ask questions in plain English, get answers + auto-generated charts | Replaces ad-hoc analyst requests |
| **Anomaly Detection** | Isolation Forest + Z-score on every numeric column | Surfaces risks before they become incidents |
| **Executive Summary** | GPT-4o-mini generates board-ready summaries | One click from data to leadership narrative |

---

## 🧠 Product Thinking Behind the Design

### Why a 3-screen flow?
Most analytics tools overwhelm users with options upfront. I designed a progressive disclosure flow:
1. **Landing** — one decision: upload or demo
2. **Onboarding** — guided questions build context before showing charts
3. **Dashboard** — personalised output based on what you said mattered

This mirrors how a good analyst actually works: understand the business first, then show the numbers.

### Why "North Star" framing?
Every team I've spoken to has the same problem: too many metrics, no single source of truth.
The North Star concept forces a single prioritisation decision, which unlocks aligned execution.

### Why GPT + statistical analysis, not just GPT?
Pure LLM analytics hallucinates numbers. I run actual pandas/sklearn computations first
(KPI aggregation, Isolation Forest anomaly detection, Z-score) and then pass the real numbers
to GPT as context. The AI explains real data — it doesn't invent it.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Streamlit UI                         │
│   Landing  →  Onboarding Chat  →  Personalized Dashboard   │
└──────────────────────┬──────────────────────────────────────┘
                       │
       ┌───────────────┼────────────────┐
       ▼               ▼                ▼
┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│ Data        │ │ KPI Engine  │ │ Anomaly     │
│ Profiler    │ │ (pandas)    │ │ Engine      │
│             │ │             │ │ (sklearn)   │
│ - Theme     │ │ - Routing   │ │ - IsoForest │
│   detection │ │   by theme  │ │ - Z-score   │
│ - Col types │ │ - 7 themes  │ │             │
└──────┬──────┘ └──────┬──────┘ └──────┬──────┘
       └───────────────┼────────────────┘
                       ▼
              ┌─────────────────┐
              │  AI Layer       │
              │  (GPT-4o-mini)  │
              │                 │
              │ - Metric        │
              │   Advisor       │
              │ - Insight       │
              │   Engine        │
              │ - Chat Copilot  │
              └─────────────────┘
```

**Key architectural decision:** Separate the statistical layer from the AI layer.
KPIs are computed deterministically. GPT only adds narrative and reasoning.
This ensures accuracy while keeping costs low (~$0.002 per full analysis).

---

## 📊 Supported Dataset Types

| Theme | Example datasets | Auto-detected from |
|-------|-----------------|-------------------|
| 🚀 SaaS / Product | MRR, churn, DAU, cohorts | `mrr`, `churn`, `plan`, `cohort` columns |
| 💳 Fintech | Transactions, fraud, risk | `transaction`, `fraud`, `risk_score` columns |
| 📣 Marketing | Campaigns, ROI, conversions | `campaign`, `impressions`, `roi` columns |
| 🛍️ Retail / E-commerce | Sales, GMV, ratings | `product`, `quantity`, `total`, `rating` columns |
| 👥 Workforce / HR | Attrition, performance | `salary`, `attrition`, `department` columns |
| 🏭 Supply Chain | Inventory, fulfillment | `inventory`, `lead_time`, `shipment` columns |
| 🎧 Customer Support | CSAT, tickets, SLA | `ticket`, `resolution`, `csat` columns |
| 📊 Generic | Any business dataset | Falls back gracefully |

---

## 🛠️ Tech Stack

| Layer | Technology | Why |
|-------|-----------|-----|
| Frontend | Streamlit | Rapid prototyping, Python-native |
| Data processing | Pandas, DuckDB | Fast tabular analysis |
| ML / Anomaly | Scikit-learn (IsolationForest) | Production-grade anomaly detection |
| AI | OpenAI GPT-4o-mini | Cost-efficient, capable reasoning |
| Charts | Plotly | Interactive, professional-grade |
| Deployment | Streamlit Community Cloud | Free, instant, public URL |

**Cost to run:** ~$0 infrastructure. OpenAI costs ~$0.002 per full analysis session.

---

## 🎬 Running Locally

```bash
# Clone
git clone https://github.com/YOUR_USERNAME/northstar-ai.git
cd northstar-ai

# Install
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt

# Add your OpenAI key
cp .env.example .env
# Edit .env and add: OPENAI_API_KEY=sk-...

# Run
streamlit run app.py
```

**Note:** The app works without an OpenAI key — KPIs, charts, and anomaly detection
run fully offline. AI insights and chat require a key.

---

## 🗺️ Product Roadmap

### ✅ Shipped (v1.0)
- Auto theme detection for 8 dataset types
- Guided North Star onboarding flow
- Interactive Plotly dashboard with smart date presets
- Anomaly detection (Isolation Forest + Z-score)
- Conversational AI analytics with auto-chart generation
- Executive summary + recommendations export

### 🔜 Next (v1.1)
- [ ] Multi-dataset comparison (upload 2 CSVs, compare periods)
- [ ] Saved dashboards (persist North Star selections)
- [ ] PDF export of full executive report
- [ ] Slack/email summary delivery

### 🔮 Future (v2.0)
- [ ] Direct database connections (BigQuery, Snowflake, Postgres)
- [ ] Scheduled AI briefings (weekly digest)
- [ ] Team workspaces with shared dashboards
- [ ] Natural language chart builder ("show me a funnel for mobile users")

---

## 👤 About This Project

Built by **Arshin** as a portfolio project demonstrating:
- **Product thinking:** Problem framing, user journey design, progressive disclosure UX
- **AI application design:** Hybrid statistical + LLM architecture
- **Full-stack ownership:** Data pipeline, ML, AI, frontend, deployment
- **Business domain depth:** KPI frameworks across 8 industry verticals

📧 [p22arshin@iimnagpur.ac.in] &nbsp;|&nbsp; 💼 [LinkedIn](https://in.linkedin.com/in/arshinmahajan) &nbsp;|&nbsp;

---

*Built with Streamlit · Powered by GPT-4o-mini · Deployed on Streamlit Community Cloud*
