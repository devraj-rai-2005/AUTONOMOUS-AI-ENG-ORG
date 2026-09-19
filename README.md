
# 🤖 Autonomous AI Engineering Organization

### Enterprise Multi-Agent Software Development Lifecycle Platform

**From issue → requirements → architecture → code → tests → security → review → human approval → Git PR**

[![Python 3.10](https://img.shields.io/badge/Python-3.10-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/Orchestration-LangGraph-orange.svg)](https://github.com/langchain-ai/langgraph)
[![Next.js](https://img.shields.io/badge/Next.js-14-black.svg)](https://nextjs.org/)
[![Docker](https://img.shields.io/badge/Sandbox-Docker-2496ED.svg)](https://www.docker.com/)
[![PostgreSQL](https://img.shields.io/badge/State-PostgreSQL-336791.svg)](https://www.postgresql.org/)

</div>

---

## 📌 Overview

The **Autonomous AI Engineering Organization** is a production-oriented, multi-agent AI software engineering platform designed to automate repetitive parts of the software development lifecycle.

Modern engineering teams spend significant time on routine work such as:

- CRUD endpoints, schemas, and models
- Unit and integration test scaffolding
- Code-quality checks
- OWASP Top 10 security review
- Packaging changes into Git branches and Pull Requests
- Coordinating engineering approvals

This platform turns those activities into an **orchestrated AI engineering workflow**.

Instead of using one LLM as a coding assistant, the system coordinates specialized agents with explicit responsibilities, state boundaries, validation steps, security controls, and **Human-in-the-Loop (HITL)** approval gates.

The result is an AI engineering organization that can take a software issue from a raw request to a tested and reviewed Pull Request while keeping humans in control of architectural and production-release decisions.

---

# 🎯 Core Use Case

A user submits an engineering task such as:

```text
Build a thread-safe token blacklist service using FastAPI and Pydantic v2
with full pytest coverage.
```

The platform transforms that request into a controlled software delivery pipeline:

```text
User Issue / Ticket
        │
        ▼
Product Analyst
        │
        │ Requirements + Acceptance Criteria
        ▼
Software Architect
        │
        │ Architecture + File Plan
        ▼
┌──────────────────────┐
│     HITL GATE 1      │
│ Approve Architecture │
└──────────┬───────────┘
           │
           ▼
Code Developer
        │
        │ Production Code + Tests
        ▼
Docker Sandbox
        │
        │ Isolated pytest execution
        ▼
Security Auditor
        │
        ▼
Code Reviewer
        │
        ▼
┌──────────────────────┐
│     HITL GATE 2      │
│  Approve Production  │
└──────────┬───────────┘
           │
           ▼
Release Engineer
           │
           ▼
      Git Branch / PR
```

---

# 🏗️ System Architecture

```text
                         ┌──────────────────────┐
                         │   Next.js Dashboard  │
                         │      User Prompt     │
                         └──────────┬───────────┘
                                    │
                                    ▼
                         ┌──────────────────────┐
                         │     FastAPI API      │
                         └──────────┬───────────┘
                                    │
                                    ▼
              ┌────────────────────────────────────────┐
              │          LangGraph Orchestration        │
              │                                        │
              │  Product Analyst                       │
              │        │                               │
              │        ▼                               │
              │  Software Architect                    │
              │        │                               │
              │        ▼                               │
              │     HITL Gate 1                        │
              │        │                               │
              │        ▼                               │
              │  Code Developer                        │
              │        │                               │
              │        ▼                               │
              │  Test Engineer                         │
              │        │                               │
              │        ▼                               │
              │  Security Auditor                      │
              │        │                               │
              │        ▼                               │
              │  Code Reviewer                          │
              │        │                               │
              │        ▼                               │
              │     HITL Gate 2                        │
              │        │                               │
              │        ▼                               │
              │  Release Engineer                      │
              └────────────────┬───────────────────────┘
                               │
              ┌────────────────┼─────────────────┐
              ▼                ▼                 ▼
        PostgreSQL        Docker Sandbox       Git
        Checkpoints       Isolated Tests       PR/Branch
```

---

# 🤖 Agent Organization

Each agent has a focused responsibility instead of allowing one model to perform the entire workflow.

| Agent | Responsibility | Key Guardrail |
|---|---|---|
| **Product Analyst** | Converts raw requests into technical requirements and acceptance criteria | Does not generate implementation code |
| **Software Architect** | Creates architecture, file plans, dependencies, and safety contracts | Enforces self-contained project structure |
| **Supervisor / HITL 1** | Controls architecture approval | Workflow cannot continue without approval |
| **Code Developer** | Generates production-grade typed code and tests | No phantom imports or missing referenced modules |
| **Test Engineer** | Runs tests inside Docker | Never executes generated code directly on host |
| **Security Auditor** | Checks vulnerabilities, secrets, unsafe imports, and OWASP risks | Critical/high risks block release |
| **Code Reviewer** | Evaluates quality, maintainability, typing, architecture, and tests | Produces structured review and score |
| **Supervisor / HITL 2** | Controls production-release approval | No release without human sign-off |
| **Release Engineer** | Creates release branch, commits changes, and prepares PR | Operates only after final approval |

---

# 🔄 End-to-End Workflow

## 1. User Request

The user creates an engineering mission from the Next.js dashboard.

Example:

```text
Build a thread-safe token blacklist service using FastAPI and Pydantic v2
with full pytest coverage.
```

The request enters the FastAPI backend and is converted into the initial LangGraph state.

---

## 2. Product Analysis

The **Product Analyst** extracts:

- Functional requirements
- Non-functional requirements
- Acceptance criteria
- Constraints
- Expected testing requirements

The agent focuses on understanding the problem rather than prematurely writing code.

---

## 3. Architecture Planning

The **Software Architect** transforms the requirements into an implementation blueprint.

For example:

```text
app/main.py
app/service.py
app/schemas.py
app/routes.py
tests/test_blacklist.py
```

The architect also evaluates:

- File dependencies
- Repository structure
- Implementation boundaries
- Safety contracts
- Potential blast radius

---

## 4. HITL Gate 1 — Architecture Approval

The workflow pauses before code generation.

The human reviews the proposed architecture and file plan.

```text
Architecture Plan
       │
       ▼
Human Review
       │
   ┌───┴───┐
   │       │
Approve   Reject
   │       │
   ▼       └──► Revision / Stop
Code Developer
```

This prevents an autonomous agent from blindly implementing an incorrect architecture.

---

## 5. Code Development

After approval, the **Code Developer** generates the implementation inside an isolated task workspace:

```text
workspaces/<task_id>/
```

The developer is required to produce complete, internally consistent code.

The system avoids assumptions such as:

```text
"some module already exists on the host"
```

Instead, referenced files and entrypoints must exist inside the generated workspace.

---

## 6. Docker Sandbox Testing

Generated code is considered **untrusted**.

The system does not execute it directly on the host.

The **Test Engineer** starts the sandbox image:

```text
ai-eng-sandbox:3.10
```

and executes the test suite inside the isolated container.

Typical command:

```bash
python -m pytest
```

The workspace is mounted into the sandbox at:

```text
/workspace
```

The resulting test information is returned to the LangGraph workflow.

---

# 🔒 Security Architecture

Running LLM-generated code is one of the most important engineering challenges in this project.

The platform therefore creates an explicit security boundary around execution.

### Container Isolation

Generated code executes inside dedicated Docker containers rather than the host worker.

### Non-Root Execution

The sandbox runs under a restricted user:

```text
1001:1001
```

This reduces the impact of malicious or accidental privileged operations.

### Workspace Isolation

Only the current task workspace is mounted:

```text
workspaces/<task_id>
        │
        ▼
/workspace
```

The host filesystem is not exposed as a general-purpose writable volume.

### Command Allowlisting

The sandbox validates executable commands and permits only approved tooling such as:

```text
pytest
python
ruff
mypy
```

The sanitizer rejects dangerous command constructs including:

```text
;
&&
|
>
<
$
`
```

This helps prevent command chaining, redirection, and shell expansion attacks.

### Execution Timeout

Sandbox execution is bounded by a configurable timeout.

If execution exceeds the permitted threshold, the process/container can be terminated.

### Important Security Principle

The sandbox is a **defense-in-depth boundary**, not a claim of perfect isolation.

A production deployment should additionally consider:

- Read-only root filesystem
- Dropped Linux capabilities
- Seccomp/AppArmor profiles
- Network isolation
- CPU/memory/PID limits
- Container runtime hardening
- Dedicated worker infrastructure
- Secret isolation
- Egress restrictions

---

# 🧠 LangGraph Orchestration

The platform uses **LangGraph** as the workflow orchestration layer.

The workflow is represented as a deterministic graph with specialized nodes rather than one large autonomous prompt.

Conceptually:

```text
START
  │
  ▼
Product Analyst
  │
  ▼
Software Architect
  │
  ▼
HITL Approval
  │
  ▼
Code Developer
  │
  ▼
Test Engineer
  │
  ▼
Security Auditor
  │
  ▼
Code Reviewer
  │
  ▼
HITL Release Approval
  │
  ▼
Release Engineer
  │
  ▼
END
```

This architecture provides clear boundaries for:

- State transitions
- Validation
- Human approvals
- Failure handling
- Checkpointing
- Observability
- Recovery

---

# 💾 State Persistence & Crash Recovery

Workflow state is persisted in **PostgreSQL** through LangGraph checkpointing.

This enables the system to retain execution state across worker interruptions.

Conceptually:

```text
LangGraph Node
      │
      ▼
State Update
      │
      ▼
PostgreSQL Checkpoint
      │
      ▼
Next Node
```

If the worker restarts, the workflow can resume from persisted state instead of blindly starting the entire mission again.

This is particularly important for long-running agentic workflows.

---

# 📡 Real-Time Observability

The frontend receives workflow updates through **Server-Sent Events (SSE)**.

The architecture is:

```text
LangGraph
    │
    ▼
Event Bus / Backend
    │
    ▼
SSE Stream
    │
    ▼
Next.js Dashboard
```

The platform is also designed around:

- OpenTelemetry traces
- Prometheus metrics
- Agent execution events
- Workflow state visibility

This allows developers to understand not only the final result, but also what stage the autonomous engineering organization is currently executing.

---

# 🛠️ Technology Stack

| Layer | Technology |
|---|---|
| **Frontend** | Next.js 14, React, TailwindCSS |
| **Real-Time UI** | Server-Sent Events (SSE) |
| **Backend** | FastAPI, Uvicorn |
| **Validation** | Pydantic v2 |
| **Database** | PostgreSQL |
| **ORM / DB Layer** | SQLAlchemy |
| **Agent Orchestration** | LangGraph |
| **LLM Framework** | LangChain |
| **LLM Provider** | Google Gemini Pro |
| **Observability** | OpenTelemetry, Prometheus |
| **Sandboxing** | Docker |
| **Sandbox Image** | Python 3.10 slim-based image |
| **Testing** | pytest |
| **Static Analysis** | Ruff, mypy |
| **Source Control** | Git |

---

# 📁 Project Structure

```text
PROJECT 5 LANGGRAPH/
│
├── backend/
│   │
│   ├── app/
│   │   ├── agents/
│   │   │   └── # Agent roles and system prompts
│   │   │
│   │   ├── api/
│   │   │   └── # FastAPI REST endpoints and SSE streams
│   │   │
│   │   ├── core/
│   │   │   └── # Configuration, database, telemetry
│   │   │
│   │   ├── engine/
│   │   │   └── # LangGraph graph, nodes, and state
│   │   │
│   │   ├── repo_intelligence/
│   │   │   └── # AST parsing, repository indexing, symbol analysis
│   │   │
│   │   ├── sandbox/
│   │   │   └── # Docker manager, command sanitizer, test parser
│   │   │
│   │   └── main.py
│   │
│   └── tests/
│
├── frontend/
│   ├── app/
│   ├── components/
│   ├── hooks/
│   └── package.json
│
├── workspaces/
│   └── <task_id>/
│
├── Dockerfile.sandbox
├── docker-compose.yml
├── .env
├── architecture.md
├── implement.md
└── README.md
```

---

# 🚀 Getting Started

## Prerequisites

Install:

- Python 3.10
- Conda
- Node.js 18+
- npm
- Docker Desktop
- PostgreSQL
- Git

PostgreSQL should be available on:

```text
localhost:5432
```

Create the database:

```text
ai_eng_org
```

---

# ⚙️ Environment Configuration

Create:

```text
backend/.env
```

Example:

```env
ENVIRONMENT=development

DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/ai_eng_org

GEMINI_API_KEY=your_gemini_api_key

WORKSPACE_BASE_PATH=D:/FRAMEWORK PROJECT/PROJECT 5 LANGGRAPH/workspaces

SANDBOX_IMAGE_PYTHON=ai-eng-sandbox:3.10

SANDBOX_TIMEOUT_SECONDS=60
```

Do not commit real API keys or credentials to Git.

---

# 🐳 Build the Sandbox

From the project root:

```powershell
conda activate dev

docker build -f Dockerfile.sandbox -t ai-eng-sandbox:3.10 .
```

Verify:

```powershell
docker images ai-eng-sandbox:3.10
```

---

# ▶️ Run the Backend

Open a PowerShell terminal:

```powershell
cd "D:\FRAMEWORK PROJECT\PROJECT 5 LANGGRAPH\backend"

conda activate dev

uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Backend endpoints:

| Endpoint | Purpose |
|---|---|
| `http://localhost:8000/docs` | Swagger API documentation |
| `http://localhost:8000/health` | Health check |
| `http://localhost:8000/metrics` | Prometheus metrics |

---

# 🖥️ Run the Frontend

Open another PowerShell terminal:

```powershell
cd "D:\FRAMEWORK PROJECT\PROJECT 5 LANGGRAPH\frontend"

npm install

npm run dev
```

Open:

```text
http://localhost:3000
```

---

# 🧪 Full Workflow Test

## Step 1 — Create a Mission

Open:

```text
http://localhost:3000
```

Enter:

```text
Build a thread-safe token blacklist service using FastAPI and Pydantic v2 with full pytest coverage
```

Target repository:

```text
https://github.com/org/repo
```

Target branch:

```text
feature/token-blacklist
```

Dispatch the task.

---

## Step 2 — Architecture Approval

The Product Analyst and Software Architect process the request.

Review the generated architecture.

Expected files may include:

```text
app/main.py
app/service.py
app/schemas.py
app/routes.py
tests/test_blacklist.py
```

Approve **HITL Gate 1**.

---

## Step 3 — Code Generation

The Code Developer generates the implementation into:

```text
workspaces/<task_id>/
```

No generated code should be executed directly on the host.

---

## Step 4 — Automated Testing

The Test Engineer launches:

```text
ai-eng-sandbox:3.10
```

and runs:

```bash
python -m pytest
```

The dashboard displays the test outcome.

---

## Step 5 — Security & Code Review

The Security Auditor checks:

- OWASP Top 10 risks
- Secret leakage
- Unsafe imports
- Dangerous operations
- Security-sensitive patterns

The Code Reviewer evaluates:

- Architecture
- Maintainability
- Typing
- Code organization
- Test coverage
- Engineering quality

Critical/high security findings should prevent release.

---

## Step 6 — Final Human Approval

The workflow reaches:

```text
HITL Gate 2
```

The human reviews the final engineering output.

Only after approval can the Release Engineer proceed.

---

## Step 7 — Release

The Release Engineer:

```text
Creates release branch
        ↓
Commits changes
        ↓
Prepares Pull Request
```

The mission is then considered complete.

---

# 🔍 Manual Debugging

Find the latest workspace:

```powershell
$LATEST_TASK = (
    Get-ChildItem -Directory "workspaces" |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1
).FullName
```

Set the Python path:

```powershell
$env:PYTHONPATH = $LATEST_TASK
```

Run tests manually:

```powershell
pytest "$LATEST_TASK\tests" -v
```

---

# 🩺 Verification Checklist

Before testing the complete platform:

```text
[ ] Python 3.10 installed
[ ] Conda environment activated
[ ] Node.js installed
[ ] PostgreSQL running
[ ] ai_eng_org database created
[ ] Docker Desktop running
[ ] Sandbox image built
[ ] GEMINI_API_KEY configured
[ ] Backend running on port 8000
[ ] Frontend running on port 3000
```

Then verify the full pipeline:

```text
Mission
  ↓
Product Analysis
  ↓
Architecture
  ↓
HITL Gate 1
  ↓
Code Generation
  ↓
Docker Sandbox
  ↓
Automated Tests
  ↓
Security Audit
  ↓
Code Review
  ↓
HITL Gate 2
  ↓
Git Branch
  ↓
Pull Request
```

---

# 🎯 Why This Is Not a Toy AI Project

The goal is not to demonstrate a simple:

```text
Prompt → LLM → Response
```

Instead, the project demonstrates an actual AI engineering system with:

- Multiple specialized agents
- Deterministic orchestration
- Typed workflow state
- Human approval boundaries
- Autonomous code generation
- Untrusted-code sandboxing
- Automated testing
- Security auditing
- Code review
- Persistent checkpoints
- Crash recovery
- Real-time event streaming
- Observability
- Git-based release workflow

The engineering challenge is therefore not merely "calling an LLM."

It is **designing a reliable system around autonomous AI behavior**.

---

# 💼 System Design Interview Talking Points

## 1. Why LangGraph?

A single ReAct-style agent becomes difficult to control as workflow complexity increases.

LangGraph provides explicit nodes and transitions:

```text
Requirements
     ↓
Architecture
     ↓
Approval
     ↓
Implementation
     ↓
Testing
     ↓
Security
     ↓
Review
     ↓
Release
```

Each stage has a clear responsibility and state boundary.

---

## 2. Why Human-in-the-Loop?

Autonomy without control is dangerous in software delivery.

The platform therefore requires human approval before:

```text
Architecture execution
```

and:

```text
Production release
```

This creates a practical balance between automation and engineering governance.

---

## 3. Why Docker Sandboxing?

LLM-generated code must be treated as untrusted.

Executing it directly on the backend host could expose the system to:

- Remote code execution
- Filesystem modification
- Process abuse
- Resource exhaustion
- Data access
- Network abuse

Docker provides an isolation boundary where additional restrictions can be applied.

---

## 4. Why PostgreSQL Checkpointing?

Agentic workflows can be long-running.

Without persistence:

```text
Worker crashes
    ↓
Workflow state lost
    ↓
Entire mission may restart
```

With checkpointing:

```text
Worker crashes
    ↓
PostgreSQL retains state
    ↓
Workflow resumes
```

This also improves auditability and operational debugging.

---

## 5. Why Specialized Agents?

Each agent has a narrow objective.

For example:

```text
Product Analyst
    ≠
Software Architect
    ≠
Code Developer
    ≠
Security Auditor
```

This separation reduces role confusion and makes the workflow easier to validate, debug, and evolve.

---

## 6. How Would You Scale It?

A production deployment could evolve toward:

```text
Load Balancer
      │
      ▼
FastAPI Workers
      │
      ▼
Task Queue
      │
      ▼
LangGraph Workers
      │
      ├── PostgreSQL
      ├── Event Bus
      ├── Sandbox Worker Pool
      └── Git Provider
```

Sandbox execution can be moved to isolated worker infrastructure while the API layer remains horizontally scalable.

---

# 📊 Engineering Principles

The platform follows several core principles:

### Separation of Concerns

Each agent has a specific responsibility.

### Explicit State

Workflow state is represented explicitly rather than hidden inside prompts.

### Zero-Trust Execution

Generated code is treated as untrusted.

### Human Governance

High-impact decisions require human approval.

### Persistent Workflows

Long-running missions survive worker interruptions.

### Observable AI

Agent actions and workflow state should be visible to operators.

### Reproducible Execution

Testing happens inside a known sandbox environment.

---

# 🚧 Future Improvements

Potential production extensions include:

- Kubernetes-based sandbox workers
- Stronger container isolation
- Network-disabled test environments
- Resource quotas and cgroup enforcement
- GitHub/GitLab provider integrations
- Repository-wide semantic indexing
- Automated regression testing
- Dependency vulnerability scanning
- SAST integration
- SBOM generation
- Human review comments inside the dashboard
- Multi-tenant authentication and authorization
- Agent cost tracking
- Model routing and fallback strategies
- Evaluation datasets for agent quality
- Workflow replay and debugging UI
- Distributed event streaming
- Production-grade secrets management

---

# 🏆 Project Outcome

The final system demonstrates how an AI engineering platform can move beyond chatbot-style interactions and operate as a controlled software delivery organization.

```text
                 AUTONOMOUS AI ENGINEERING
                          │
        ┌─────────────────┼─────────────────┐
        │                 │                 │
   Understand         Build             Validate
        │                 │                 │
   Product Analyst    Developer       Test Engineer
   Architect          Workspace       Security Auditor
                                      Code Reviewer
        │                 │                 │
        └─────────────────┼─────────────────┘
                          │
                     Human Approval
                          │
                          ▼
                     Git Pull Request
```

**The central idea:**

> Give AI the ability to perform engineering work, but surround that autonomy with explicit state, isolation, validation, observability, and human control.

---

## 📚 Documentation

Additional project documentation:

- `architecture.md` — System architecture and design decisions
- `implement.md` — Setup, execution, testing, debugging, and interview runbook
- `README.md` — Project overview and complete developer documentation

---

<div align="center">

### 🚀 Autonomous Engineering, With Guardrails.

**Built with LangGraph • FastAPI • Next.js • PostgreSQL • Docker**

</div>
