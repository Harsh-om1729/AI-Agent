"""Code runner (fake Judge0) and saving the student's code + drawing per problem."""
import base64

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import code_runner

SIGNUP = {"name": "Ravi", "email": "ravi@example.com", "password": "secret123"}
b64 = lambda t: base64.b64encode(t.encode()).decode()


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def fake_judge0(monkeypatch):
    """Pretend Judge0 ran the code and printed '0 1'. Records what we sent."""
    sent = []

    def send(payload):
        sent.append(payload)
        return {"status": {"id": 3, "description": "Accepted"}, "stdout": b64("0 1\n"), "time": "0.02", "memory": 3000}

    monkeypatch.setenv("JUDGE0_KEY", "test-key")
    monkeypatch.setattr(code_runner, "judge0_send", send)
    return sent


def test_run_code_decodes_result_and_sends_base64():
    seen = {}

    def send(p):
        seen.update(p)
        return {"status": {"id": 6}, "compile_output": b64("error: missing ;")}

    r = code_runner.run_code("cpp", "int main(){}", "5", send=send)
    assert r["ok"] is False and r["status"] == "Compile error"
    assert r["compile_output"] == "error: missing ;"
    assert seen["language_id"] == 54 and base64.b64decode(seen["stdin"]).decode() == "5"


def test_unknown_language_rejected():
    with pytest.raises(ValueError):
        code_runner.run_code("cobol", "x", send=lambda p: {})


def test_run_needs_login(client):
    assert client.post("/api/code/run", json={"language": "python", "code": "print(1)"}).status_code == 401


def test_run_without_judge0_key_says_not_set_up(client, monkeypatch):
    monkeypatch.delenv("JUDGE0_KEY", raising=False)
    monkeypatch.delenv("JUDGE0_URL", raising=False)
    client.post("/api/auth/signup", json=SIGNUP)
    r = client.post("/api/code/run", json={"language": "python", "code": "print(1)"})
    assert r.status_code == 503 and "JUDGE0_KEY" in r.json()["detail"]
    assert client.get("/api/code/status").json()["runner"] is False


def test_run_works_and_daily_limit(client, fake_judge0, monkeypatch):
    monkeypatch.setenv("CODE_RUNS_PER_DAY", "2")
    client.post("/api/auth/signup", json=SIGNUP)
    r = client.post("/api/code/run", json={"language": "python", "code": "print('0 1')", "stdin": "4 9"})
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True and body["stdout"] == "0 1\n" and body["runs_left"] == 1
    assert fake_judge0[0]["language_id"] == 71

    assert client.post("/api/code/run", json={"language": "python", "code": "x"}).status_code == 200
    r = client.post("/api/code/run", json={"language": "python", "code": "x"})
    assert r.status_code == 429 and "Come back tomorrow" in r.json()["detail"]


def test_save_and_load_work_keeps_old_fields(client):
    client.post("/api/auth/signup", json=SIGNUP)
    assert client.get("/api/code/work/two-sum-abc").json() == {"found": False}

    drawing = {"elements": [{"id": "a", "type": "rectangle", "version": 1}]}
    r = client.put("/api/code/work/two-sum-abc", json={"title": "Two Sum", "language": "python", "code": "print(1)", "drawing": drawing})
    assert r.status_code == 200

    # Saving only code must not wipe the drawing.
    client.put("/api/code/work/two-sum-abc", json={"title": "Two Sum", "language": "cpp", "code": "int main(){}"})
    w = client.get("/api/code/work/two-sum-abc").json()
    assert w["found"] and w["language"] == "cpp" and w["code"] == "int main(){}"
    assert w["drawing"] == drawing


def test_work_is_private_and_key_checked(client):
    client.post("/api/auth/signup", json=SIGNUP)
    client.put("/api/code/work/p-1", json={"title": "P", "code": "secret"})
    client.post("/api/auth/logout")
    assert client.get("/api/code/work/p-1").status_code == 401

    client.post("/api/auth/signup", json={**SIGNUP, "email": "other@example.com"})
    assert client.get("/api/code/work/p-1").json() == {"found": False}     # not Ravi's work
    assert client.get("/api/code/work/Bad Key!").status_code in (400, 404)
    assert client.put("/api/code/work/p-1", json={"title": "P", "language": "cobol"}).status_code == 400
