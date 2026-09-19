# 🚀 Project 5 — LangGraph Engineering Workflow

## 🐳 Environment & Infrastructure Setup

Follow these exact steps in order. Do not skip any step.

---

## DOWNLAOD A requirement.txt

```
cd backend
pip install -r requirements.txt
```

### Step 0: Ensure Docker Desktop Is Running

1. Open **Docker Desktop** from the Windows Start menu.
2. Confirm the icon in the bottom-left corner is **Green (Engine running)**.
3. Test connectivity in PowerShell:

```powershell
docker ps
```

If it displays a table header (`CONTAINER ID   IMAGE ...`), Docker engine is ready.

---

### Step 1: Start Infrastructure Services (Postgres, Redis, Jaeger)

**Terminal 1 — Project Root (`D:\FRAMEWORK PROJECT\PROJECT 5 LANGGRAPH`)**

Start PostgreSQL, Redis, and the Jaeger OTLP tracing collector:

```powershell
docker-compose up -d postgres redis jaeger
```

Verify all three containers are healthy:

```powershell
docker ps
```

You should see:

* `ai_eng_postgres` (Port `5432`)
* `ai_eng_redis` (Port `6379`)
* `ai_eng_jaeger` (Ports `16686`, `4317`, `4318`)

All three must have status **Up**.

---

### Step 2: Build the Test Runner Sandbox Image

From the project root:

```powershell
docker build -f Dockerfile.sandbox -t ai-eng-sandbox:3.10 .
```

Verify the image build:

```powershell
docker images ai-eng-sandbox:3.10
```

---

### Step 3: Configure Environment Credentials

Ensure both your root `.env` and `backend/.env` files contain your verified GitHub Personal Access Token:

```env
GITHUB_ACCESS_TOKEN="access token"
```

---

### Step 4: Apply Database Migrations (Alembic Baseline)

Open PowerShell, activate your Conda environment, and apply the version-controlled Alembic migrations:

```powershell
cd .\backend\
conda activate dev
alembic upgrade head
```

Verify the migration status:

```powershell
alembic current
```

The output should confirm:

```text
315949798211 (head)
```

---

### Step 5: Start the FastAPI Backend

In the same terminal (inside `backend` with `dev` active):

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Verify the startup banner:

```text
INFO: Application startup complete.
INFO: Uvicorn running on http://0.0.0.0:8000
```

Leave this terminal running.

---

### Step 6: Start the Frontend Dashboard

**Terminal 2 — Open a New PowerShell Window**

```powershell
cd .\frontend\
npm install
npm run dev
```

Verify that the Next.js development server is ready:

```text
Ready in http://localhost:3000
```

---

## 🧪 How to Execute the Autonomous Workflow

### Step 1: Submit an Engineering Task via Dashboard

1. Open your browser and navigate to **`http://localhost:3000`**.
2. Set **Mission Objective / User Request**:

```text
Build a thread-safe token blacklist service using FastAPI and Pydantic v2 with full pytest coverage
```

3. Set **Target Git Repository URL**:

```text
https://github.com/devraj-rai-2005/test-target-repo
```

4. Set **Target Branch**:

```text
main
```

5. Click **Deploying Engineering Workflow**.

### Step 2: Human-in-the-Loop Approvals

1. **Architecture Plan Approval Gate:** Review the breakdown produced by the `SoftwareArchitect` agent, then click **Approve Architecture**.
2. **Implementation & Test Execution:** Watch the `CodeDeveloper` write files and the `TestEngineer` run pytest inside the isolated `ai-eng-sandbox:3.10` container.
3. **Release Approval Gate:** After the `SecurityAuditor` and `CodeReviewer` pass their score threshold, click **Approve Release**.
4. **Pull Request Output:** The `ReleaseEngineer` pushes the branch to your GitHub repository and generates a live Pull Request link:

```text
https://github.com/devraj-rai-2005/test-target-repo/pull/1
```

---

## 🔍 Observability & Distributed Traces (Jaeger)

Open **`http://localhost:16686`** in your browser:

1. Under **Service**, select **`ai-eng-org-backend`**.
2. Click **Find Traces**.
3. Click into any trace to inspect the complete agent waterfall timeline:

   * `node_analyze_requirements`
   * `node_architecture`
   * `node_implement`
   * `node_test_execution`
   * `node_security_review`
   * `node_code_review`
   * `node_git_release`

---

## 🧹 Maintenance & Workspace Reset

To delete all temporary cloned workspaces between test runs:

```powershell
Get-ChildItem -Directory "workspaces" | Remove-Item -Recurse -Force
```
