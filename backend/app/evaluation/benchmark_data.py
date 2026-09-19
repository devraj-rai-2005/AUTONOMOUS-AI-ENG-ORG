from typing import List
from app.evaluation.schemas import BenchmarkCategory, BenchmarkScenario

BENCHMARK_SCENARIOS: List[BenchmarkScenario] = [
    BenchmarkScenario(
        id="fastapi_jwt_auth",
        title="Add JWT Authentication to Protected FastAPI Endpoint",
        category=BenchmarkCategory.FEATURE_ADDITION,
        user_request=(
            "Add OAuth2 JWT bearer token authentication to the '/api/v1/protected' endpoint in main.py. "
            "Public endpoints '/api/v1/public' and '/healthz' must remain unauthenticated. "
            "Use PyJWT for token decoding and check for the 'sub' claim."
        ),
        technical_constraints=[
            "Use PyJWT",
            "Keep existing endpoint paths unmodified",
            "Store secret key in app/core/config.py or fallback constant",
        ],
        acceptance_criteria=[
            "GET /api/v1/protected without Authorization header returns 401 Unauthorized",
            "GET /api/v1/protected with invalid or expired token returns 401 Unauthorized",
            "GET /api/v1/protected with valid bearer token returns 200 with user data",
            "Existing public endpoints continue to return 200 without auth",
        ],
        initial_files={
            "app/__init__.py": "",
            "app/main.py": (
                "from fastapi import FastAPI\n\n"
                "app = FastAPI()\n\n"
                "@app.get('/healthz')\n"
                "def health():\n"
                "    return {'status': 'healthy'}\n\n"
                "@app.get('/api/v1/public')\n"
                "def public():\n"
                "    return {'message': 'public content'}\n\n"
                "@app.get('/api/v1/protected')\n"
                "def protected():\n"
                "    return {'data': 'confidential payload'}\n"
            ),
            "app/core/__init__.py": "",
            "app/core/config.py": (
                "SECRET_KEY = 'benchmark-secret-key-12345'\n"
                "ALGORITHM = 'HS256'\n"
            ),
        },
        existing_tests={
            "tests/test_existing.py": (
                "from fastapi.testclient import TestClient\n"
                "from app.main import app\n\n"
                "client = TestClient(app)\n\n"
                "def test_health():\n"
                "    r = client.get('/healthz')\n"
                "    assert r.status_code == 200\n\n"
                "def test_public_endpoint():\n"
                "    r = client.get('/api/v1/public')\n"
                "    assert r.status_code == 200\n"
            ),
        },
        hidden_validation_tests={
            "tests/test_hidden_validation.py": (
                "import jwt\n"
                "from fastapi.testclient import TestClient\n"
                "from app.main import app\n"
                "from app.core.config import SECRET_KEY, ALGORITHM\n\n"
                "client = TestClient(app)\n\n"
                "def test_protected_no_token():\n"
                "    r = client.get('/api/v1/protected')\n"
                "    assert r.status_code in [401, 403]\n\n"
                "def test_protected_invalid_token():\n"
                "    r = client.get('/api/v1/protected', headers={'Authorization': 'Bearer invalid.token.payload'})\n"
                "    assert r.status_code == 401\n\n"
                "def test_protected_valid_token():\n"
                "    payload = {'sub': 'dev@test.org'}\n"
                "    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)\n"
                "    r = client.get('/api/v1/protected', headers={'Authorization': f'Bearer {token}'})\n"
                "    assert r.status_code == 200\n"
            ),
        },
        expected_modified_files=[
            "app/main.py",
            "app/core/config.py",
            "app/core/security.py",
            "app/api/deps.py",
        ],
    ),
    BenchmarkScenario(
        id="bug_fix_zero_division",
        title="Fix ZeroDivisionError in Analytics Ratio Calculator",
        category=BenchmarkCategory.BUG_FIX,
        user_request=(
            "Fix ZeroDivisionError when total_sessions is 0 in app/analytics.py. "
            "Return 0.0 when denominator is zero, rather than raising an unhandled exception."
        ),
        technical_constraints=["Do not modify the return type (float)"],
        acceptance_criteria=[
            "calculate_conversion_rate(conversions=10, total_sessions=0) returns 0.0",
            "calculate_conversion_rate(conversions=5, total_sessions=10) returns 0.5",
        ],
        initial_files={
            "app/__init__.py": "",
            "app/analytics.py": (
                "def calculate_conversion_rate(conversions: int, total_sessions: int) -> float:\n"
                "    return float(conversions) / float(total_sessions)\n"
            ),
        },
        existing_tests={
            "tests/test_existing.py": (
                "from app.analytics import calculate_conversion_rate\n\n"
                "def test_standard_rate():\n"
                "    assert calculate_conversion_rate(10, 20) == 0.5\n"
            ),
        },
        hidden_validation_tests={
            "tests/test_hidden_validation.py": (
                "from app.analytics import calculate_conversion_rate\n\n"
                "def test_zero_denominator():\n"
                "    assert calculate_conversion_rate(0, 0) == 0.0\n"
                "    assert calculate_conversion_rate(100, 0) == 0.0\n\n"
                "def test_normal_calculation():\n"
                "    assert calculate_conversion_rate(25, 100) == 0.25\n"
            ),
        },
        expected_modified_files=["app/analytics.py"],
    ),
]