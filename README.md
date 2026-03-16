# LangGraph Workflow Deployment — A Production Reference Guide

## Overview
This project demonstrates how to build and deploy a custom LangGraph workflow in production, built entirely within the LangChain ecosystem. It covers:
- How a LangGraph workflow should be structured in code — defining states, nodes, edges, and compiling the graph
- How the workflow is exposed as a production-ready Agent Server API using langgraph-cli, including how the API is built and what capabilities it unlocks (thread management, persistence, streaming, and more)
- The LangGraph Server is a commercial product and requires a valid license key to deploy and operate in production. The project walks through the different licensing models — Cloud, Hybrid, and Self-Hosted (including air-gapped environments) — and what each one means for your deployment
- How users interact with the application through a chatbot frontend powered by LangChain's open-source Agent Chat UI, which connects directly to the Agent Server API
- How observability is implemented using LangSmith for monitoring and tracing


## Tech Stack

Here's **Section 2: Tech Stack**:

---

**Original:**

| Layer | Technology |
|---|---|
| LLM Inference | Ollama (`gpt-oss:120b-cloud`) |
| Workflow Orchestration | LangGraph |
| Observability | LangSmith |
| Database | PostgreSQL 15 |
| Cache / Queue | Redis |
| Frontend | agent-chat-ui (Next.js) |
| Containerization | Docker |
| Container Orchestration | Docker Compose |
| Package Manager | uv |

---

**Rephrased:**

| Layer | Technology | Notes |
|---|---|---|
| LLM Inference | Ollama (`gpt-oss:120b-cloud`) | Cloud-hosted inference via Ollama API |
| Workflow Orchestration | LangGraph | Defines and runs the agent graph |
| Agent Server API | `langgraph-cli` | Exposes the graph as a REST API |
| Observability | LangSmith | Tracing, monitoring, and debugging |
| Database | PostgreSQL 15 | Persistent thread and state storage |
| Cache / Queue | Redis | Task queuing and ephemeral state |
| Frontend | Agent Chat UI (Next.js) | LangChain's open-source chatbot UI |
| Containerization | Docker | Individual service images |
| Container Orchestration | Docker Compose | Multi-service local/production deployment |
| Package Manager | `uv` | Fast Python dependency management |

## Structure

```
genai-langgraph-workflow-paid/
├── src/
│   └── my_agent/
│       └── agent.py          # LangGraph workflow definition (states, nodes, edges)
├── Dockerfile.backend         # Builds the LangGraph Agent Server image
├── Dockerfile.frontend        # Builds the Agent Chat UI image
├── docker-compose.yml         # Orchestrates all services (Postgres, Redis, backend, frontend)
├── langgraph.json             # Registers graphs with the LangGraph server
├── pyproject.toml             # Python dependencies and project metadata
├── .env.example               # Template for required environment variables
└── uv.lock                    # Locked dependency versions for reproducible installs
```


## Prerequisites

### LangGraph Server Licensing

The LangGraph Server (Agent Server) is a **commercial product** built on top of `langgraph-cli`. It exposes your LangGraph workflow as a production-ready REST API with built-in capabilities like thread management, state persistence, and streaming. However, it **requires a valid license key** to deploy and operate.

One of the following keys must be provided as an environment variable to the server container:

- **`LANGSMITH_API_KEY`** — Used for **Cloud** or **Hybrid** deployment models. Validates your subscription against the LangSmith SaaS control plane. Usage-based billing applies and basic telemetry is reported to LangSmith cloud.

- **`LANGGRAPH_CLOUD_LICENSE_KEY`** — Used for **Self-Hosted** deployments within your own infrastructure (Kubernetes, Docker). Typically part of an Enterprise agreement. Supports two validation modes:
  - **Platform License Key** — The default enterprise license. Requires network egress to `https://beacon.langchain.com` to validate and report billing telemetry.
  - **Air-gapped License Key** — For highly regulated or secure environments with no external network access. Validation does not require any outbound network egress. Usage is self-reported through periodic audits as per your enterprise agreement.

### Ollama Account

This project uses **Ollama Cloud** for LLM inference. You will need a free Ollama account to get an API key.

**Note:** Ollama Cloud provides free inference which is sufficient for experimentation. However, for production deployments, it is recommended to use proprietary models hosted within your own infrastructure (e.g., Azure OpenAI within your VPC) for security, latency, and compliance reasons.



## Environment Setup

### OS Level Dependencies

Ensure the following tools are installed on your machine before getting started:

- **Docker** — Required to build and run containerized services. [Install Docker](https://docs.docker.com/get-docker/)
- **Git** — Required to clone the repository. [Install Git](https://git-scm.com/downloads)

Clone the repository:
```shell
git clone https://github.com/amitkumarmahapatra/genai-langgraph-workflow-paid.git
cd genai-langgraph-workflow-paid
```

### Project Level Setup

1. **Install `uv`** — This project uses `uv` as the Python package manager. [Install uv](https://docs.astral.sh/uv/getting-started/installation/)

2. **Install dependencies** — Sync all Python packages into the project virtual environment:
    ```shell
    uv sync
    ```

3. **Configure your `.env` file** — Copy the example file and fill in all required values:
    ```shell
    cp .env.example .env
    ```

    | Variable | Description |
    |---|---|
    | `POSTGRES_USER` | PostgreSQL username |
    | `POSTGRES_PASSWORD` | PostgreSQL password |
    | `POSTGRES_DB` | PostgreSQL database name |
    | `REDIS_URI` | Redis connection string (default: `redis://redis:6379`) |
    | `DATABASE_URI` | Full PostgreSQL connection string |
    | `LANGSMITH_API_KEY` | Your LangSmith API key (also serves as the LangGraph Server license) |
    | `LANGSMITH_PROJECT` | Your LangSmith project name for grouping traces |
    | `OLLAMA_API_KEY` | Your Ollama Cloud API key for LLM inference |
    


## Testing Workflow

The LangGraph workflow is the core business logic of this application and should be thoroughly tested locally before deploying to production. LangGraph provides a lightweight local development server with an **in-memory database** — no Postgres or Redis required — making it fast to iterate on your graph.

**Step 1 — Install the in-memory dev dependency:**
```shell
uv add langgraph-cli[inmem]
```

**Step 2 — Start the local LangGraph dev server:**
```shell
uv run langgraph dev
```

This spins up a local Agent Server powered by FastAPI. You can explore all available API endpoints at:
```
http://localhost:2024/docs
```

### Understanding `langgraph.json`

The `langgraph.json` file at the root of the project is the configuration file for the LangGraph server. It tells the server which graphs to register, where to find them, and which environment file to use for secrets.

```json
{
  "dependencies": ["."],
  "graphs": {
    "agent": "./src/my_agent/agent.py:graph"
  },
  "env": ".env"
}
```

- **`dependencies`** — Specifies the packages or local projects the server should install. `"."` refers to the current project itself. This can also point to other local packages or PyPI dependencies, commonly used for shared utilities like authentication services.
- **`graphs`** — Registers one or more graphs with the server. Each key is the graph's route name and the value points to the compiled graph object in your code. This project registers a single graph (`agent`), but multiple graphs can be added here for more complex workflows.
- **`env`** — Points to the `.env` file containing your secret keys and environment variables.



## Understanding Individual Components

This section walks through setting up each service independently. This is useful for understanding what each component does and for debugging individual services in isolation before running the full stack with Docker Compose.

#### Postgres

Postgres serves as the **persistent storage layer** for the LangGraph Agent Server — storing conversation threads, checkpoints, and graph state across sessions.

**Pull the image:**
```shell
docker pull postgres:15-trixie
```

**Run the container:**
```shell
docker run --name chatbot-postgres \
  -e POSTGRES_PASSWORD=<your_postgres_password> \
  -p 5432:5432 \
  -d postgres:15-trixie
```

---

#### Redis

Redis is used as the **cache and task queue** for the Agent Server — managing background task execution and ephemeral state between requests.

**Pull the image:**
```shell
docker pull redis:trixie
```

**Run the container:**
```shell
docker run --name chatbot-redis \
  -p 6379:6379 \
  -d redis:trixie
```

---

#### Backend (Agent Server)

The backend is the **LangGraph Agent Server** — a production-ready REST API that exposes your compiled graph. It is built from a `Dockerfile.backend` which is auto-generated from your `langgraph.json` configuration using the `langgraph dockerfile` command.

> **Note:** The `Dockerfile.backend` is already present in the repo. Only re-run the generation command if you make changes to `langgraph.json`.

**Regenerate the Dockerfile (if needed):**
```shell
langgraph dockerfile -c langgraph.json Dockerfile.backend
```

**Build the backend image:**
```shell
docker build -f Dockerfile.backend -t agent-server:latest .
```

**Run the container:**
```shell
docker run -d \
  --name chatbot-agent \
  -p 8123:8000 \
  --link chatbot-postgres \
  --link chatbot-redis \
  -e DATABASE_URI="postgres://postgres:<your_postgres_password>@chatbot-postgres:5432/postgres" \
  -e REDIS_URI="redis://chatbot-redis:6379" \
  -e LANGSMITH_API_KEY="<your-langsmith-key>" \
  -e OLLAMA_API_KEY="<your-ollama-key>" \
  agent-server:latest
```

The Agent Server will be available at `http://localhost:8123`.

---

#### Frontend (Agent Chat UI)

The frontend is LangChain's open-source **[Agent Chat UI](https://github.com/langchain-ai/agent-chat-ui)** — a Next.js based chatbot interface that connects directly to the Agent Server API, providing a ready-to-use chat experience out of the box.

**Build the frontend image:**
```shell
docker build -f Dockerfile.frontend -t frontend:latest .
```

**Run the container:**
```shell
docker run -d \
  --name chatbot-ui \
  -p 3000:3000 \
  --link chatbot-agent \
  -e LANGGRAPH_API_URL="http://chatbot-agent:8000" \
  frontend:latest
```

The Chat UI will be available at `http://localhost:3000`.



## Running With Docker Compose
### Running With Docker Compose

Docker Compose is the **recommended approach** for running the full stack. It orchestrates all four services — Postgres, Redis, the LangGraph Agent Server, and the Agent Chat UI — in a single workflow, handling networking and dependencies between services automatically.

#### One-Time Setup

These steps only need to be run once, or whenever you make changes to the source code or Dockerfiles.

**Step 1 — Build the backend image:**
```shell
docker build -f Dockerfile.backend -t backend:latest .
```

**Step 2 — Build the frontend image:**
```shell
docker build -f Dockerfile.frontend -t frontend:latest .
```


#### Starting the Stack

**Step 3 — Start all services:**
```shell
docker compose up -d
```

Once running, the services will be available at:

| Service | URL |
|---|---|
| Frontend (Chat UI) | `http://localhost:3000` |
| LangGraph Agent API | `http://localhost:8123` |
| Postgres | `localhost:5432` |
| Redis | `localhost:6379` |


#### Stopping the Stack

```shell
docker compose down
```

> **Note:** Running `docker compose down` stops and removes the containers but preserves your Postgres data volume. To do a full reset including data, run `docker compose down -v`.