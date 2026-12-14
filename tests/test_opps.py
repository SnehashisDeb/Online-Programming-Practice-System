"""Unit and integration tests using an in-memory SQLite database and MOCKED Judge0 HTTP responses.

For tests that connect to the live external Judge0 API, see tests/test_judge0_live.py.
"""

import base64
from unittest.mock import patch
import pytest

from app import create_app
from config import Config, is_strong_secret_key
from models import db, Problem, Submission, User
from seed import seed_database


class TestConfig(Config):
    TESTING = True
    IS_PRODUCTION = False
    WTF_CSRF_ENABLED = False
    SECRET_KEY = "test-only-ephemeral-secret-key-not-for-production-use"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    ADMIN_EMAIL = "admin@test.local"
    ADMIN_USERNAME = "admin"
    ADMIN_PASSWORD = "TestAdminPassword!99"
    DEMO_STUDENT_EMAIL = "student@test.local"
    DEMO_STUDENT_USERNAME = "student_demo"
    DEMO_STUDENT_PASSWORD = "TestStudentPassword!99"


@pytest.fixture
def app():
    app = create_app(TestConfig, seed_on_startup=False)
    with app.app_context():
        db.create_all()
        seed_database()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def _b64(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def _register_and_login(client, username="alice", email="alice@college.edu", password="Password123"):
    return client.post(
        "/register",
        data={
            "username": username,
            "email": email,
            "password": password,
            "confirm_password": password,
        },
        follow_redirects=True,
    )


def test_production_secret_key_enforcement():
    assert is_strong_secret_key("") is False
    assert is_strong_secret_key("short-key") is False
    assert is_strong_secret_key("opps-dev-secret-key-change-in-production") is False
    assert is_strong_secret_key("a" * 64) is True

    class BadProdConfig(TestConfig):
        TESTING = False
        IS_PRODUCTION = True
        SECRET_KEY = "weak"

    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app(BadProdConfig, seed_on_startup=False)


def test_login_page_does_not_expose_admin_credentials(client):
    resp = client.get("/login")
    assert resp.status_code == 200
    assert b"Admin@" not in resp.data
    assert b"admin@opps.edu" not in resp.data
    assert b"Demo Accounts" not in resp.data


def test_seed_data_and_health(app, client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json()["database"] == "connected"

    with app.app_context():
        assert Problem.query.count() >= 15
        assert User.query.filter_by(role="admin").count() == 1
        assert User.query.filter_by(role="student").count() == 1
        topics = {p.topic for p in Problem.query.all()}
        expected_topics = {
            "Arrays",
            "Strings",
            "Loops",
            "Sorting",
            "Searching",
            "Mathematics",
            "Dynamic Programming",
        }
        assert expected_topics.issubset(topics)


def test_registration_validation_and_duplicate_prevention(app, client):
    r_bad_email = client.post(
        "/register",
        data={
            "username": "bob_1",
            "email": "not-an-email",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )
    assert r_bad_email.status_code == 400
    assert b"valid email" in r_bad_email.data

    r_ok = _register_and_login(client, "bob_1", "bob@college.edu", "Password123")
    assert r_ok.status_code == 200
    assert b"Welcome to OPPS, bob_1" in r_ok.data

    with app.app_context():
        bob = User.query.filter_by(email="bob@college.edu").first()
        assert bob is not None
        assert bob.role == "student"
        assert bob.password_hash != "Password123"
        assert bob.check_password("Password123")

    client.post("/logout", follow_redirects=True)
    r_dup = client.post(
        "/register",
        data={
            "username": "bob_1",
            "email": "bob@college.edu",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )
    assert r_dup.status_code == 400
    assert b"already taken" in r_dup.data
    assert b"already exists" in r_dup.data


def test_login_logout_invalid_and_protected_routes(client):
    r_dash = client.get("/dashboard", follow_redirects=False)
    assert r_dash.status_code == 302
    assert "/login" in r_dash.headers["Location"]

    r_run = client.post("/problems/two-sum/run", json={"language": "python", "source_code": "print(1)"})
    assert r_run.status_code == 401

    r_bad = client.post(
        "/login",
        data={"identifier": "student@test.local", "password": "WrongPassword"},
    )
    assert r_bad.status_code == 401
    assert b"Invalid credentials" in r_bad.data

    r_ok = client.post(
        "/login",
        data={"identifier": "student@test.local", "password": "TestStudentPassword!99"},
        follow_redirects=True,
    )
    assert r_ok.status_code == 200
    assert b"Welcome back, student_demo" in r_ok.data

    r_logout = client.post("/logout", follow_redirects=True)
    assert r_logout.status_code == 200
    assert b"logged out securely" in r_logout.data
    assert client.get("/dashboard", follow_redirects=False).status_code == 302


def test_problem_browsing_filtering_and_hidden_case_protection(client):
    client.post(
        "/login",
        data={"identifier": "student@test.local", "password": "TestStudentPassword!99"},
        follow_redirects=True,
    )

    r_search = client.get("/problems?q=Knapsack")
    assert r_search.status_code == 200
    assert b"0/1 Knapsack Problem" in r_search.data
    assert b"Two Sum" not in r_search.data

    r_filter = client.get("/problems?difficulty=Hard&topic=Strings")
    assert r_filter.status_code == 200
    assert b"Longest Substring Without Repeating Characters" in r_filter.data

    r_solved = client.get("/problems?status=solved")
    assert r_solved.status_code == 200
    assert b"Two Sum" in r_solved.data
    assert b"0/1 Knapsack Problem" not in r_solved.data

    r_unsolved = client.get("/problems?status=unsolved")
    assert r_unsolved.status_code == 200
    assert b"0/1 Knapsack Problem" in r_unsolved.data
    assert b"Two Sum" not in r_unsolved.data

    r_ws = client.get("/problems/sum-of-first-n-natural-numbers")
    assert r_ws.status_code == 200
    assert b"15" in r_ws.data
    assert b"50005000" not in r_ws.data


def test_all_verdicts_mocked_judge0(app, client):
    """Test AC, WA, CE, RE, TLE, and MLE using mocked Judge0 responses."""
    _register_and_login(client, "coder1", "coder1@college.edu", "Pass@1234")

    # 1. Custom Input Run (C++) — verify custom_input is sent to Judge0 and not stored as Submission
    with patch("services.judge0.requests.post") as mock_post:
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            "status": {"id": 3, "description": "Accepted"},
            "stdout": _b64("42\n"),
            "stderr": None,
            "compile_output": None,
            "time": "0.012",
            "memory": 3200,
        }
        r_run = client.post(
            "/problems/two-sum/run",
            json={
                "language": "cpp",
                "source_code": "#include <iostream>\nint main(){ std::cout << 42; }",
                "custom_input": "1 2",
            },
        )
        assert r_run.status_code == 200
        sent_payload = mock_post.call_args.kwargs["json"]
        assert base64.b64decode(sent_payload["stdin"]).decode("utf-8") == "1 2"
        data = r_run.get_json()
        assert data["ok"] is True
        assert data["result"]["stdout"] == "42\n"
        assert data["result"]["time_ms"] == 12.0

    # 2. Submit Accepted (AC) in Python
    with patch("services.judge0.requests.post") as mock_post:
        expected_outputs = ["15", "55", "1", "5050", "50005000"]
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.side_effect = [
            {
                "status": {"id": 3, "description": "Accepted"},
                "stdout": _b64(out + "\n"),
                "stderr": None,
                "compile_output": None,
                "time": "0.020",
                "memory": 9000,
            }
            for out in expected_outputs
        ]
        r_ac = client.post(
            "/problems/sum-of-first-n-natural-numbers/submit",
            json={"language": "python", "source_code": "n=int(input());print(n*(n+1)//2)"},
        )
        assert r_ac.status_code == 201
        sub_ac = r_ac.get_json()["submission"]
        assert sub_ac["verdict"] == "AC"
        assert sub_ac["passed_cases"] == 5
        assert sub_ac["total_cases"] == 5

    # 3. Submit Wrong Answer (WA) on hidden test case — must NOT leak hidden input/output
    with patch("services.judge0.requests.post") as mock_post:
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.side_effect = [
            {"status": {"id": 3, "description": "Accepted"}, "stdout": _b64("15"), "time": "0.01", "memory": 8000},
            {"status": {"id": 3, "description": "Accepted"}, "stdout": _b64("55"), "time": "0.01", "memory": 8000},
            {"status": {"id": 3, "description": "Accepted"}, "stdout": _b64("999"), "time": "0.01", "memory": 8000},
        ]
        r_wa = client.post(
            "/problems/sum-of-first-n-natural-numbers/submit",
            json={"language": "c", "source_code": "int main(){return 0;}"},
        )
        assert r_wa.status_code == 201
        sub_wa = r_wa.get_json()["submission"]
        assert sub_wa["verdict"] == "WA"
        assert sub_wa["passed_cases"] == 2
        assert "Hidden Test Case #3" in sub_wa["error_message"]
        assert "50005000" not in sub_wa["error_message"]

    # 4. Submit Compilation Error (CE) in Java
    with patch("services.judge0.requests.post") as mock_post:
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            "status": {"id": 6, "description": "Compilation Error"},
            "stdout": None,
            "stderr": None,
            "compile_output": _b64("Main.java:3: error: ';' expected"),
            "time": None,
            "memory": None,
        }
        r_ce = client.post(
            "/problems/two-sum/submit",
            json={"language": "java", "source_code": "public class Main { broken }"},
        )
        assert r_ce.status_code == 201
        sub_ce = r_ce.get_json()["submission"]
        assert sub_ce["verdict"] == "CE"
        assert "error: ';' expected" in sub_ce["error_message"]

    # 5. Submit Runtime Error (RE) — low memory, status 11
    with patch("services.judge0.requests.post") as mock_post:
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            "status": {"id": 11, "description": "Runtime Error (NZEC)"},
            "stdout": None,
            "stderr": _b64("ZeroDivisionError: division by zero"),
            "compile_output": None,
            "time": "0.015",
            "memory": 8500,
        }
        r_re = client.post(
            "/problems/two-sum/submit",
            json={"language": "python", "source_code": "print(1/0)"},
        )
        assert r_re.status_code == 201
        assert r_re.get_json()["submission"]["verdict"] == "RE"

    # 6. Submit Time Limit Exceeded (TLE) — status 5
    with patch("services.judge0.requests.post") as mock_post:
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            "status": {"id": 5, "description": "Time Limit Exceeded"},
            "stdout": None,
            "stderr": None,
            "compile_output": None,
            "time": "2.001",
            "memory": 9000,
        }
        r_tle = client.post(
            "/problems/two-sum/submit",
            json={"language": "python", "source_code": "while True: pass"},
        )
        assert r_tle.status_code == 201
        assert r_tle.get_json()["submission"]["verdict"] == "TLE"

    # 7. Submit Memory Limit Exceeded (MLE) — Judge0 CE reports NZEC (11) / SIGKILL (137) at memory limit
    with patch("services.judge0.requests.post") as mock_post:
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            "status": {"id": 11, "description": "Runtime Error (NZEC)"},
            "stdout": None,
            "stderr": _b64("run.sh: line 1: 3 Killed python3 script.py"),
            "compile_output": None,
            "message": _b64("Exited with error status 137"),
            "time": "0.025",
            "memory": 128000,
        }
        r_mle = client.post(
            "/problems/two-sum/submit",
            json={"language": "python", "source_code": "a = bytearray(300 * 1024 * 1024)"},
        )
        assert r_mle.status_code == 201
        sub_mle = r_mle.get_json()["submission"]
        assert sub_mle["verdict"] == "MLE"
        assert sub_mle["verdict_label"] == "Memory Limit Exceeded"
        assert "Memory Limit Exceeded" in sub_mle["error_message"]

    # 8. Custom Run also detects MLE cleanly
    with patch("services.judge0.requests.post") as mock_post:
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            "status": {"id": 7, "description": "Runtime Error (SIGSEGV)"},
            "stdout": None,
            "stderr": None,
            "compile_output": None,
            "message": _b64("Caught fatal signal 11"),
            "time": "0.018",
            "memory": 128000,
        }
        r_run_mle = client.post(
            "/problems/two-sum/run",
            json={"language": "cpp", "source_code": "int main(){ new char[300000000]; }", "custom_input": ""},
        )
        assert r_run_mle.status_code == 200
        assert r_run_mle.get_json()["result"]["verdict"] == "MLE"
        assert r_run_mle.get_json()["result"]["status_description"] == "Memory Limit Exceeded"

    # Check Dashboard, Leaderboard, and Submission History privacy
    r_dash = client.get("/dashboard")
    assert r_dash.status_code == 200
    assert b"coder1" in r_dash.data

    r_hist = client.get("/submissions?verdict=MLE")
    assert r_hist.status_code == 200
    assert b"MLE" in r_hist.data

    r_lb = client.get("/leaderboard")
    assert r_lb.status_code == 200
    assert b"coder1" in r_lb.data
    assert b"student_demo" in r_lb.data

    with app.app_context():
        coder1_sub = Submission.query.join(User).filter(User.username == "coder1").first()
        sub_id = coder1_sub.id

    client.post("/logout", follow_redirects=True)
    _register_and_login(client, "snooper", "snooper@college.edu", "Pass@1234")
    r_forbidden = client.get(f"/submissions/{sub_id}")
    assert r_forbidden.status_code == 403


def test_admin_permissions_and_crud(app, client):
    _register_and_login(client, "normal_student", "ns@college.edu", "Pass@1234")
    assert client.get("/admin/").status_code == 403
    assert client.get("/admin/problems/new").status_code == 403
    assert client.get("/admin/users").status_code == 403
    client.post("/logout", follow_redirects=True)

    r_login = client.post(
        "/login",
        data={"identifier": "admin@test.local", "password": "TestAdminPassword!99"},
        follow_redirects=True,
    )
    assert r_login.status_code == 200
    assert b"Admin Panel" in r_login.data

    r_create = client.post(
        "/admin/problems/new",
        data={
            "title": "Fibonacci Number",
            "difficulty": "Easy",
            "topic": "Dynamic Programming",
            "time_limit_sec": "2.0",
            "description": "Compute nth Fibonacci number.",
            "input_format": "Integer n",
            "output_format": "Integer F(n)",
            "constraints": "0 <= n <= 30",
            "starter_python": "print(0)",
            "starter_c": "int main(){return 0;}",
            "starter_cpp": "int main(){return 0;}",
            "starter_java": "public class Main{}",
            "tc_input[]": ["5", "10"],
            "tc_output[]": ["5", "55"],
            "tc_hidden[]": ["0", "1"],
            "tc_explanation[]": ["F(5)=5", ""],
        },
        follow_redirects=True,
    )
    assert r_create.status_code == 200
    assert b"Fibonacci Number" in r_create.data

    with app.app_context():
        fib = Problem.query.filter_by(title="Fibonacci Number").first()
        assert fib is not None
        assert len(fib.public_test_cases) == 1
        assert len(fib.hidden_test_cases) == 1
        fib_id = fib.id

    r_edit = client.post(
        f"/admin/problems/{fib_id}/edit",
        data={
            "title": "Fibonacci Number Updated",
            "difficulty": "Medium",
            "topic": "Dynamic Programming",
            "time_limit_sec": "2.5",
            "description": "Updated description.",
            "input_format": "Integer n",
            "output_format": "Integer F(n)",
            "constraints": "0 <= n <= 40",
            "starter_python": "print(0)",
            "starter_c": "int main(){return 0;}",
            "starter_cpp": "int main(){return 0;}",
            "starter_java": "public class Main{}",
            "tc_input[]": ["5", "10", "12"],
            "tc_output[]": ["5", "55", "144"],
            "tc_hidden[]": ["0", "1", "1"],
            "tc_explanation[]": ["F(5)=5", "", ""],
        },
        follow_redirects=True,
    )
    assert r_edit.status_code == 200
    assert b"Fibonacci Number Updated" in r_edit.data

    r_users = client.get("/admin/users")
    assert r_users.status_code == 200
    assert b"normal_student" in r_users.data

    r_del = client.post(f"/admin/problems/{fib_id}/delete", follow_redirects=True)
    assert r_del.status_code == 200
    with app.app_context():
        assert db.session.get(Problem, fib_id) is None
