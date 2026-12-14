from flask import Blueprint, jsonify, render_template
from flask_login import current_user, login_required
from sqlalchemy import text

from models import db, Problem, Submission, User, UserProgress
from models.problem import DIFFICULTY_WEIGHTS

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    total_problems = Problem.query.count()
    total_users = User.query.filter_by(role="student").count()
    total_submissions = Submission.query.count()
    featured_problems = Problem.query.order_by(Problem.id.asc()).limit(6).all()

    return render_template(
        "index.html",
        total_problems=total_problems,
        total_users=total_users,
        total_submissions=total_submissions,
        featured_problems=featured_problems,
    )


@main_bp.route("/dashboard")
@login_required
def dashboard():
    all_problems = Problem.query.all()
    total_problems = len(all_problems)

    difficulty_totals = {"Easy": 0, "Medium": 0, "Hard": 0}
    for prob in all_problems:
        if prob.difficulty in difficulty_totals:
            difficulty_totals[prob.difficulty] += 1

    solved_records = (
        UserProgress.query.filter_by(user_id=current_user.id, status="Solved")
        .join(Problem)
        .all()
    )
    difficulty_solved = {"Easy": 0, "Medium": 0, "Hard": 0}
    for rec in solved_records:
        if rec.problem and rec.problem.difficulty in difficulty_solved:
            difficulty_solved[rec.problem.difficulty] += 1

    solved_count = len(solved_records)

    user_submissions_q = Submission.query.filter_by(user_id=current_user.id)
    total_submissions = user_submissions_q.count()
    accepted_submissions = user_submissions_q.filter_by(verdict="AC").count()
    acceptance_rate = (
        round((accepted_submissions / total_submissions) * 100, 1)
        if total_submissions > 0
        else 0.0
    )

    recent_submissions = (
        user_submissions_q.order_by(Submission.created_at.desc()).limit(8).all()
    )

    verdict_counts = {
        "AC": user_submissions_q.filter_by(verdict="AC").count(),
        "WA": user_submissions_q.filter_by(verdict="WA").count(),
        "CE": user_submissions_q.filter_by(verdict="CE").count(),
        "RE": user_submissions_q.filter_by(verdict="RE").count(),
        "TLE": user_submissions_q.filter_by(verdict="TLE").count(),
        "MLE": user_submissions_q.filter_by(verdict="MLE").count(),
    }

    score = (
        difficulty_solved["Easy"] * DIFFICULTY_WEIGHTS["Easy"]
        + difficulty_solved["Medium"] * DIFFICULTY_WEIGHTS["Medium"]
        + difficulty_solved["Hard"] * DIFFICULTY_WEIGHTS["Hard"]
    )

    return render_template(
        "dashboard.html",
        total_problems=total_problems,
        solved_count=solved_count,
        total_submissions=total_submissions,
        accepted_submissions=accepted_submissions,
        acceptance_rate=acceptance_rate,
        difficulty_totals=difficulty_totals,
        difficulty_solved=difficulty_solved,
        recent_submissions=recent_submissions,
        verdict_counts=verdict_counts,
        score=score,
    )


@main_bp.route("/leaderboard")
def leaderboard():
    students = User.query.filter_by(role="student").all()
    rankings = []

    for student in students:
        solved_records = (
            UserProgress.query.filter_by(user_id=student.id, status="Solved")
            .join(Problem)
            .all()
        )
        easy_count = sum(1 for r in solved_records if r.problem.difficulty == "Easy")
        med_count = sum(1 for r in solved_records if r.problem.difficulty == "Medium")
        hard_count = sum(1 for r in solved_records if r.problem.difficulty == "Hard")
        total_solved = len(solved_records)

        score = (
            easy_count * DIFFICULTY_WEIGHTS["Easy"]
            + med_count * DIFFICULTY_WEIGHTS["Medium"]
            + hard_count * DIFFICULTY_WEIGHTS["Hard"]
        )

        total_subs = Submission.query.filter_by(user_id=student.id).count()
        ac_subs = Submission.query.filter_by(user_id=student.id, verdict="AC").count()
        accuracy = round((ac_subs / total_subs) * 100, 1) if total_subs > 0 else 0.0

        rankings.append(
            {
                "username": student.username,
                "user_id": student.id,
                "total_solved": total_solved,
                "easy": easy_count,
                "medium": med_count,
                "hard": hard_count,
                "score": score,
                "total_submissions": total_subs,
                "accuracy": accuracy,
            }
        )

    rankings.sort(
        key=lambda row: (-row["score"], -row["total_solved"], -row["accuracy"], row["username"].lower())
    )
    for idx, row in enumerate(rankings, start=1):
        row["rank"] = idx

    return render_template("leaderboard.html", rankings=rankings)


@main_bp.route("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify({"status": "ok", "database": "connected"}), 200
    except Exception as exc:
        return jsonify({"status": "error", "database": str(exc)}), 500
