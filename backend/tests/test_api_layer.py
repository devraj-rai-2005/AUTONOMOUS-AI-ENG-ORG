import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app


@pytest.mark.asyncio
async def test_create_and_fetch_task_lifecycle():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 1. Healthcheck
        h_res = await client.get("/healthz")
        assert h_res.status_code == 200

        # 2. Submit Engineering Task
        task_payload = {
            "repo_url": "https://github.com/test-org/dummy-repo.git",
            "user_request": "Implement OAuth2 token authentication and write tests",
            "technical_constraints": ["Use FastAPI", "PyJWT"],
            "acceptance_criteria": ["200 on login", "401 on expired token"],
            "target_branch": "main",
        }

        res = await client.post("/api/v1/tasks", json=task_payload)
        assert res.status_code == 202
        data = res.json()
        assert "id" in data
        task_id = data["id"]
        assert data["status"] == "pending"

        # 3. Retrieve Task Details
        get_res = await client.get(f"/api/v1/tasks/{task_id}")
        assert get_res.status_code == 200
        get_data = get_res.json()
        assert get_data["id"] == task_id
        assert get_data["user_request"] == task_payload["user_request"]

        # 4. Submit Human Approval Command
        approval_payload = {
            "decision": "approved",
            "feedback": "Approved. Looks ready for implementation.",
        }
        appr_res = await client.post(f"/api/v1/tasks/{task_id}/approval", json=approval_payload)
        assert appr_res.status_code == 200
        assert appr_res.json()["decision"] == "approved"