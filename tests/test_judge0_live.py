"""Live integration tests that connect directly to the configured Judge0 API.

Skipped by default during offline unit test runs. Enable by setting:
    OPPS_RUN_LIVE_JUDGE0=1
"""

import os
import pytest

from app import create_app
from config import Config
from models import db
from services.judge0 import run_custom_code


pytestmark = pytest.mark.live_judge0


class LiveTestConfig(Config):
    TESTING = True
    IS_PRODUCTION = False
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


@pytest.fixture(scope="module")
def live_app():
    if os.environ.get("OPPS_RUN_LIVE_JUDGE0") != "1":
        pytest.skip("Set OPPS_RUN_LIVE_JUDGE0=1 to run live Judge0 API integration tests.")
    app = create_app(LiveTestConfig, seed_on_startup=False)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.mark.parametrize(
    "language,code",
    [
        ("c", '#include <stdio.h>\nint main(){ int a,b; scanf("%d %d",&a,&b); printf("%d", a+b); return 0; }'),
        ("cpp", "#include <iostream>\nusing namespace std;\nint main(){ int a,b; cin>>a>>b; cout<<a+b; return 0; }"),
        ("java", "import java.util.*;\npublic class Main{ public static void main(String[] args){ Scanner s=new Scanner(System.in); System.out.print(s.nextInt()+s.nextInt()); } }"),
        ("python", "a,b=map(int,input().split())\nprint(a+b)"),
    ],
)
def test_live_judge0_all_languages_ac(live_app, language, code):
    res = run_custom_code(language, code, "7 8")
    assert res["verdict"] == "AC"
    assert res["stdout"].strip() == "15"


def test_live_judge0_ce_re_tle_mle(live_app):
    ce = run_custom_code("python", "def broken(: pass", "")
    # Python syntax error in Judge0 runs as RE (NZEC), whereas C/Java syntax error produces CE
    ce_c = run_custom_code("c", "int main() { broken }", "")
    assert ce_c["verdict"] == "CE"
    assert ce["verdict"] == "RE"

    re_py = run_custom_code("python", "print(1 // 0)", "")
    assert re_py["verdict"] == "RE"

    tle_py = run_custom_code("python", "while True:\n    pass", "", time_limit=1.0)
    assert tle_py["verdict"] == "TLE"

    mle_py = run_custom_code(
        "python",
        "a = bytearray(200 * 1024 * 1024)\nprint(len(a))",
        "",
        memory_limit=32000,
    )
    assert mle_py["verdict"] == "MLE"
