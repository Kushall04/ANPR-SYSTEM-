# ConsentGuard AI — Enterprise DPDP Platform

AI-Powered Consent Management Platform aligned with your company requirement stack.

## Tech Stack (As Required)

| Layer | Technology |
|---|---|
| Frontend | **React** (Vite) |
| Backend | **Python FastAPI** |
| Database | **PostgreSQL** |
| Message Queue | **RabbitMQ** |
| AI Layer | LLM-ready service + rule engine |
| API Style | REST APIs |

## Project Structure

```text
dpdp_consent_platform/
├── frontend/          # React app
├── backend/           # FastAPI + PostgreSQL + RabbitMQ
├── docker-compose.yml # PostgreSQL + RabbitMQ
└── .env.example
```

## Run Instructions

### 1) Start PostgreSQL + RabbitMQ

```powershell
docker compose up -d
```

RabbitMQ UI: http://localhost:15672 (user: `dpdp`, pass: `dpdp_pass`)

### 2) Backend setup

```powershell
cd backend
copy ..\.env.example ..\.env
pip install -r requirements.txt
python seed_data.py
python main.py
```

Backend API: http://127.0.0.1:8000/docs

### 3) Frontend setup

```powershell
cd frontend
npm install
npm run dev
```

React App: http://localhost:5173

### 4) Optional — Bank consumer demo

```powershell
cd backend
python bank_consumer.py
```

Shows how bank receives consent events from RabbitMQ.

## Architecture

```text
React Portal
   ↓ REST API
FastAPI Backend
   ↓
PostgreSQL (consent repository + audit logs)
   ↓
RabbitMQ (consent events)
   ↓
Connected Apps (Bank/CRM/HRMS)
```

## Main Features

- Consent Portal (give/view/withdraw)
- Centralized consent repository
- Audit trail
- RabbitMQ event propagation on withdrawal
- AI privacy notice generator
- AI risk engine
- AI compliance assistant
- Consent digital twin

## Company Presentation Line

> Built with React frontend, FastAPI backend, PostgreSQL database, and RabbitMQ event bus for DPDP Act compliant consent lifecycle management.

## Note

Old single-file HTML version still exists in project root (`main.py`, `templates/`) from initial MVP.
Use **`frontend/` + `backend/`** for company submission.
