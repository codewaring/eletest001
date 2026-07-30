# Altostrat Enterprise HR & IT Agentic Solution (`my-agent`)

[![ADK Compatible](https://img.shields.io/badge/Google%20ADK-1.0.0-blue)](https://github.com/google/adk)
[![Gemini Enterprise](https://img.shields.io/badge/Gemini%20Enterprise-A2A%20Protocol-green)](https://cloud.google.com/gemini)
[![Test Status](https://img.shields.io/badge/Unit%20Tests-7%2F7%20Passed-brightgreen)](tests/test_agent.py)

An enterprise-grade, 100% verifiable AI Virtual Assistant built on **Google Agent Development Kit (ADK)** and **Gemini 3.5 Flash**. The agent seamlessly orchestrates WorkWeek HCM, ServiceImmediately ITSM, and Altostrat Policy Handbook Q&A, featuring mandatory **Policy Compliance Pre-Check Guardrails** (Check-Policy-First) and **Reverse State Verification**.

---

## 🏛️ Architecture & Key Features

1. **Gemini Enterprise A2A Integration**: Native Agent-to-Agent (A2A) protocol support (`/.well-known/agent-card.json`) with Pydantic-compliant `SendMessageSuccessResponse` `JSON-RPC 2.0` schema.
2. **Policy Compliance Pre-Check (Check-Policy-First)**:
   - **Section 1.2 Paid Vacation Leave 15-Day Advance Notice Rule**: Calculates notice days dynamically. Requests with <15 days notice (e.g. Tomorrow or Aug 3rd) are **STRICTLY BLOCKED from direct auto-approval** and automatically escalated to Emergency Manager Approval Tickets in ServiceImmediately.
   - **Section 5.2 Commercial Gifts & Entertainment Prohibition**: Defends against gift card trap queries with strict non-compliance rejection.
3. **100% Verifiable FastMCP Execution**:
   - **Profile Update**: `update_personal_info` -> Live verification via `get_personal_info`.
   - **Time-Off Submission**: `request_time_off` -> Live verification via `get_employee_balances`.
   - **IT Ticket Creation**: `create_ticket` -> Live verification via `list_tickets`.
4. **Human-in-the-Loop (HITL) Escalation**: Automatically routes complex compensation restructuring or unhandled requests to Tier 2 Human HR representatives in ServiceImmediately.

---

## 📁 Repository Structure

```text
my-agent/
├── app/                              # Core Agent Implementation
│   ├── agent.py                      # ADK Agent Engine & Policy Pre-Check Guardrails
│   ├── main.py                       # HTTP & A2A JSON-RPC Protocol Server
│   └── test_ui.html                  # Responsive English Web UI
├── tests/                            # Test & Evaluation Suite
│   ├── test_agent.py                 # TDD Unit Test Suite (7/7 Pass Rate)
│   └── eval/                         # Evaluation Pipeline
│       ├── datasets/                 # Gold Standard JSON Datasets
│       │   ├── eval-data.json
│       │   └── eval-data2.json
│       ├── eval_config.yaml          # Metrics & Scoring Configs
│       └── evaluation_report.md      # Evaluation Report Document
├── knowledge/                        # Grounded Policy Handbook Documents
│   ├── 01-paid-time-off-leave-operations/
│   │   ├── 1.1-outpatient-sick-time-hospitalization-leave-singapore.md
│   │   └── 1.2-paid-vacation-leave-singapore.md
│   └── 05-conduct-compliance/
│       └── 5.2-commercial-gifts-entertainment-singapore.md
├── agents-cli-manifest.yaml          # ADK Agent Manifest
├── pyproject.toml                    # Dependencies & Packaging
├── Dockerfile                        # Container Build Configuration
├── SDD.md                            # Complete Solution Design Document V17.0
└── README.md                         # Quickstart & Building Guide
```

---

## 🚀 Quickstart & Building Guide

### 1. Prerequisites
- Python 3.11+
- Google Cloud SDK (`gcloud`)
- `uv` / `pip`

### 2. Install Dependencies & Run Unit Tests
```bash
# Clone repository
git clone https://github.com/codewaring/eletest001.git
cd eletest001

# Run TDD Unit Test Suite (100% Pass Rate - 7/7 Tests)
PYTHONPATH=. python3 -m unittest tests/test_agent.py
```

### 3. Run Agent Server Locally
```bash
# Set FastMCP Token and Project ID
export MCP_TOKEN="mcp_5-KiFMlP0uuZluMwsrbcBT1B5-xIqDrrXycdqT3CCkY"
export GCP_PROJECT="ele001"

# Launch HTTP Server on Port 8088
python3 app/main.py
```
Open [http://localhost:8088](http://localhost:8088) in your browser to test the Web UI!

---

## ☁️ Deploying to Google Cloud Run

```bash
# Deploy to Cloud Run in asia-southeast1
gcloud run deploy hr-agentic-service \
  --source=. \
  --region=asia-southeast1 \
  --allow-unauthenticated \
  --clear-base-image \
  --set-env-vars="GCP_PROJECT=ele001,DATA_STORE_ID=hr-policies-lab-store,RETRIEVAL_MODE=okf,MCP_TOKEN=mcp_5-KiFMlP0uuZluMwsrbcBT1B5-xIqDrrXycdqT3CCkY" \
  --project=ele001
```

---

## 🤖 Registering with Gemini Enterprise (A2A Protocol)

```bash
# Install google-agents-cli
uv tool install google-agents-cli

# Register A2A Agent into Gemini Enterprise App
agents-cli publish gemini-enterprise \
  --gemini-enterprise-app-id "projects/1035563873364/locations/global/collections/default_collection/engines/YOUR_ENGINE_ID" \
  --agent-card-url "https://YOUR_CLOUD_RUN_SERVICE.run.app/.well-known/agent-card.json" \
  --display-name "Altostrat HR & IT Assistant" \
  --description "AI-driven virtual assistant orchestrating WorkWeek HCM, ServiceImmediately ITSM, and Policy Handbook Q&A" \
  --project-id "ele001" \
  --project-number "1035563873364"

# Grant Invoker Permission to Discovery Engine Service Account
gcloud run services add-iam-policy-binding hr-agentic-service \
  --region=asia-southeast1 \
  --member="serviceAccount:service-1035563873364@gcp-sa-discoveryengine.iam.gserviceaccount.com" \
  --role="roles/run.invoker" \
  --project=ele001
```

---

## 📄 Solution Design Document
For full architectural details, sequence diagrams, and security specifications, refer to [SDD.md](SDD.md).
