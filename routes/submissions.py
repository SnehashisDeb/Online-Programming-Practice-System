from flask import Blueprint, abort, render_template, request
from flask_login import current_user, login_required

from models import db, Problem, Submission
from models.submission import VERDICT_LABELS

submissions_bp = Blueprint("submissions", __name__)


@submissions_bp.route("/submissions")
@login_required
def history():
    problem_id = request.args.get("problem_id", type=int)
    verdict = (request.args.get("verdict") or "").strip().upper()

    query = Submission.query.filter_by(user_id=current_user.id)
    if problem_id:
        query = query.filter_by(problem_id=problem_id)
    if verdict in VERDICT_LABELS:
        query = query.filter_by(verdict=verdict)

    submissions = query.order_by(Submission.created_at.desc()).all()
    problems = Problem.query.order_by(Problem.title.asc()).all()

    return render_template(
        "submissions/history.html",
        submissions=submissions,
        problems=problems,
        verdicts=VERDICT_LABELS,
        selected_problem_id=problem_id,
        selected_verdict=verdict,
    )


@submissions_bp.route("/submissions/<int:submission_id>")
@login_required
def detail(submission_id: int):
    submission = db.get_or_404(Submission, submission_id)
    if submission.user_id != current_user.id and not current_user.is_admin:
        abort(403)

    return render_template("submissions/detail.html", submission=submission)
