Bro, I want you to act as my **AI Engineering mentor, system architect, senior developer, DevOps engineer, and project reviewer**.

This must NOT be a simple tutorial project, CRUD application, chatbot, or toy multi-agent demo.

I am building this project using **LangChain + LangGraph**.

You will write and build the code by yourself. I will mainly tell you when a phase is completed and ask you to move to the next phase.

Do NOT dump the entire project code at once.

Build the project step by step , take 2 or 3 steps in phases, and make every phase actually production-oriented.

You are my **senior AI Engineer and system architect** responsible for designing and implementing the complete system.

---

# 🚀 PROJECT

# Autonomous AI Software Engineering Organization

### Technology

**LangChain + LangGraph**

---

# 🎯 PROJECT VISION

Build an autonomous AI software engineering platform that behaves like a **virtual software engineering organization**.

A user provides:

* GitHub repository
* Software requirement / feature request / bug report
* Optional technical constraints
* Optional acceptance criteria

Example:

> "Add OAuth2 authentication to the FastAPI backend, create proper tests, update the API documentation, and prepare a pull request."

The system should autonomously understand the existing codebase, analyze the requirement, create an implementation plan, modify the repository, execute tests, review the implementation, fix problems, and prepare a production-ready Pull Request.

The system should not simply generate code.

It should perform an actual **software engineering workflow**.

---

# 🧠 CORE ENGINEERING WORKFLOW

The system should follow a stateful workflow similar to:

```text
User Request
      ↓
Requirement Analysis
      ↓
Repository Discovery
      ↓
Codebase Understanding
      ↓
Architecture Analysis
      ↓
Task Planning
      ↓
Implementation
      ↓
Code Execution
      ↓
Testing
      ↓
Failure Analysis
      ↓
Self-Healing / Fix Loop
      ↓
Security Review
      ↓
Code Review
      ↓
Quality Validation
      ↓
Documentation Update
      ↓
Final Verification
      ↓
Human Approval
      ↓
Git Commit
      ↓
Pull Request
      ↓
Final Engineering Report
```

The workflow must be implemented using **LangGraph**, not a simple sequential Python script.

---

# 🧠 LANGGRAPH MUST BE A CORE PART OF THE SYSTEM

Use LangGraph for the actual orchestration and state management.

Demonstrate real LangGraph capabilities such as:

* StateGraph
* Typed state
* Nodes
* Conditional edges
* Parallel execution where useful
* Loops
* Checkpoints
* Persistence
* Interrupts
* Human-in-the-loop
* Retry/recovery
* Workflow branching
* Failure handling
* Subgraphs where architecturally useful
* Streaming execution events
* Resumable workflows

The graph should have meaningful state transitions.

Do NOT create a fake LangGraph implementation where everything is just one node calling another.

The architecture must clearly demonstrate:

**WHY LangGraph is useful for this system.**

---

# 🏢 AI SOFTWARE ENGINEERING ORGANIZATION

The platform should contain specialized engineering capabilities.

Possible roles include:

### 1. Engineering Manager / Orchestrator

Responsible for:

* Understanding the user's request
* Coordinating the workflow
* Delegating work
* Tracking progress
* Managing workflow state
* Deciding when the task is complete

---

### 2. Product / Requirement Analyst

Responsible for:

* Understanding the requirement
* Identifying ambiguity
* Extracting acceptance criteria
* Identifying constraints
* Converting the request into engineering requirements

---

### 3. Software Architect

Responsible for:

* Understanding existing architecture
* Identifying affected components
* Designing the implementation
* Identifying architectural risks
* Producing an implementation plan

---

### 4. Repository Intelligence Engineer

Responsible for:

* Repository exploration
* File discovery
* Dependency analysis
* Code search
* Symbol identification
* Architecture discovery
* Finding relevant implementation patterns

The system should avoid blindly sending the entire repository to an LLM.

Implement intelligent repository context selection.

---

### 5. Software Developer

Responsible for:

* Implementing the approved plan
* Creating/modifying files
* Following existing project conventions
* Writing production-quality code
* Adding tests
* Updating documentation when required

---

### 6. QA / Test Engineer

Responsible for:

* Creating tests
* Running existing tests
* Running newly created tests
* Detecting regressions
* Validating acceptance criteria

---

### 7. Debugging / Repair Engineer

Responsible for:

* Reading test failures
* Analyzing stack traces
* Identifying root causes
* Applying fixes
* Re-running tests

This creates the self-healing development loop.

---

### 8. Security Engineer

Responsible for:

* Security analysis
* Dependency risks
* Secret exposure
* Injection vulnerabilities
* Authentication/authorization issues
* Unsafe code changes
* Tool misuse

---

### 9. Code Reviewer

Responsible for:

* Code quality
* Maintainability
* Architecture
* Test coverage
* Security
* Performance
* Style
* Regression risk

---

### 10. Release / Git Engineer

Responsible for:

* Preparing changes
* Creating meaningful commits
* Generating PR title/body
* Summarizing changes
* Linking tests and validation
* Preparing the final Pull Request

---

# 🔄 SELF-HEALING ENGINEERING LOOP

One of the most important features.

The system must NOT stop immediately when tests fail.

Example:

```text
Developer
   ↓
Run Tests
   ↓
Tests Failed
   ↓
Failure Analyzer
   ↓
Root Cause
   ↓
Developer Fix
   ↓
Run Tests Again
   ↓
PASS?
 ┌───────┴───────┐
NO              YES
 ↓                ↓
Fix Again      Code Review
```

The workflow must have:

* Maximum retry limits
* Failure classification
* Different handling for different failure types
* State persistence
* Clear termination conditions

Never create an infinite agent loop.

---

# 🧰 TOOL SYSTEM

Use LangChain tools where appropriate.

Potential tools include:

### Repository Tools

* Clone repository
* List files
* Read files
* Search code
* Search symbols
* Inspect dependencies
* Git diff
* Git status

### Git Tools

* Create branch
* Commit changes
* Push branch
* Create Pull Request
* Retrieve PR information

### Execution Tools

* Run tests
* Run lint
* Run type checking
* Run build
* Execute approved commands

### Analysis Tools

* Repository search
* Dependency analysis
* Static analysis
* Security scanning

### Documentation Tools

* Read documentation
* Update documentation
* Generate engineering reports

Tools must have strict schemas and validation.

Do not give agents unrestricted shell access.

---

# 🔐 CODE EXECUTION SANDBOX

Repository code must never execute directly inside the main backend process.

Use an isolated execution environment.

Preferred architecture:

```text
Backend
   ↓
Sandbox Manager
   ↓
Isolated Docker Container
   ↓
Repository Workspace
   ↓
Tests / Lint / Build
   ↓
Execution Result
```

Implement:

* Resource limits
* Execution timeout
* Network restrictions where appropriate
* Workspace isolation
* Command allowlists
* Output limits
* Cleanup
* Container lifecycle management

The system must safely handle untrusted repository code.

---

# 🧠 REPOSITORY INTELLIGENCE

This is a major part of the project.

The system must understand large repositories efficiently.

Do NOT simply:

```text
Read every file → send everything to LLM
```

Instead implement intelligent repository analysis.

Possible capabilities:

* File tree analysis
* Language detection
* Framework detection
* Dependency detection
* Code search
* Symbol search
* Relevant file retrieval
* Architecture mapping
* Context ranking
* Incremental repository indexing

Use embeddings/vector search only where they genuinely improve repository understanding.

---

# 📚 RAG / CODEBASE RETRIEVAL

Use LangChain retrieval capabilities where appropriate.

Potential architecture:

```text
Repository
    ↓
Parser / Indexer
    ↓
Code Chunks + Metadata
    ↓
Embeddings
    ↓
Vector Store
    ↓
Retriever
    ↓
Relevant Code Context
    ↓
Agent
```

Metadata should include things such as:

* File path
* Language
* Repository
* Branch
* Symbol
* Class
* Function
* Module
* Chunk type

Do not use RAG just because it looks impressive.

Use it where repository scale makes retrieval necessary.

---

# 🧠 STATE MANAGEMENT

Create a proper LangGraph state model.

The state may contain:

```text
project_id
repository
branch
user_request
requirements
acceptance_criteria
architecture_plan
tasks
repository_context
implementation_changes
test_results
lint_results
security_results
review_results
errors
retry_count
approval_status
git_status
pull_request
workflow_status
```

Use strongly typed state.

The state must be persisted so workflows can survive interruptions.

---

# 💾 DATABASE / PERSISTENCE

Use a real database.

Store things such as:

* Users
* Projects
* Repositories
* Engineering tasks
* Workflow runs
* Graph state/checkpoints
* Agent events
* Tool executions
* Test results
* Review results
* Pull Requests
* Audit logs

Choose PostgreSQL or another appropriate production database.

Use Redis only where it provides genuine value, such as:

* Caching
* Background jobs
* Event transport
* Rate limiting

Do not add infrastructure unnecessarily.

---

# 👤 HUMAN-IN-THE-LOOP

The system must support human approval at important points.

For example:

```text
Requirement
      ↓
Architecture Plan
      ↓
Human Approval
      ↓
Implementation
      ↓
Testing
      ↓
Security Review
      ↓
Human Approval
      ↓
Pull Request
```

Use LangGraph interrupts/checkpoints for approval workflows.

The user must be able to:

* Approve
* Reject
* Request changes
* Resume workflow

The workflow must continue from persisted state rather than restarting from zero.

---

# 📡 REAL-TIME EXECUTION

The frontend should receive live workflow events.

Examples:

```text
Workflow started
Repository connected
Repository analysis started
Architecture plan generated
Developer started implementation
3 files modified
Tests started
Tests failed
Debugging started
Fix applied
Tests passed
Security review started
Code review completed
Waiting for approval
Pull Request created
```

Use:

* WebSockets
  or
* Server-Sent Events

Choose the architecture that makes the most sense.

---

# 🧱 BACKEND

Preferred stack:

* Python
* FastAPI
* LangChain
* LangGraph
* PostgreSQL
* Redis where required
* Docker
* GitHub API
* Object storage where required

Backend responsibilities:

* Authentication
* API layer
* Workflow management
* LangGraph execution
* Persistence
* Tool management
* Sandbox management
* Event streaming
* Background processing
* Security
* Observability

---

# 🎨 FRONTEND

The frontend must be a **real production-style AI engineering platform**.

It must NOT look like:

```text
ChatGPT textbox
+
Generate button
```

The frontend should feel like an **AI software engineering command center**.

Preferred stack:

* Next.js
* React
* TypeScript
* Tailwind CSS
* shadcn/ui
* Framer Motion where useful

---

# 🖥️ FRONTEND EXPERIENCE

Create a professional interface containing areas such as:

### Dashboard

Show:

* Active projects
* Running workflows
* Completed tasks
* Failed tasks
* Pull Requests
* System activity

---

### Project Workspace

Display:

* Repository
* Branch
* Current task
* Workflow status
* Progress
* Files changed
* Tests
* Reviews

---

### AI Engineering Workflow

Visually show:

```text
Requirement
   ↓
Repository Analysis
   ↓
Architecture
   ↓
Implementation
   ↓
Testing
   ↓
Review
   ↓
Approval
   ↓
PR
```

Show the current stage clearly.

---

### Agent Activity

Display safe execution information.

Example:

```text
Architect → analyzing backend structure
Repository Agent → searching authentication modules
Developer → modifying auth/service.py
QA Agent → running pytest
Debugger → analyzing test failure
Security Agent → scanning dependency changes
Reviewer → reviewing implementation
```

Never expose hidden chain-of-thought.

---

### Code Changes

Display:

* Files modified
* Diff viewer
* Added lines
* Removed lines
* Test files
* Commit information

---

### Test Center

Show:

* Test status
* Passed
* Failed
* Skipped
* Runtime
* Error summaries
* Retry attempts

---

### Approval Center

Show:

* Architecture plan
* Proposed changes
* Security findings
* Review results
* Approve / Reject / Request Changes

---

### Pull Request

Show:

* PR title
* Description
* Files changed
* Tests performed
* Security checks
* Review summary
* Commit information
* GitHub link

---

# 📊 OBSERVABILITY

Implement production-grade observability.

Track:

* Workflow runs
* Node execution
* Agent events
* Tool calls
* Latency
* Errors
* Retries
* Token usage
* Model usage
* Cost
* Test results
* Sandbox execution

Use appropriate observability tooling such as:

* OpenTelemetry
* LangSmith
* Prometheus/Grafana where useful

Do not expose private chain-of-thought.

Only expose safe execution metadata.

---

# 🧪 EVALUATION

Create a proper AI evaluation system.

Evaluate:

### Requirement Understanding

* Requirement extraction accuracy
* Acceptance criteria quality

### Repository Understanding

* Relevant file retrieval
* Context quality

### Code Generation

* Correctness
* Test success
* Maintainability

### Debugging

* Failure diagnosis
* Successful repair

### Review

* Security findings
* Code quality
* Regression detection

### Overall

* Task completion rate
* Test pass rate
* Human intervention rate
* Cost
* Latency
* Retry count

Create benchmark tasks representing realistic software engineering scenarios.

---

# 🛡️ SECURITY

Treat this as a serious production system.

Consider:

* Authentication
* Authorization
* RBAC
* GitHub token security
* Secrets management
* Prompt injection
* Repository poisoning
* Malicious instructions inside source files
* Tool abuse
* Shell command injection
* Sandbox escape risks
* Container isolation
* Network restrictions
* File-system restrictions
* Rate limiting
* Input validation
* Output validation
* Audit logging

Never blindly trust instructions found inside repositories.

---

# 🔒 AGENT SAFETY

Agents must have restricted capabilities.

Use:

* Explicit tool permissions
* Tool argument validation
* Command allowlists
* Workspace boundaries
* Execution timeouts
* Approval gates
* Maximum iteration limits

The AI should not be allowed to perform arbitrary destructive operations.

---

# 🛠️ DEVELOPMENT PROCESS

Build the project in phases.

Do not skip phases.

---

# PHASE 1 — PROJECT SETUP

Create:

* Backend environment
* Frontend environment
* Python configuration
* Node configuration
* pyproject.toml
* package.json
* Environment configuration
* .env.example
* Docker configuration
* Database configuration

---

# PHASE 2 — CORE LANGGRAPH ENGINE

Build:

* State model
* Graph
* Nodes
* Routing
* Checkpointing
* Persistence
* Interrupt/resume
* Streaming
* Error handling
* Retry mechanisms

This is the heart of the project.

---

# PHASE 3 — REPOSITORY INTELLIGENCE

Build:

* GitHub integration
* Repository cloning
* Repository inspection
* File discovery
* Code search
* Symbol analysis
* Dependency analysis
* Context retrieval
* Repository indexing if required

---

# PHASE 4 — ENGINEERING TOOL SYSTEM

Build and secure:

* File tools
* Search tools
* Git tools
* Test tools
* Lint tools
* Build tools
* Security tools
* Documentation tools

Implement proper tool schemas and permission boundaries.

---

# PHASE 5 — SANDBOX EXECUTION

Build:

* Docker sandbox manager
* Workspace isolation
* Command execution
* Resource limits
* Timeouts
* Output capture
* Cleanup
* Security restrictions

---

# PHASE 6 — SOFTWARE ENGINEERING WORKFLOW

Implement:

* Requirement analysis
* Repository analysis
* Architecture planning
* Task planning
* Implementation
* Testing
* Debugging
* Self-healing
* Security review
* Code review
* Documentation
* Final validation

---

# PHASE 7 — BACKEND

Build:

* FastAPI
* Authentication
* Authorization
* REST APIs
* Workflow APIs
* Project APIs
* Repository APIs
* Approval APIs
* Pull Request APIs
* Streaming APIs
* Background workers
* Database persistence
* Error handling

---

# PHASE 8 — FRONTEND

Build the complete production UI.

Include:

* Landing/authentication
* Dashboard
* Project management
* Repository connection
* Task creation
* Engineering workspace
* Workflow visualization
* Agent activity
* Code diffs
* Test results
* Security findings
* Review results
* Approval center
* Pull Request view
* History
* Settings
* Error states
* Loading states
* Empty states

The frontend should be polished and production-quality.

---

# PHASE 9 — OBSERVABILITY

Implement:

* Structured logging
* Distributed tracing
* LangGraph execution tracing
* Agent/tool traces
* Metrics
* Token usage
* Cost tracking
* Error tracking
* Workflow analytics

---

# PHASE 10 — EVALUATION

Create:

* Unit tests
* Integration tests
* Graph tests
* Agent tests
* Tool tests
* Sandbox tests
* Security tests
* Evaluation datasets
* Regression tests
* AI quality evaluation

---

# PHASE 11 — SECURITY HARDENING

Perform a complete security review.

Test:

* Prompt injection
* Malicious repository instructions
* Tool abuse
* Shell injection
* Unauthorized GitHub actions
* Sandbox restrictions
* Authentication
* Authorization
* Rate limiting
* Secret handling
* Data isolation

Fix identified vulnerabilities.

---

# PHASE 12 — PRODUCTIONIZATION

Add:

* Docker
* Docker Compose
* Production configuration
* Health checks
* Readiness checks
* Graceful shutdown
* Database migrations
* Background workers
* CI/CD
* Environment separation
* Monitoring
* Backup strategy
* Deployment architecture

---

# PHASE 13 — FINAL REVIEW

Perform a complete senior-engineer review.

Check:

### Architecture

* Scalability
* Reliability
* Maintainability
* Modularity

### AI

* Agent boundaries
* Context management
* Model selection
* Token efficiency
* Hallucination control
* Evaluation

### Security

* Sandbox
* Authentication
* Authorization
* Tool safety
* Prompt injection

### Backend

* API quality
* Database
* Async processing
* Error handling

### Frontend

* UX
* Responsiveness
* Loading states
* Error states
* Real-time experience

### Production

* Docker
* CI/CD
* Observability
* Deployment

Identify weaknesses and fix them before declaring the project complete.

---

# 📚 DOCUMENTATION

Create professional documentation including:

* README
* Architecture documentation
* System design
* LangGraph workflow documentation
* API documentation
* Tool documentation
* Setup instructions
* Environment variables
* Database documentation
* Security model
* Evaluation methodology
* Deployment guide
* Troubleshooting
* Engineering decisions

The README should make the project understandable to a technical recruiter or senior engineer.

---

# ⚠️ ABSOLUTE RULES

1. **Do NOT build a toy project.**
2. **Do NOT create a simple chatbot and call it an AI engineering platform.**
3. **Do NOT dump the entire codebase at once.**
4. Build the project **phase by phase**.
5. Give me the implementation code for each phase so I can copy and implement it.
6. Do not skip important production components simply to finish faster.
7. Do not add technologies only to make the architecture look impressive.
8. Every technology must have a real architectural reason.
9. LangGraph must be the **actual orchestration engine**, not a decorative dependency.
10. LangChain must be used meaningfully for models, tools, retrieval, structured outputs, and integrations where appropriate.
11. The system must have **persistent state**.
12. The workflow must support **pause/resume**.
13. The workflow must support **human approval**.
14. The system must have **self-healing loops with strict retry limits**.
15. Code execution must happen inside a **properly isolated sandbox**.
16. Agents must have **restricted tool permissions**.
17. Never expose hidden chain-of-thought.
18. Show safe execution events instead.
19. Do not pretend something is production-grade just because it has many files.
20. Prefer **correct architecture and working functionality over unnecessary complexity**.
21. Before declaring any phase complete, verify that the implementation actually works.
22. If something fails, debug and fix it before moving forward.
23. Do not tell me "this is production-ready" without actually implementing and validating the required components.
24. The frontend is an important part of the final product and must feel like a **real AI engineering platform**, not an admin dashboard.
25. The final system should be something I can confidently put on my **AI Engineer portfolio and GitHub**.

---

# 🚦 WORKING STYLE

Start with **PHASE 1 PROJECT SETUP**.

After Phase 0 is approved, move to Phase 1.

Then continue sequentially through the project.

Always maintain consistency with previously established architecture.

If a better architectural decision becomes necessary during implementation, explain the reason briefly before changing it.

The final objective is:

> **Build a serious, production-grade Autonomous AI Software Engineering Organization powered by LangChain + LangGraph — not a demo that merely looks impressive.**
