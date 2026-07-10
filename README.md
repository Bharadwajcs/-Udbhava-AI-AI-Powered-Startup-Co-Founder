# 🚀 Udbhava AI — AI-Powered Startup Co-Founder

> **Udbhava** (Sanskrit: उद्भव) — *Origin, emergence, creation.*

Udbhava AI is a production-ready, multi-agent AI application built with **Python Flask** and **IBM watsonx.ai (Granite models)**. It acts as your autonomous AI startup co-founder, transforming any startup idea into a complete, investment-ready business blueprint in minutes.

---

## ✨ Features

| Capability | Description |
|---|---|
| **4 Specialist AI Agents** | CEO, Market Research, Technical Architect, Business Strategy |
| **IBM watsonx Orchestrate** | Coordinates agent workflow via structured API calls |
| **IBM Granite Models** | `ibm/granite-3-3-8b-instruct` for all AI inference |
| **28+ Blueprint Sections** | Complete startup document with scores, analysis, and pitch |
| **Interactive Dashboard** | Panel-based UI with chat, SWOT, BMC, roadmap, budget chart |
| **Dark/Light Mode** | System-aware theme with toggle |
| **Export** | PDF and Markdown downloads |
| **Chat Interface** | Conversational AI with conversation history |
| **Blueprint History** | In-session storage of all generated blueprints |

---

## 🏗️ Architecture

```
udbhava_ai/
├── app.py                     # Flask app + all routes
├── agents/
│   ├── base_agent.py          # Abstract base class (LLM + JSON parsing)
│   ├── ceo_agent.py           # CEO Agent — orchestrates + synthesises
│   ├── market_agent.py        # Market Research Agent
│   ├── tech_agent.py          # Technical Architect Agent
│   └── business_agent.py     # Business Strategy Agent
├── config/
│   └── settings.py            # All config + AGENT_INSTRUCTIONS
├── utils/
│   ├── watsonx_client.py      # IBM watsonx.ai Granite inference
│   ├── orchestrate_client.py  # IBM watsonx Orchestrate API client
│   └── exporters.py           # PDF + Markdown export
├── templates/
│   ├── base.html              # Base template (navbar, footer, CDN links)
│   ├── index.html             # Landing page
│   └── dashboard.html         # Full interactive dashboard
└── static/
    ├── css/style.css          # Master stylesheet (dark/light, animations)
    └── js/
        ├── theme.js           # Dark/light mode toggle
        ├── landing.js         # Landing page animations
        └── dashboard.js       # Full dashboard interactivity
```

---

## 🤖 Multi-Agent Workflow

```
User Idea
    │
    ▼
┌─────────────────────────────────────────────────────┐
│              IBM watsonx Orchestrate                │
│         (coordinates agent workflow)                │
└──────────────────────┬──────────────────────────────┘
                       │ (fallback: direct execution)
         ┌─────────────┼──────────────┐
         ▼             ▼              ▼
  ┌─────────────┐ ┌──────────┐ ┌───────────────┐
  │   Market    │ │  Tech    │ │   Business    │
  │  Research   │ │Architect │ │   Strategy    │
  │   Agent     │ │  Agent   │ │    Agent      │
  └──────┬──────┘ └────┬─────┘ └──────┬────────┘
         │              │               │
         └──────────────┼───────────────┘
                        ▼
                 ┌─────────────┐
                 │  CEO Agent  │
                 │(synthesises)│
                 └──────┬──────┘
                        ▼
              Complete Startup Blueprint
```

---

## 🛠️ Quick Start

### Prerequisites

- Python 3.11+
- IBM Cloud account with watsonx.ai access
- (Optional) IBM watsonx Orchestrate instance

### 1. Clone & Setup

```bash
git clone <your-repo>
cd udbhava_ai

# Create virtual environment
python -m venv venv
venv\Scripts\activate   # Windows
source venv/bin/activate # Mac/Linux

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Credentials

```bash
# Copy the example .env file
cp .env.example .env

# Edit .env and fill in your IBM Cloud credentials
notepad .env   # Windows
nano .env      # Mac/Linux
```

**Required environment variables:**

```env
WATSONX_API_KEY=your_ibm_cloud_api_key
WATSONX_PROJECT_ID=your_watsonx_project_id
WATSONX_URL=https://us-south.ml.cloud.ibm.com
FLASK_SECRET_KEY=your_random_secret_key_32_chars_min
```

**Optional (for Orchestrate):**

```env
ORCHESTRATE_API_KEY=your_orchestrate_api_key
ORCHESTRATE_INSTANCE_URL=https://api.us-south.watson-orchestrate.ibm.com/instances/your_id
ORCHESTRATE_INSTANCE_ID=your_instance_id
ORCHESTRATE_ENABLED=True
```

### 3. Run

```bash
python app.py
```

Open [http://localhost:5000](http://localhost:5000)

---

## 🔑 Getting IBM Cloud Credentials

### watsonx.ai Credentials

1. Go to [IBM Cloud](https://cloud.ibm.com)
2. Create a **Watson Machine Learning** service (or use existing)
3. Create an **API Key**: `Manage → Access (IAM) → API Keys → Create`
4. Create a **watsonx.ai project**: [dataplatform.cloud.ibm.com](https://dataplatform.cloud.ibm.com)
5. Copy the **Project ID** from project settings

### watsonx Orchestrate (Optional)

1. Provision **IBM watsonx Orchestrate** from the IBM Cloud catalog
2. Navigate to your instance and copy the **Instance ID** and **API endpoint**
3. Create a dedicated API key for Orchestrate

---

## 🚀 IBM Cloud Deployment

### Option 1: IBM Cloud Code Engine (Recommended)

```bash
# Build container
docker build -t udbhava-ai .

# Push to IBM Container Registry
ibmcloud cr login
ibmcloud cr namespace-add udbhava
docker tag udbhava-ai us.icr.io/udbhava/udbhava-ai:latest
docker push us.icr.io/udbhava/udbhava-ai:latest

# Deploy to Code Engine
ibmcloud ce application create \
  --name udbhava-ai \
  --image us.icr.io/udbhava/udbhava-ai:latest \
  --registry-secret icr-secret \
  --port 5000 \
  --env WATSONX_API_KEY=<your-key> \
  --env WATSONX_PROJECT_ID=<your-project-id> \
  --env FLASK_SECRET_KEY=<your-secret>
```

### Option 2: IBM Cloud Foundry

```bash
# Create manifest.yml
cat > manifest.yml << EOF
applications:
- name: udbhava-ai
  memory: 512M
  buildpacks:
    - python_buildpack
  command: gunicorn --bind 0.0.0.0:\$PORT --workers 2 app:app
EOF

# Deploy
ibmcloud cf push
```

### Option 3: Docker Compose (Local)

```bash
docker-compose up --build
```

---

## 📋 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Landing page |
| `GET` | `/dashboard` | Main dashboard |
| `POST` | `/api/generate` | Generate startup blueprint |
| `POST` | `/api/chat` | Conversational AI chat |
| `GET` | `/api/history` | List all blueprints |
| `GET` | `/api/history/<id>` | Get specific blueprint |
| `GET` | `/api/export/pdf/<id>` | Download PDF |
| `GET` | `/api/export/markdown/<id>` | Download Markdown |
| `GET` | `/api/orchestrate/status` | Orchestrate health |
| `GET` | `/api/health` | App health check |

---

## ⚙️ AGENT_INSTRUCTIONS Customisation

Edit `config/settings.py` to customise agent behaviour:

```python
AGENT_INSTRUCTIONS = {
    "personality": "visionary, analytical, empathetic",
    "response_tone": "professional yet approachable",
    "business_specialization": "B2B SaaS, AI/ML products",
    "industry_focus": ["FinTech", "HealthTech", "EdTech"],
    "innovation_level": "cutting-edge",
    "ai_reasoning_depth": "deep — first-principles thinking",
    "startup_evaluation_criteria": [...],
    "business_rules": [...],
    "safety_policies": [...],
    "report_format": { "section_depth": "comprehensive", ... },
}
```

---

## 🛡️ Security Notes

- Never commit `.env` to version control (`.gitignore` includes it)
- Rotate `FLASK_SECRET_KEY` in production
- Use IBM Cloud Secrets Manager for production credential management
- Rate-limit the `/api/generate` endpoint in production
- Enable HTTPS via IBM Cloud Load Balancer or Code Engine domain

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `flask` | Web framework |
| `flask-cors` | CORS support |
| `python-dotenv` | `.env` loading |
| `ibm-watsonx-ai` | IBM watsonx.ai SDK |
| `ibm-cloud-sdk-core` | IBM Cloud authentication |
| `tenacity` | Retry logic for LLM calls |
| `fpdf2` | PDF generation |
| `markdown` | Markdown rendering |
| `gunicorn` | Production WSGI server |

---

## 🎨 UI Stack

- **Bootstrap 5.3** — Responsive layout, components
- **Bootstrap Icons** — Icon library
- **Chart.js 4** — Budget doughnut chart
- **Google Fonts (Inter)** — Typography
- **Custom CSS** — Dark/light mode, animations, dashboard layout

---

## 📄 License

MIT License — See `LICENSE` file.

---

*Built with ❤️ for entrepreneurs · Powered by IBM watsonx.ai + Granite*
