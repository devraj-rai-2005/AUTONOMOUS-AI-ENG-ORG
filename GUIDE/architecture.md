# Architecture — Autonomous AI Software Engineering Organization

> **Production-grade, stateful, event-driven AI software engineering platform orchestrated by LangGraph.**

## 1. System Overview

The Autonomous AI Software Engineering Organization is a distributed, stateful AI engineering system designed to analyze a software repository, plan and implement changes, validate those changes in an isolated sandbox, perform security and quality review, and prepare a Git pull request.

The system is orchestrated by **LangGraph**. Each graph node represents a specialized engineering discipline, while shared transactional state carries the mission context across the workflow.

### Core Architectural Goals

- Stateful and resumable agent execution
- Specialized AI agents with explicit responsibilities
- Human approval at critical release gates
- Repository-aware implementation planning
- Surgical code modification
- Isolated and resource-limited code execution
- Bounded self-healing and retry behavior
- Role-based tool permissions
- Secret scrubbing and prompt-injection defense
- End-to-end observability and cost tracking

---

# 2. High-Level Architecture

```text
┌──────────────────────────────────────────────────────────────────────┐
│                           USER / CLIENT                              │
│                                                                      │
│  Repository URL + Requirement + Constraints + Acceptance Criteria   │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────────┐
│                         API / COMMAND CENTER                         │
│                                                                      │
│  FastAPI Backend                         Next.js Dashboard            │
│  - Task APIs                             - Live task status           │
│  - Approval APIs                         - SSE execution stream       │
│  - Health endpoints                      - HITL approval UI           │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────────┐
│                         LANGGRAPH ORCHESTRATOR                       │
│                                                                      │
│                    EngineeringOrgState                               │
│                                                                      │
│   Durable checkpoints ─────────────── PostgreSQL                      │
│   Execution / events ──────────────── Redis                          │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │
                 ┌─────────────────┼─────────────────┐
                 │                 │                 │
                 ▼                 ▼                 ▼
       Product / Req.      Repository          Software
         Analyst          Intelligence         Architect
                 │                 │                 │
                 └─────────────────┼─────────────────┘
                                   ▼
                         ┌───────────────────┐
                         │   GATE 1: PLAN    │
                         │ HUMAN APPROVAL    │
                         └─────────┬─────────┘
                                   │ Approved
                                   ▼
                         ┌───────────────────┐
                         │ SOFTWARE          │
                         │ DEVELOPER         │
                         └─────────┬─────────┘
                                   │
                                   ▼
                         ┌───────────────────┐
                         │ DOCKER SANDBOX    │
                         │ TEST / VALIDATION  │
                         └─────────┬─────────┘
                                   │
                    ┌──────────────┴──────────────┐
                    │                             │
              Tests Failed                 Tests Passed
                    │                             │
                    ▼                             ▼
          ┌───────────────────┐          ┌───────────────────┐
          │ REPAIR / DEBUG    │          │ SECURITY AUDITOR  │
          │ ENGINEER          │          └─────────┬─────────┘
          └─────────┬─────────┘                    │
                    │                              ▼
                    │                    ┌───────────────────┐
                    │                    │ CODE REVIEWER     │
                    │                    └─────────┬─────────┘
                    │                              │
                    └──────► Re-run Tests           ▼
                                           ┌───────────────────┐
                                           │ GATE 2: RELEASE   │
                                           │ HUMAN APPROVAL    │
                                           └─────────┬─────────┘
                                                     │ Approved
                                                     ▼
                                           ┌───────────────────┐
                                           │ RELEASE ENGINEER  │
                                           │ Branch / Commit / │
                                           │ Pull Request Prep │
                                           └─────────┬─────────┘
                                                     │
                                                     ▼
                                           ┌───────────────────┐
                                           │     COMPLETE      │
                                           └───────────────────┘
```

---

# 3. End-to-End Execution Flow

## Phase 1 — Request Intake

The user submits:

- Repository URL
- Natural-language engineering requirement
- Technical constraints
- Acceptance criteria
- Target branch

The backend creates a task and initializes the LangGraph execution thread.

---

## Phase 2 — Product / Requirements Analysis

### Agent

**Product Analyst**

### Responsibility

Transforms the raw request into structured engineering requirements and acceptance criteria.

### Permissions

| Tool | Access |
|---|---|
| `read_file` | ✅ |
| `list_directory` | ✅ |
| Write tools | ❌ |
| Git mutation tools | ❌ |

---

## Phase 3 — Repository Intelligence

The repository is analyzed without executing untrusted source code on the host.

### Components

#### AST Analysis

Python's native `ast` module extracts structural information such as:

- Classes
- Functions
- Method signatures
- Line ranges
- Imports

#### Dependency DAG

The repository intelligence layer tracks:

- `forward_dependencies`
- `reverse_dependencies`

This allows the architect to understand the potential blast radius of a change.

#### Hybrid Retrieval

BM25 lexical retrieval searches repository tokens using camelCase and snake_case tokenization.

This provides reliable exact-symbol retrieval and reduces hallucinated file or symbol references.

#### Context Builder

Context is bounded to approximately **6,000–8,000 tokens**.

- Targeted files receive full source context.
- Adjacent dependencies receive compressed structural signatures.

---

# 4. Software Architect

The Software Architect converts requirements and repository intelligence into a surgical implementation plan.

### Responsibilities

- Identify affected files
- Trace dependencies
- Estimate blast radius
- Define implementation steps
- Produce a structured implementation plan

### Permissions

| Tool | Access |
|---|---|
| `read_file` | ✅ |
| `list_directory` | ✅ |
| `git_status` | ✅ |
| File write tools | ❌ |
| Commit / push | ❌ |

---

# 5. Human-in-the-Loop — Gate 1

Before implementation begins, the workflow pauses at:

```text
wait_plan_approval
```

LangGraph's native:

```text
interrupt(...)
```

mechanism pauses execution.

The user reviews the proposed architecture and implementation plan.

### Outcomes

```text
                    Plan Approval
                         │
              ┌──────────┴──────────┐
              │                     │
           Approved              Rejected
              │                     │
              ▼                     ▼
          Developer             Feedback /
          Execution              Re-plan
```

Execution can later resume through LangGraph's `Command(resume=...)` semantics without rerunning completed nodes.

---

# 6. Software Developer

The Software Developer applies the approved implementation plan.

### Responsibilities

- Read relevant source
- Modify only required files
- Apply surgical patches
- Inspect resulting Git diff
- Avoid unrelated changes

### Permissions

| Tool | Access |
|---|---|
| `read_file` | ✅ |
| `write_file` | ✅ |
| `apply_patch` | ✅ |
| `git_diff` | ✅ |
| Git commit | ❌ |
| Git push | ❌ |

This separation prevents implementation agents from directly controlling release operations.

---

# 7. Sandboxed Test Execution

All repository tests execute inside an isolated Docker sandbox.

```text
┌─────────────────────────────────────────────────────────────┐
│                    MAIN BACKEND SERVICE                     │
└──────────────────────────────┬──────────────────────────────┘
                               │
                         Docker SDK /
                         subprocess
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                sandbox_<task_id>                            │
│                                                             │
│  User:              1001:1001 (non-root)                   │
│  Capabilities:      ALL dropped                            │
│  Security:          no-new-privileges:true                 │
│  Memory:            2 GB                                   │
│  Swap:              2 GB                                   │
│  CPU:               200000 nano CPUs                       │
│  Processes:         128 maximum                            │
│  Network:           none                                   │
│  Workspace:         Dedicated ephemeral host directory     │
└─────────────────────────────────────────────────────────────┘
```

### Security Boundaries

#### Non-root Execution

The container does not run as root.

#### Capability Dropping

All Linux capabilities are dropped.

```text
cap_drop=["ALL"]
```

#### Privilege Escalation Prevention

```text
no-new-privileges:true
```

#### Resource Limits

Hard limits protect the host against resource exhaustion:

- 2 GB memory
- 2 GB swap
- CPU quota
- 128 process limit

#### Network Isolation

```text
network_mode="none"
```

The test environment has no external network access.

---

# 8. Tool Security

All engineering file tools inherit from `BaseEngineeringTool`.

## Path Traversal Protection

Every requested path is validated through:

```text
context.resolve_safe_path()
```

The system rejects:

- `../` traversal
- Absolute-path escapes
- Symlink escapes

Violations raise:

```text
WorkspaceSecurityError
```

## Command Allowlist

Only explicitly approved binaries are available:

```text
pytest
ruff
mypy
git
```

Shell metacharacters are rejected, including:

```text
;
&&
|
>
$()
backticks
```

Violations raise:

```text
SandboxSecurityViolation
```

---

# 9. Test Result Routing

After sandbox execution, LangGraph routes the workflow according to the test result.

```text
                 ┌─────────────────┐
                 │   Test Runner   │
                 └────────┬────────┘
                          │
                ┌─────────┴─────────┐
                │                   │
              FAILED              PASSED
                │                   │
                ▼                   ▼
       ┌────────────────┐   ┌─────────────────┐
       │ Repair / Debug │   │ Security Auditor│
       └───────┬────────┘   └─────────────────┘
               │
               ▼
          Re-run Tests
```

## Self-Healing Boundary

Repair attempts are strictly bounded.

Default:

```text
max_retries = 3
```

When the retry budget is exhausted:

```text
abort_failure
```

is triggered.

This prevents infinite autonomous repair loops.

---

# 10. Repair / Debug Engineer

The Repair Engineer performs root-cause analysis when tests fail.

### Responsibilities

- Inspect failure output
- Identify root cause
- Apply a surgical fix
- Trigger another sandbox test run

### Loop

```text
Test Failure
     │
     ▼
Root-Cause Analysis
     │
     ▼
Surgical Patch
     │
     ▼
Sandbox Test
     │
     ├── PASS ───────► Security Audit
     │
     └── FAIL ───────► Retry Budget Check
                              │
                    ┌─────────┴─────────┐
                    │                   │
                 Retries Left       Budget Exhausted
                    │                   │
                    ▼                   ▼
               Repair Again        abort_failure
```

---

# 11. Security Auditor

Once tests pass, the Security Auditor performs security validation.

### Responsibilities

- OWASP-oriented security checks
- Secret detection
- Repository safety review
- Validation of potentially dangerous changes

Repository content is treated as untrusted input throughout the system.

---

# 12. Code Reviewer

The Code Reviewer performs final engineering-quality validation.

### Review Dimensions

- Code quality
- Correctness
- Scope of changes
- Blast radius
- Unnecessary modifications
- Overall implementation quality

The reviewer produces a structured result rather than relying on brittle markdown or manually parsed JSON.

---

# 13. Human-in-the-Loop — Gate 2

After security and code review, the workflow pauses again for final release approval.

```text
Security Audit
      │
      ▼
Code Review
      │
      ▼
┌─────────────────────────┐
│ Final Release Approval  │
└────────────┬────────────┘
             │
      ┌──────┴──────┐
      │             │
   Approved      Rejected
      │             │
      ▼             ▼
Release Engineer   Stop /
                   Feedback
```

The approval is resumable through LangGraph's interrupt/resume mechanism.

---

# 14. Release Engineer

The Release Engineer handles Git release operations.

### Responsibilities

- Create branch
- Prepare final Git state
- Commit approved changes
- Prepare pull-request workflow

### Permissions

| Tool | Access |
|---|---|
| `git_create_branch` | ✅ |
| `git_commit` | ✅ |
| Direct file writes | ❌ |

This enforces a clear separation between code modification and release authority.

---

# 15. Agent RBAC Matrix

| Agent | Read | Discover | Write | Patch | Git Status | Commit |
|---|---:|---:|---:|---:|---:|---:|
| Product Analyst | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| Software Architect | ✅ | ✅ | ❌ | ❌ | ✅ | ❌ |
| Software Developer | ✅ | — | ✅ | ✅ | — | ❌ |
| Repair Engineer | ✅ | — | Controlled | ✅ | — | ❌ |
| Security Auditor | ✅ | ✅ | ❌ | ❌ | — | ❌ |
| Code Reviewer | ✅ | ✅ | ❌ | ❌ | — | ❌ |
| Release Engineer | — | — | ❌ | ❌ | — | ✅ |

The architecture intentionally prevents any single agent from having unrestricted access to the entire engineering lifecycle.

---

# 16. State Architecture

The graph uses a typed shared state:

```text
EngineeringOrgState
```

State is isolated and updated through explicit reducers such as:

```text
merge_lists
merge_dicts
```

This prevents accidental state clobbering between graph nodes.

## Durable State

PostgreSQL-backed checkpointing uses:

```text
AsyncPostgresSaver
```

This allows execution threads to survive:

- Process termination
- Crash loops
- Long pauses
- Human approval delays

---

# 17. Data & Infrastructure Layer

```text
                         ┌───────────────────┐
                         │   FastAPI API     │
                         └─────────┬─────────┘
                                   │
                                   ▼
                         ┌───────────────────┐
                         │    LangGraph      │
                         │   State Machine   │
                         └───────┬─────┬─────┘
                                 │     │
                    ┌────────────┘     └─────────────┐
                    ▼                                ▼
          ┌──────────────────┐              ┌──────────────────┐
          │ PostgreSQL 16+   │              │ Redis 7+         │
          │                  │              │                  │
          │ Checkpoints      │              │ Events /         │
          │ Relational data  │              │ Persistence      │
          └──────────────────┘              └──────────────────┘

                                 │
                                 ▼
                         ┌───────────────────┐
                         │ Docker Sandbox    │
                         │ Isolated Testing   │
                         └───────────────────┘
```

---

# 18. Database & Persistence

## PostgreSQL

Used for durable state and relational persistence.

Configured with:

- PostgreSQL 16+
- Connection pooling
- Maximum 20 connections
- LangGraph checkpoint tables
- Alembic migrations

Relational cascade rules are validated across:

```text
Project → Task → WorkflowRun
```

## Redis

Configured with:

- Redis 7+
- Password authentication
- AOF persistence

---

# 19. Security Architecture

Security is implemented as defense-in-depth rather than a single control.

```text
                    Untrusted Repository
                            │
                            ▼
                 ┌─────────────────────┐
                 │ Input Normalization  │
                 │ Unicode NFKC         │
                 │ Zero-width stripping │
                 └──────────┬──────────┘
                            ▼
                 ┌─────────────────────┐
                 │ Untrusted Content   │
                 │ Isolation Tags      │
                 └──────────┬──────────┘
                            ▼
                 ┌─────────────────────┐
                 │ RBAC Tool Boundary  │
                 └──────────┬──────────┘
                            ▼
                 ┌─────────────────────┐
                 │ Safe Path Resolver  │
                 └──────────┬──────────┘
                            ▼
                 ┌─────────────────────┐
                 │ Command Allowlist   │
                 └──────────┬──────────┘
                            ▼
                 ┌─────────────────────┐
                 │ Docker Isolation    │
                 │ No Network          │
                 │ Non-root            │
                 │ Resource Limits     │
                 └──────────┬──────────┘
                            ▼
                 ┌─────────────────────┐
                 │ Secret Scrubbing    │
                 └─────────────────────┘
```

## Prompt Injection Defense

Repository code is wrapped using explicit:

```text
<untrusted_file_content>
```

boundaries.

Unicode NFKC normalization is applied and zero-width characters are stripped.

## Secret Scrubbing

Sensitive values are scrubbed from:

- SSE streams
- Error logs
- Database snapshots
- Audit records

Patterns include API-token formats such as:

```text
ghp_*
sk-*
Bearer ey*
```

and database passwords.

---

# 20. Observability

The platform uses **OpenTelemetry** and **Prometheus**.

## OpenTelemetry

Tracing captures:

- End-to-end workflow spans
- Graph transitions
- Agent/node execution

## Prometheus

Metrics capture:

- Token consumption
- Monetary cost
- Repair attempts
- Sandbox runtime
- System execution metrics

The architecture therefore provides visibility into both reliability and AI operating cost.

---

# 21. Structured Agent Contracts

Agents use validated Pydantic schemas through LangChain structured output:

```text
.with_structured_output(...)
```

This provides deterministic interfaces between specialized agents and avoids fragile:

- Markdown parsing
- Regex extraction
- Hand-written JSON parsing

---

# 22. Frontend Architecture

The command center is implemented with a standalone **Next.js 14** distribution.

### Responsibilities

- Display live task execution
- Consume SSE events
- Show workflow state
- Display HITL approval requests
- Resume paused LangGraph threads

The frontend runs as a non-root deployment.

### SSE Reliability

The SSE event hook reconnects after network interruptions, allowing the dashboard to continue monitoring long-running workflows.

---

# 23. API Surface

Representative production endpoints:

```text
GET  /healthz

POST /api/v1/tasks

GET  /api/v1/tasks/{task_id}/stream

POST /api/v1/tasks/{task_id}/approval

GET  /tasks/{task_id}
```

### Task Creation

```json
{
  "repo_url": "https://github.com/octocat/Hello-World.git",
  "user_request": "Add a pytest test suite verifying string reversal and update the README.",
  "technical_constraints": [
    "Use pytest",
    "Maintain Python 3.11 compatibility"
  ],
  "acceptance_criteria": [
    "All tests pass in the sandbox environment"
  ],
  "target_branch": "master"
}
```

---

# 24. Production Deployment Topology

```text
                         ┌─────────────────┐
                         │     Client      │
                         └────────┬────────┘
                                  │
                                  ▼
                     ┌────────────────────────┐
                     │ Next.js 14 Command     │
                     │ Center                 │
                     └───────────┬────────────┘
                                 │ SSE / HTTP
                                 ▼
                     ┌────────────────────────┐
                     │ FastAPI Backend        │
                     └───────────┬────────────┘
                                 │
                         ┌───────▼────────┐
                         │   LangGraph    │
                         │  Orchestrator  │
                         └───┬────────┬───┘
                             │        │
                ┌────────────┘        └─────────────┐
                ▼                                    ▼
       ┌─────────────────┐                  ┌─────────────────┐
       │ PostgreSQL 16+  │                  │ Redis 7+        │
       └─────────────────┘                  └─────────────────┘

                             │
                             ▼
                    ┌───────────────────┐
                    │ Docker Sandbox    │
                    │ Per Task          │
                    └───────────────────┘
```

---

# 25. Production Readiness Checklist

## Infrastructure

- [x] PostgreSQL 16+ configured
- [x] Connection pooling configured with maximum 20 connections
- [x] Redis 7+ secured with password authentication
- [x] Redis AOF persistence enabled
- [x] Docker daemon accessible
- [x] Dedicated ephemeral workspace initialized at `/tmp/ai_eng_workspaces`

## Database & State

- [x] Alembic migrations applied to HEAD
- [x] LangGraph checkpoint tables initialized
- [x] Project → Task → WorkflowRun cascade rules validated

## Sandbox Security

- [x] Docker network mode set to `none`
- [x] All container capabilities dropped
- [x] 2 GB memory limit enforced
- [x] 128 PID limit enforced
- [x] Ephemeral workspace cleanup verified

## Secrets & Identity

- [x] GitHub access token injected without disk persistence
- [x] Model API keys supplied through environment variables
- [x] Secret scrubber verified across logs, SSE, and audit records

## Observability

- [x] OpenTelemetry root and child spans configured
- [x] Prometheus `/metrics` endpoint available
- [x] Token accounting verified
- [x] USD cost calculation verified

## Frontend

- [x] Next.js 14 standalone deployment
- [x] Non-root frontend user
- [x] SSE reconnection support
- [x] HITL modal resumes paused graph threads

---

# 26. Production Smoke Test

## 26.1 Start the Production Stack

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

Check service health:

```bash
docker compose -f docker-compose.prod.yml ps
```

---

## 26.2 Verify Health Probes

```bash
curl -f http://localhost:8000/healthz
curl -f http://localhost:3000
```

Expected result:

```text
HTTP 200
```

from both endpoints.

---

## 26.3 Trigger an Autonomous Mission

```bash
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "repo_url": "https://github.com/octocat/Hello-World.git",
    "user_request": "Add a pytest test suite verifying string reversal and update the README.",
    "technical_constraints": [
      "Use pytest",
      "Maintain Python 3.11 compatibility"
    ],
    "acceptance_criteria": [
      "All tests pass in the sandbox environment"
    ],
    "target_branch": "master"
  }'
```

---

## 26.4 Stream Execution

Use the returned task ID:

```bash
curl -N http://localhost:8000/api/v1/tasks/<TASK_ID>/stream
```

Or monitor the task from:

```text
http://localhost:3000/tasks/<TASK_ID>
```

---

## 26.5 Approve the Architecture Plan

When execution pauses at:

```text
wait_plan_approval
```

submit:

```bash
curl -X POST http://localhost:8000/api/v1/tasks/<TASK_ID>/approval \
  -H "Content-Type: application/json" \
  -d '{
    "decision": "approved",
    "feedback": "Architecture plan approved. Proceed with implementation."
  }'
```

The workflow then proceeds through:

```text
Developer
    ↓
Sandbox Tests
    ↓
Repair Loop (if required)
    ↓
Security Audit
    ↓
Code Review
    ↓
Final Release Approval
    ↓
Release Engineer
    ↓
Complete
```

---

# 27. Reliability Model

The architecture combines several independent reliability mechanisms.

```text
Reliability
│
├── Durable PostgreSQL Checkpoints
│
├── LangGraph Resume Semantics
│
├── Explicit Typed State
│
├── Bounded Retry Loop
│
├── Human Approval Gates
│
├── Sandboxed Execution
│
├── RBAC Tool Restrictions
│
└── Observability / Telemetry
```

The system therefore does not rely on an agent simply "doing the right thing." Safety and correctness are enforced through workflow boundaries, state management, permissions, execution isolation, and approval gates.

---

# 28. Architectural Principles

### 1. Least Privilege

Every agent receives only the tools required for its role.

### 2. Untrusted-by-Default

Repository content is treated as untrusted input.

### 3. Human Control at Critical Boundaries

Architecture and release decisions require explicit human approval.

### 4. Fail Closed

Retry budgets, command allowlists, path validation, and sandbox restrictions prevent uncontrolled execution.

### 5. Deterministic Interfaces

Structured schemas are preferred over free-form agent-to-agent communication.

### 6. Isolation

Untrusted code execution is isolated from the main backend through Docker.

### 7. Resumability

Long-running workflows can survive interruptions and human approval delays.

### 8. Observable by Default

Workflow execution, token usage, cost, repair attempts, and sandbox runtime are observable.

---

# 29. Final Architecture Summary

The platform is a **stateful, event-driven distributed AI engineering system** built around LangGraph.

Its execution pipeline is:

```text
User Request
     ↓
Requirements Analysis
     ↓
Repository Intelligence
     ↓
Architecture Plan
     ↓
[ HUMAN APPROVAL ]
     ↓
Implementation
     ↓
Sandboxed Testing
     ↓
 ┌───┴────┐
 │        │
FAIL     PASS
 │        │
 ▼        ▼
Repair   Security
 │        │
 └─►Test  ▼
       Code Review
           ↓
    [ HUMAN APPROVAL ]
           ↓
    Release Engineering
           ↓
        Complete
```

The resulting architecture provides specialized agent boundaries, durable state, human oversight, isolated execution, bounded self-healing, security controls, and production observability.

**System Status: Certified for Production**
