<![CDATA[# VECTRA — ML Model Migration Console

> **V**ertex **E**xport & **C**loud **TR**ansfer **A**utomation

An enterprise-grade, containerized application that automates the migration of Machine Learning models from **Databricks (MLflow)** to **Google Cloud Vertex AI** — with a real-time UI, asynchronous agentic workflow, and human-in-the-loop approval.

---

## Table of Contents

- [High-Level Architecture](#high-level-architecture)
- [End-to-End Flow](#end-to-end-flow)
- [Agentic Workflow (LangGraph Pipeline)](#agentic-workflow-langgraph-pipeline)
- [Project Structure](#project-structure)
- [Technology Stack](#technology-stack)
- [API Reference](#api-reference)
- [Getting Started](#getting-started)
- [Environment Variables](#environment-variables)
- [License](#license)

---

## High-Level Architecture

```mermaid
graph TB
    subgraph "Browser"
        UI["React Frontend<br/>(Vite + Nginx)"]
    end

    subgraph "Docker Compose Cluster"
        API["FastAPI<br/>API Service<br/>:8000"]
        WORKER["Celery Worker<br/>(LangGraph Engine)"]
        REDIS["Redis<br/>Message Broker<br/>:6379"]
        PG["PostgreSQL<br/>Checkpoints + Audit<br/>:5432"]
    end

    subgraph "External Services"
        DB["Databricks<br/>MLflow Registry"]
        GCS["Google Cloud<br/>Storage (GCS)"]
        VAI["Vertex AI<br/>Model Registry<br/>& Endpoints"]
    end

    UI -- "REST API" --> API
    API -- "Task Queue" --> REDIS
    REDIS -- "Consume" --> WORKER
    WORKER -- "Checkpoints<br/>& Audit Logs" --> PG
    API -- "Read State" --> PG

    WORKER -- "1. Validate & Export" --> DB
    WORKER -- "2. Stage Artifacts" --> GCS
    WORKER -- "3. Register & Deploy" --> VAI
```

---

## End-to-End Flow

The diagram below traces a single migration from the moment a user opens the console to the final deployed endpoint on Vertex AI.

```mermaid
sequenceDiagram
    autonumber
    participant U as 👤 User (Browser)
    participant F as React Frontend
    participant A as FastAPI API
    participant R as Redis
    participant W as Celery Worker
    participant PG as PostgreSQL
    participant DB as Databricks MLflow
    participant GCS as Google Cloud Storage
    participant V as Vertex AI

    rect rgb(30, 35, 55)
    Note over U,F: Phase 1 — Credential Input
    U->>F: Fill Databricks Host, Token,<br/>Model Name, Version,<br/>GCP Project, Region, Bucket
    U->>F: Click "🚀 Start Migration"
    end

    rect rgb(30, 45, 55)
    Note over F,A: Phase 2 — Trigger Workflow
    F->>A: POST /api/migration/start
    A->>A: Generate migration_id (UUID)
    A->>R: Enqueue Celery task<br/>(run_migration_workflow)
    A-->>F: 200 OK { migration_id, status: QUEUED }
    F->>F: Start polling GET /api/migration/{id}<br/>every 2 seconds
    end

    rect rgb(25, 40, 60)
    Note over W,DB: Phase 3 — Validation Node
    R->>W: Dequeue task
    W->>W: Compile LangGraph with<br/>PostgresSaver checkpointer
    W->>DB: Validate Databricks credentials
    W->>DB: Check model/version exists
    W->>GCS: Validate GCP credentials
    W->>PG: Save checkpoint (validate ✓)
    end

    rect rgb(25, 50, 60)
    Note over W,GCS: Phase 4 — Export Node
    W->>DB: Download model artifacts<br/>(mlflow.artifacts.download)
    W->>GCS: Upload to gs://bucket/mlflow_exports/...<br/>(idempotent — skip if exists)
    W->>PG: Save checkpoint (export ✓)
    end

    rect rgb(60, 45, 25)
    Note over W,U: Phase 5 — Human-in-the-Loop (HITL)
    W->>PG: Save checkpoint + interrupt
    Note over W: Graph pauses (interrupt_before)
    F->>A: GET /api/migration/{id}
    A->>PG: Read checkpoint state
    A-->>F: { status: WAITING_FOR_APPROVAL }
    F->>U: Show Approval Dialog
    U->>F: Click "✓ Approve & Deploy"
    F->>A: POST /api/migration/{id}/approve<br/>{ approved: true }
    A->>PG: Update state (is_approved=true)
    A->>R: Re-enqueue Celery task (resume)
    end

    rect rgb(25, 55, 40)
    Note over W,V: Phase 6 — Deployment Node
    R->>W: Dequeue resumed task
    W->>V: Upload model to Vertex AI<br/>Model Registry (idempotent)
    W->>V: Create Endpoint (idempotent)
    W->>V: Deploy model to Endpoint
    W->>PG: Save checkpoint (deploy ✓)
    end

    rect rgb(35, 40, 55)
    Note over W,PG: Phase 7 — Audit Node
    W->>PG: Write AuditLog record<br/>(model, endpoint, latency, status)
    W->>PG: Save final checkpoint (audit ✓)
    Note over W: Graph reaches END
    end

    rect rgb(25, 55, 45)
    Note over F,U: Phase 8 — Completion
    F->>A: GET /api/migration/{id}
    A-->>F: { status: COMPLETED, steps: [...] }
    F->>U: Show result details<br/>(Vertex Model ID, Endpoint ID, GCS URI)
    end
```

---

## Agentic Workflow (LangGraph Pipeline)

The core of VECTRA is a stateful **LangGraph `StateGraph`** that models the migration as a directed acyclic graph with conditional routing and a human-in-the-loop interrupt.

```mermaid
stateDiagram-v2
    [*] --> validate_node
    validate_node --> export_node : Validation Passed
    validate_node --> audit_node : Validation Failed

    export_node --> hitl_node : Export Successful
    export_node --> audit_node : Export Failed

    hitl_node --> deploy_node : ✅ Approved
    note right of hitl_node : ⏸ Graph pauses here\n(interrupt_before)\nAwaits human approval

    deploy_node --> audit_node

    audit_node --> [*]
```

### Node Descriptions

| # | Node | Responsibility | Idempotent? |
|---|------|---------------|-------------|
| 1 | **Validation** | Verifies Databricks auth (host + token), checks the MLflow model/version exists, validates GCP credentials by initializing a Storage client | N/A |
| 2 | **Export** | Downloads model artifacts from MLflow to a temp directory, then uploads to `gs://{bucket}/mlflow_exports/{model}/v{version}/` | ✅ Checks if `MLmodel` blob already exists in GCS before uploading |
| 3 | **HITL** | Placeholder node — graph pauses **before** this node via `interrupt_before`. Execution resumes only after an admin calls the `/approve` endpoint | N/A |
| 4 | **Deployment** | Registers the model in Vertex AI Model Registry (`Model.upload`), creates an Endpoint, and deploys the model | ✅ Checks for existing model/endpoint by `display_name` |
| 5 | **Audit** | Writes a final `AuditLog` record to PostgreSQL with migration ID, model details, Vertex resource IDs, status, and latency | ✅ |

### State Schema

All nodes read from and write to a shared `MigrationState` (a `TypedDict`):

```
migration_id, model_name, model_version, gcs_bucket, gcp_project, gcp_region
databricks_host, databricks_token, gcp_service_account_json
validation_status, validation_message
gcs_artifact_uri, export_status
is_approved, approval_comments
vertex_model_id, vertex_endpoint_id, deploy_status
audit_logged, error
current_step, completed_steps  ← (used by the UI stepper)
```

Checkpoints are persisted to **PostgreSQL** via `langgraph-checkpoint-postgres`, enabling:
- **Crash recovery** — if the worker restarts, it resumes from the last checkpoint.
- **HITL** — the graph pauses, the API reads the checkpoint, and the UI renders the approval dialog.

---

## Project Structure

```
databricks_vertex_migration/
├── README.md
├── Dockerfile                        # Multi-stage: python:3.11 builder → production
├── docker-compose.yml                # 5 services: api, worker, redis, postgres, frontend
├── requirements.txt
│
├── backend/                          # FastAPI + LangGraph + Celery
│   ├── main.py                       # FastAPI app entry-point (CORS, lifespan)
│   ├── config.py                     # Pydantic BaseSettings (env vars)
│   ├── celery_app.py                 # Celery instance (decoupled from tasks)
│   │
│   ├── api/
│   │   └── routes.py                 # REST endpoints (/start, /{id}, /{id}/approve)
│   │
│   ├── schemas/
│   │   └── migration.py              # Pydantic request/response + StepStatus
│   │
│   ├── services/
│   │   └── migration_service.py      # Derives step statuses from LangGraph state
│   │
│   ├── workflow/
│   │   ├── state.py                  # MigrationState TypedDict
│   │   ├── nodes.py                  # Node function implementations
│   │   └── graph.py                  # StateGraph construction & edges
│   │
│   ├── integrations/
│   │   ├── databricks.py             # MLflow SDK: validate, check model, export to GCS
│   │   └── vertex.py                 # Vertex AI SDK: validate GCP, deploy model
│   │
│   ├── db/
│   │   ├── engine.py                 # SQLAlchemy engine + session factory
│   │   ├── models.py                 # AuditLog ORM model
│   │   └── checkpoint.py             # LangGraph PostgresSaver helper
│   │
│   ├── workers/
│   │   └── tasks.py                  # Celery task: run_migration_workflow
│   │
│   └── core/
│       └── logging.py                # JSON-formatted logger (python-json-logger)
│
└── frontend/                         # React (Vite) SPA
    ├── Dockerfile                    # node:20 build → nginx:alpine serve
    ├── package.json
    ├── vite.config.js                # Dev proxy /api → localhost:8000
    ├── index.html
    └── src/
        ├── main.jsx                  # React entry-point
        ├── App.jsx                   # Root component (form ↔ stepper state machine)
        ├── index.css                 # Premium dark-mode design system
        ├── api/
        │   └── migrationApi.js       # Axios service (start, status, approve)
        ├── components/
        │   ├── Layout.jsx            # App shell + navbar
        │   ├── CredentialsForm.jsx   # 3-card credential input form
        │   ├── MigrationStepper.jsx  # Vertical pipeline stepper
        │   ├── StepCard.jsx          # Individual step indicator
        │   └── ApprovalDialog.jsx    # HITL approve/reject modal
        └── hooks/
            └── useMigrationPolling.js # Polls status every 2s
```

---

## Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Frontend** | React 18 + Vite 5 | Premium dark-mode SPA with real-time stepper |
| **API** | FastAPI (Python 3.11) | Async REST endpoints with Pydantic validation |
| **Workflow Engine** | LangGraph (`StateGraph`) | Stateful, multi-step agentic pipeline with HITL |
| **Async Processing** | Celery + Redis | Non-blocking task execution |
| **Migration Bridge** | MLflow SDK, `google-cloud-storage`, `google-cloud-aiplatform` | Databricks export + Vertex AI deployment |
| **State Persistence** | PostgreSQL + `langgraph-checkpoint-postgres` | Crash-safe checkpointing + audit logs |
| **Infrastructure** | Docker + Docker Compose | Multi-stage builds, non-root user, 5-service orchestration |

---

## API Reference

### `POST /api/migration/start`

Triggers a new migration workflow.

**Request Body:**
```json
{
  "databricks_host": "https://adb-xxxxx.azuredatabricks.net",
  "databricks_token": "dapi••••••••",
  "model_name": "my-classification-model",
  "model_version": "1",
  "gcp_project": "my-gcp-project-123",
  "gcp_region": "us-central1",
  "gcs_bucket": "my-migration-bucket"
}
```

**Response (200):**
```json
{
  "migration_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "QUEUED",
  "message": "Migration workflow has been queued."
}
```

---

### `GET /api/migration/{migration_id}`

Returns the current status of every workflow step (consumed by the UI stepper).

**Response (200):**
```json
{
  "migration_id": "550e8400-...",
  "overall_status": "WAITING_FOR_APPROVAL",
  "steps": [
    { "name": "validate", "label": "Credential Validation", "status": "success" },
    { "name": "export",   "label": "Export to GCS",          "status": "success" },
    { "name": "approve",  "label": "Human Approval",         "status": "waiting",
      "message": "Waiting for manual approval." },
    { "name": "deploy",   "label": "Deploy to Vertex AI",    "status": "pending" },
    { "name": "audit",    "label": "Audit Logging",          "status": "pending" }
  ],
  "error": null
}
```

Possible `overall_status` values: `RUNNING`, `WAITING_FOR_APPROVAL`, `COMPLETED`, `FAILED`.

---

### `POST /api/migration/{migration_id}/approve`

Approves or rejects a migration waiting at the HITL gate.

**Request Body:**
```json
{
  "approved": true,
  "comments": "LGTM — deploy to production."
}
```

**Response (200):**
```json
{
  "migration_id": "550e8400-...",
  "status": "RESUMED",
  "message": "Workflow resumed."
}
```

---

### `GET /health`

Health-check endpoint.

```json
{ "status": "healthy", "service": "VECTRA Migration Service" }
```

---

## Getting Started

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) & Docker Compose
- (Optional for local dev) Node.js 20+, Python 3.11+

### Quick Start (Docker Compose)

```bash
# Clone and navigate
cd databricks_vertex_migration

# (Optional) Place your GCP service account key
cp /path/to/sa-key.json ./credentials.json
# Then uncomment the volume mount lines in docker-compose.yml

# Build and start all 5 services
docker-compose up --build -d

# Open the console
open http://localhost:3000
```

### Local Development (Frontend only)

```bash
cd frontend
npm install
npm run dev
# → http://localhost:5173  (proxies /api to :8000)
```

### Local Development (Backend only)

```bash
pip install -r requirements.txt

# Start Redis and Postgres (or use Docker)
docker-compose up redis postgres -d

# Start the API
uvicorn backend.main:app --reload --port 8000

# Start the Celery worker (separate terminal)
celery -A backend.celery_app:celery_app worker --loglevel=info
```

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql://user:password@localhost:5432/migration_db` | PostgreSQL connection string |
| `CELERY_BROKER_URL` | `redis://localhost:6379/0` | Redis broker URL |
| `CELERY_RESULT_BACKEND` | `redis://localhost:6379/0` | Celery result backend |
| `GOOGLE_APPLICATION_CREDENTIALS` | — | Path to GCP service account JSON |
| `DATABRICKS_HOST` | — | Fallback Databricks workspace URL |
| `DATABRICKS_TOKEN` | — | Fallback Databricks access token |
| `CORS_ORIGINS` | `["http://localhost:3000","http://localhost:5173"]` | Allowed CORS origins |

> **Note:** Databricks and GCP credentials are primarily passed per-request from the UI. Environment variables serve as fallbacks for headless/CI usage.

---

## License

MIT — see [LICENSE](./LICENSE) for details.
]]>
