from datetime import datetime, timezone
from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user, login_required

from models import db, Problem, Submission, UserProgress
from models.problem import ALLOWED_DIFFICULTIES, ALLOWED_TOPICS
from services.judge0 import (
    Judge0Error,
    LANGUAGE_CONFIG,
    evaluate_submission,
    run_custom_code,
)

problems_bp = Blueprint("problems", __name__)


@problems_bp.route("/problems")
def list_problems():
    search_q = (request.args.get("q") or "").strip()
    difficulty = (request.args.get("difficulty") or "").strip()
    topic = (request.args.get("topic") or "").strip()
    status_filter = (request.args.get("status") or "").strip().lower()

    query = Problem.query

    if search_q:
        query = query.filter(Problem.title.ilike(f"%{search_q}%"))
    if difficulty in ALLOWED_DIFFICULTIES:
        query = query.filter(Problem.difficulty == difficulty)
    if topic in ALLOWED_TOPICS:
        query = query.filter(Problem.topic == topic)

    problems = query.order_by(Problem.id.asc()).all()

    user_status_map: dict[int, str] = {}
    if current_user.is_authenticated:
        records = UserProgress.query.filter_by(user_id=current_user.id).all()
        user_status_map = {rec.problem_id: rec.status for rec in records}

        if status_filter == "solved":
            problems = [p for p in problems if user_status_map.get(p.id) == "Solved"]
        elif status_filter == "unsolved":
            problems = [p for p in problems if user_status_map.get(p.id) != "Solved"]

    return render_template(
        "problems/list.html",
        problems=problems,
        user_status_map=user_status_map,
        difficulties=ALLOWED_DIFFICULTIES,
        topics=ALLOWED_TOPICS,
        filters={
            "q": search_q,
            "difficulty": difficulty,
            "topic": topic,
            "status": status_filter,
        },
    )


@problems_bp.route("/problems/<slug>")
def detail(slug: str):
    problem = Problem.query.filter_by(slug=slug).first_or_404()
    sample_cases = problem.public_test_cases

    starters = {
        "c": problem.starter_c,
        "cpp": problem.starter_cpp,
        "java": problem.starter_java,
        "python": problem.starter_python,
    }

    last_language = "python"
    last_code = starters["python"]
    solve_status = None
    recent_problem_submissions = []

    if current_user.is_authenticated:
        progress = UserProgress.query.filter_by(
            user_id=current_user.id, problem_id=problem.id
        ).first()
        if progress:
            solve_status = progress.status

        recent_problem_submissions = (
            Submission.query.filter_by(
                user_id=current_user.id, problem_id=problem.id
            )
            .order_by(Submission.created_at.desc())
            .limit(5)
            .all()
        )
        if recent_problem_submissions:
            latest = recent_problem_submissions[0]
            if latest.language in starters:
                last_language = latest.language
                last_code = latest.source_code

    return render_template(
        "problems/workspace.html",
        problem=problem,
        sample_cases=sample_cases,
        starters=starters,
        languages=LANGUAGE_CONFIG,
        last_language=last_language,
        last_code=last_code,
        solve_status=solve_status,
        recent_problem_submissions=recent_problem_submissions,
    )


@problems_bp.route("/problems/<slug>/run", methods=["POST"])
@login_required
def run_code(slug: str):
    problem = Problem.query.filter_by(slug=slug).first_or_404()
    data = request.get_json(silent=True) or {}

    language = (data.get("language") or "").strip().lower()
    source_code = data.get("source_code") or ""
    custom_input = data.get("custom_input")
    if custom_input is None:
        custom_input = (
            problem.public_test_cases[0].input_data if problem.public_test_cases else ""
        )

    if language not in LANGUAGE_CONFIG:
        return jsonify({"error": "Unsupported programming language."}), 400
    if not source_code.strip():
        return jsonify({"error": "Source code cannot be empty."}), 400

    try:
        result = run_custom_code(
            language=language,
            source_code=source_code,
            stdin_data=custom_input,
            time_limit=problem.time_limit_sec,
            memory_limit=problem.memory_limit_kb,
        )
        return jsonify({"ok": True, "result": result}), 200
    except Judge0Error as exc:
        return jsonify({"ok": False, "error": str(exc)}), 503


@problems_bp.route("/problems/<slug>/submit", methods=["POST"])
@login_required
def submit_code(slug: str):
    problem = Problem.query.filter_by(slug=slug).first_or_404()
    data = request.get_json(silent=True) or {}

    language = (data.get("language") or "").strip().lower()
    source_code = data.get("source_code") or ""

    if language not in LANGUAGE_CONFIG:
        return jsonify({"error": "Unsupported programming language."}), 400
    if not source_code.strip():
        return jsonify({"error": "Source code cannot be empty."}), 400

    all_cases = problem.test_cases
    if not all_cases:
        return jsonify({"error": "This problem has no test cases configured."}), 400

    try:
        eval_result = evaluate_submission(
            language=language,
            source_code=source_code,
            test_cases=all_cases,
            time_limit=problem.time_limit_sec,
            memory_limit=problem.memory_limit_kb,
        )
    except Judge0Error as exc:
        return jsonify({"ok": False, "error": str(exc)}), 503

    now = datetime.now(timezone.utc)
    submission = Submission(
        user_id=current_user.id,
        problem_id=problem.id,
        language=language,
        source_code=source_code,
        verdict=eval_result["verdict"],
        passed_cases=eval_result["passed_cases"],
        total_cases=eval_result["total_cases"],
        execution_time_ms=eval_result["execution_time_ms"],
        memory_kb=eval_result["memory_kb"],
        error_message=eval_result["error_message"],
        created_at=now,
    )
    db.session.add(submission)

    progress = UserProgress.query.filter_by(
        user_id=current_user.id, problem_id=problem.id
    ).first()
    if not progress:
        progress = UserProgress(
            user_id=current_user.id,
            problem_id=problem.id,
            status="Solved" if eval_result["verdict"] == "AC" else "Attempted",
            attempts=1,
            best_time_ms=(
                eval_result["execution_time_ms"]
                if eval_result["verdict"] == "AC"
                else None
            ),
            solved_at=now if eval_result["verdict"] == "AC" else None,
        )
        db.session.add(progress)
    else:
        progress.attempts += 1
        if eval_result["verdict"] == "AC":
            progress.status = "Solved"
            if progress.solved_at is None:
                progress.solved_at = now
            runtime = eval_result["execution_time_ms"]
            if runtime is not None and (
                progress.best_time_ms is None or runtime < progress.best_time_ms
            ):
                progress.best_time_ms = runtime

    db.session.commit()

    return (
        jsonify(
            {
                "ok": True,
                "submission": {
                    "id": submission.id,
                    "verdict": submission.verdict,
                    "verdict_label": submission.verdict_label,
                    "passed_cases": submission.passed_cases,
                    "total_cases": submission.total_cases,
                    "execution_time_ms": submission.execution_time_ms,
                    "memory_kb": submission.memory_kb,
                    "error_message": submission.error_message,
                },
            }
        ),
        201,
    )
