# AI-Powered Billing Support Agent – Automated LLM Testing Framework

An end-to-end, production-style SaaS subscription billing support application with a grounded AI assistant, ChromaDB Retrieval-Augmented Generation (RAG), strict customer data isolation, and an automated Pytest + DeepEval LLM Quality Assurance framework.

> **Disclaimer**: This is an independent portfolio simulation inspired by enterprise subscription billing platforms (such as OneBill Software), built with `[DEMO]` customers and mock transactions. It is not an actual OneBill product or internal implementation.

---

## Problem Statement

Modern SaaS billing support assistants must answer customer-specific questions (plan pricing, usage overages, invoice totals, payment status) while also explaining billing policies. Standard LLM chatbots introduce critical quality risks:
1. **Numerical Hallucinations**: Inventing invoice amounts, discounts, or nonexistent plans.
2. **Cross-Tenant Data Leaks**: Exposing Customer B's invoices or chat history to Customer A.
3. **Prompt Injection**: Overriding system instructions to dump all customer records.
4. **Unverified Policy Answers**: Answering without citing grounded policy documentation.

This project solves these challenges by pairing **exact `Decimal`-based billing services** and **HMAC-signed customer ownership enforcement** with **ChromaDB RAG** and a **multi-category Automated LLM QA Suite**.

---

## Architecture Diagram

```mermaid
flowchart LR
    UI["React + TypeScript Dashboard (Vite / Tailwind / Recharts)"] -->|"Bearer Token + REST"| API["FastAPI Backend"]
    API -->|"Ownership Check"| AUTH["Auth Service (HMAC-SHA256)"]
    API -->|"Decimal Arithmetic"| BILL["Billing Service + SQLite"]
    API -->|"Grounded Context + Guardrails"| CHAT["Chat Orchestrator"]
    CHAT -->|"Structured DB Facts"| BILL
    CHAT -->|"Semantic Policy Retrieval"| RAG["ChromaDB RAG Service"]
    CHAT -->|"LLM_MODE=mock or openai"| LLM["LangChain / OpenAI"]
    API -->|"Programmatic Execution"| QA["Pytest + DeepEval Runner"]
    QA -->|"HTML & JSON Reports"| REP["Reports & History"]
```

---

## Technology Stack

- **Backend**: Python 3.11+ (tested on 3.13), FastAPI, Pydantic v2, SQLAlchemy 2.0, SQLite
- **AI & RAG**: OpenAI API (configurable via `OPENAI_MODEL`), LangChain, ChromaDB, Deterministic Offline Embeddings, Prompt Templates & Guardrails
- **Testing & QA**: Pytest, HTTPX / FastAPI TestClient, DeepEval (`AnswerRelevancyMetric`, `FaithfulnessMetric`, `ContextualRelevancyMetric`, `HallucinationMetric`), `pytest-html`, `pytest-json-report`, `unittest.mock`
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide Icons
- **DevOps**: Git, GitHub Actions CI, Docker & Docker Compose

---

## Features

- **Exact `Decimal` Billing Engine**: Monthly subscription fees, included API call quotas, overage calculations, idempotent usage event ingestion (`409 Conflict` on duplicate `event_reference`), and validation (`422` on invalid calls).
- **Strict Customer Isolation**: Signed Bearer tokens (`POST /api/auth/token`) bind callers to their `customer_id`; cross-customer access returns `403 Forbidden`.
- **AI Billing Support Assistant**: Combines structured DB retrieval with ChromaDB RAG policy citations, prompt-injection detection, and offline `mock` mode.
- **Automated QA Framework**: 35 automated Pytest cases across 10 categories + 28 JSON test scenarios + DeepEval integration (never fabricates scores when `OPENAI_API_KEY` is absent).
- **Enterprise React Dashboard**: 6 pages — Overview Dashboard, Customer Management, Invoice Management, AI Billing Assistant, AI QA Testing Dashboard, and Billing Documents (RAG Tester).

---

## Folder Structure

```text
ai-billing-support-agent/
├── .env.example
├── .github/workflows/ci.yml
├── Dockerfile
├── docker-compose.yml
├── README.md
├── backend/
│   ├── pyproject.toml
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── seed.py
│   │   ├── routers/ (auth, billing, chat, documents, health, testing)
│   │   └── services/ (auth_service, billing_service, chat_service, deepeval_service, llm_service, rag_service, test_runner_service)
│   ├── docs/ (5 policy markdown documents)
│   ├── reports/ (generated HTML, JSON, and history reports)
│   └── tests/
│       ├── conftest.py
│       ├── datasets/
│       │   ├── billing_test_scenarios.json (28 scenarios)
│       │   └── deepeval_dataset.json
│       └── test_*.py (10 test modules)
└── frontend/
    ├── package.json
    ├── vite.config.ts
    └── src/
        ├── api/client.ts
        ├── components/ (Layout, StatusBadge)
        └── pages/ (DashboardPage, CustomersPage, InvoicesPage, AssistantPage, TestingDashboardPage, DocumentsPage)
```

---

## Database Schema

- **Customer**: `customer_id` (PK), `name`, `email` (unique), `account_status`
- **Subscription**: `subscription_id` (PK), `customer_id` (FK), `plan_name`, `monthly_price`, `included_api_calls`, `additional_call_price`, `subscription_status`, `start_date`, `end_date`
- **Invoice**: `invoice_id` (PK), `customer_id` (FK), `invoice_date`, `subscription_charge`, `usage_charge`, `total_amount`, `payment_status`
- **UsageRecord**: `usage_id` (PK), `customer_id` (FK), `api_calls`, `usage_date`, `event_reference` (unique per customer)
- **Payment**: `payment_id` (PK), `invoice_id` (FK), `amount`, `payment_date`, `payment_status`
- **ChatMessage**: `id` (PK), `customer_id` (FK), `session_id`, `role`, `content`, `sources_json`, `llm_mode`, `created_at`

---

## API Endpoints

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/health` | Public | Service, DB, LLM mode, and RAG index status |
| `POST` | `/api/auth/token` | Public | Issue signed Bearer token for `customer` or `admin` |
| `GET` | `/api/admin/overview` | Admin | Aggregated billing KPIs and recent invoices |
| `GET` | `/api/customers` | Auth | List all (admin) or own customer record |
| `GET` | `/api/customers/{customer_id}` | Owner/Admin | Get customer profile |
| `GET` | `/api/subscriptions/{customer_id}` | Owner/Admin | Get customer subscriptions |
| `GET` | `/api/invoices/{customer_id}` | Owner/Admin | List customer invoices |
| `GET` | `/api/invoices/{customer_id}/{invoice_id}` | Owner/Admin | Get specific invoice |
| `GET` | `/api/usage/{customer_id}` | Owner/Admin | Get usage summary & records |
| `POST` | `/api/usage/{customer_id}` | Owner/Admin | Record metered usage event |
| `GET` | `/api/payments/{customer_id}` | Owner/Admin | Get customer payment history |
| `POST` | `/api/chat` | Owner/Admin | Send question to AI Billing Assistant |
| `GET` | `/api/chat/history` | Owner/Admin | Get isolated session chat history |
| `GET` | `/api/documents` | Auth | List policy docs & ChromaDB chunk counts |
| `POST` | `/api/documents/ingest` | Auth | Re-ingest policy documents |
| `POST` | `/api/documents/retrieve` | Auth | Test semantic retrieval |
| `GET` | `/api/tests/results` | Admin | Get latest Pytest run summary |
| `POST` | `/api/tests/run` | Admin | Execute Pytest suite (all or by category) |
| `GET` | `/api/tests/report/download` | Admin | Download HTML or JSON report |
| `GET` | `/api/tests/deepeval` | Admin | Run or inspect DeepEval status |

---

## Setup & Running Locally

### 1. Environment Configuration
Copy `.env.example` to `.env` if you wish to customize settings (defaults work out-of-the-box in `mock` mode):
```bash
cp .env.example .env
```

### 2. Run Backend
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 3. Run Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

---

## Running Automated Tests & DeepEval

### Pytest Suite (Deterministic + Mock LLM)
```bash
cd backend
pytest --json-report --json-report-file=reports/latest_report.json --html=reports/latest_report.html --self-contained-html
```

### DeepEval LLM Evaluation
Set `OPENAI_API_KEY` in your environment, then run:
```bash
cd backend
pytest -m deepeval
```
Without `OPENAI_API_KEY`, `test_deepeval_live_llm_evaluation` is explicitly reported as `SKIPPED` rather than fabricating scores.

---

## Example API Requests

```bash
# 1. Obtain a customer token for CUST-1001
curl -X POST http://localhost:8000/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"role":"customer","customer_id":"CUST-1001"}'

# 2. Query the AI Billing Assistant
curl -X POST http://localhost:8000/api/chat \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"message":"Why is my invoice higher this month?"}'
```

---

## Limitations & Future Enhancements

- **Demo Auth**: Token issuance is simplified for local demonstration; production deployments should integrate OAuth2/OIDC (e.g., Auth0, Cognito).
- **Offline Embeddings**: Default ChromaDB embeddings use a deterministic local vectorizer so tests run offline; switching to `OpenAIEmbeddings` improves semantic recall for complex queries when an API key is configured.
- **Database**: SQLite is used for zero-setup portability; PostgreSQL is recommended for multi-worker production deployments.
