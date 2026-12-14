from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required

from models import db, Problem, Submission, TestCase, User, UserProgress
from models.problem import ALLOWED_DIFFICULTIES, ALLOWED_TOPICS
from utils.decorators import admin_required
from utils.validators import slugify

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def _extract_test_cases_from_form(form) -> list[dict]:
    inputs = form.getlist("tc_input[]")
    outputs = form.getlist("tc_output[]")
    hiddens = form.getlist("tc_hidden[]")
    explanations = form.getlist("tc_explanation[]")

    cases = []
    for idx in range(len(inputs)):
        inp = inputs[idx] if idx < len(inputs) else ""
        out = outputs[idx] if idx < len(outputs) else ""
        hidden_val = hiddens[idx] if idx < len(hiddens) else "0"
        expl = explanations[idx].strip() if idx < len(explanations) and explanations[idx] else None

        if inp.strip() == "" and out.strip() == "":
            continue

        cases.append(
            {
                "input_data": inp.replace("\r\n", "\n"),
                "expected_output": out.replace("\r\n", "\n"),
                "is_hidden": hidden_val == "1",
                "explanation": expl,
                "order_index": len(cases),
            }
        )
    return cases


def _unique_slug(base_slug: str, exclude_id: int | None = None) -> str:
    candidate = base_slug
    counter = 2
    while True:
        existing = Problem.query.filter_by(slug=candidate).first()
        if not existing or existing.id == exclude_id:
            return candidate
        candidate = f"{base_slug}-{counter}"
        counter += 1


@admin_bp.route("/")
@login_required
@admin_required
def dashboard():
    total_users = User.query.count()
    total_students = User.query.filter_by(role="student").count()
    total_problems = Problem.query.count()
    total_submissions = Submission.query.count()
    accepted_submissions = Submission.query.filter_by(verdict="AC").count()

    verdict_stats = {
        "AC": accepted_submissions,
        "WA": Submission.query.filter_by(verdict="WA").count(),
        "CE": Submission.query.filter_by(verdict="CE").count(),
        "RE": Submission.query.filter_by(verdict="RE").count(),
        "TLE": Submission.query.filter_by(verdict="TLE").count(),
        "MLE": Submission.query.filter_by(verdict="MLE").count(),
    }

    recent_submissions = (
        Submission.query.order_by(Submission.created_at.desc()).limit(10).all()
    )

    return render_template(
        "admin/dashboard.html",
        total_users=total_users,
        total_students=total_students,
        total_problems=total_problems,
        total_submissions=total_submissions,
        accepted_submissions=accepted_submissions,
        verdict_stats=verdict_stats,
        recent_submissions=recent_submissions,
    )


@admin_bp.route("/problems")
@login_required
@admin_required
def problems():
    all_problems = Problem.query.order_by(Problem.id.desc()).all()
    return render_template("admin/problems.html", problems=all_problems)


@admin_bp.route("/problems/new", methods=["GET", "POST"])
@login_required
@admin_required
def problem_create():
    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        difficulty = (request.form.get("difficulty") or "").strip()
        topic = (request.form.get("topic") or "").strip()
        description = (request.form.get("description") or "").strip()
        input_format = (request.form.get("input_format") or "").strip()
        output_format = (request.form.get("output_format") or "").strip()
        constraints = (request.form.get("constraints") or "").strip()
        time_limit = request.form.get("time_limit_sec", type=float) or 2.0

        starter_c = request.form.get("starter_c") or ""
        starter_cpp = request.form.get("starter_cpp") or ""
        starter_java = request.form.get("starter_java") or ""
        starter_python = request.form.get("starter_python") or ""

        cases = _extract_test_cases_from_form(request.form)

        errors = []
        if not title:
            errors.append("Problem title is required.")
        elif Problem.query.filter(db.func.lower(Problem.title) == title.lower()).first():
            errors.append("A problem with this title already exists.")
        if difficulty not in ALLOWED_DIFFICULTIES:
            errors.append("Please select a valid difficulty.")
        if topic not in ALLOWED_TOPICS:
            errors.append("Please select a valid topic.")
        if not description:
            errors.append("Problem description is required.")
        if not cases:
            errors.append("Please add at least one test case.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return (
                render_template(
                    "admin/problem_form.html",
                    mode="create",
                    problem=None,
                    difficulties=ALLOWED_DIFFICULTIES,
                    topics=ALLOWED_TOPICS,
                    form_data=request.form,
                    test_cases=cases,
                ),
                400,
            )

        slug = _unique_slug(slugify(title))
        problem = Problem(
            title=title,
            slug=slug,
            difficulty=difficulty,
            topic=topic,
            description=description,
            input_format=input_format,
            output_format=output_format,
            constraints=constraints,
            starter_c=starter_c,
            starter_cpp=starter_cpp,
            starter_java=starter_java,
            starter_python=starter_python,
            time_limit_sec=max(1.0, min(time_limit, 10.0)),
        )
        db.session.add(problem)
        db.session.flush()

        for tc_data in cases:
            db.session.add(TestCase(problem_id=problem.id, **tc_data))

        db.session.commit()
        flash(f"Problem '{problem.title}' created with {len(cases)} test cases.", "success")
        return redirect(url_for("admin.problems"))

    default_cases = [
        {"input_data": "", "expected_output": "", "is_hidden": False, "explanation": ""},
        {"input_data": "", "expected_output": "", "is_hidden": True, "explanation": ""},
    ]
    return render_template(
        "admin/problem_form.html",
        mode="create",
        problem=None,
        difficulties=ALLOWED_DIFFICULTIES,
        topics=ALLOWED_TOPICS,
        form_data={},
        test_cases=default_cases,
    )


@admin_bp.route("/problems/<int:problem_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def problem_edit(problem_id: int):
    problem = db.get_or_404(Problem, problem_id)

    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        difficulty = (request.form.get("difficulty") or "").strip()
        topic = (request.form.get("topic") or "").strip()
        description = (request.form.get("description") or "").strip()
        input_format = (request.form.get("input_format") or "").strip()
        output_format = (request.form.get("output_format") or "").strip()
        constraints = (request.form.get("constraints") or "").strip()
        time_limit = request.form.get("time_limit_sec", type=float) or 2.0

        starter_c = request.form.get("starter_c") or ""
        starter_cpp = request.form.get("starter_cpp") or ""
        starter_java = request.form.get("starter_java") or ""
        starter_python = request.form.get("starter_python") or ""

        cases = _extract_test_cases_from_form(request.form)

        errors = []
        if not title:
            errors.append("Problem title is required.")
        else:
            dup = Problem.query.filter(
                db.func.lower(Problem.title) == title.lower(),
                Problem.id != problem.id,
            ).first()
            if dup:
                errors.append("Another problem with this title already exists.")
        if difficulty not in ALLOWED_DIFFICULTIES:
            errors.append("Please select a valid difficulty.")
        if topic not in ALLOWED_TOPICS:
            errors.append("Please select a valid topic.")
        if not description:
            errors.append("Problem description is required.")
        if not cases:
            errors.append("Please keep at least one test case.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return (
                render_template(
                    "admin/problem_form.html",
                    mode="edit",
                    problem=problem,
                    difficulties=ALLOWED_DIFFICULTIES,
                    topics=ALLOWED_TOPICS,
                    form_data=request.form,
                    test_cases=cases,
                ),
                400,
            )

        problem.title = title
        problem.slug = _unique_slug(slugify(title), exclude_id=problem.id)
        problem.difficulty = difficulty
        problem.topic = topic
        problem.description = description
        problem.input_format = input_format
        problem.output_format = output_format
        problem.constraints = constraints
        problem.starter_c = starter_c
        problem.starter_cpp = starter_cpp
        problem.starter_java = starter_java
        problem.starter_python = starter_python
        problem.time_limit_sec = max(1.0, min(time_limit, 10.0))

        # Replace test cases cleanly
        TestCase.query.filter_by(problem_id=problem.id).delete()
        for tc_data in cases:
            db.session.add(TestCase(problem_id=problem.id, **tc_data))

        db.session.commit()
        flash(f"Problem '{problem.title}' updated successfully.", "success")
        return redirect(url_for("admin.problems"))

    existing_cases = [
        {
            "input_data": tc.input_data,
            "expected_output": tc.expected_output,
            "is_hidden": tc.is_hidden,
            "explanation": tc.explanation or "",
        }
        for tc in problem.test_cases
    ]
    return render_template(
        "admin/problem_form.html",
        mode="edit",
        problem=problem,
        difficulties=ALLOWED_DIFFICULTIES,
        topics=ALLOWED_TOPICS,
        form_data=problem,
        test_cases=existing_cases,
    )


@admin_bp.route("/problems/<int:problem_id>/delete", methods=["POST"])
@login_required
@admin_required
def problem_delete(problem_id: int):
    problem = db.get_or_404(Problem, problem_id)
    title = problem.title
    db.session.delete(problem)
    db.session.commit()
    flash(f"Problem '{title}' and its associated test cases were deleted.", "info")
    return redirect(url_for("admin.problems"))


@admin_bp.route("/users")
@login_required
@admin_required
def users():
    all_users = User.query.order_by(User.created_at.desc()).all()
    user_rows = []
    for u in all_users:
        solved_count = UserProgress.query.filter_by(user_id=u.id, status="Solved").count()
        sub_count = Submission.query.filter_by(user_id=u.id).count()
        user_rows.append(
            {
                "user": u,
                "solved_count": solved_count,
                "sub_count": sub_count,
            }
        )
    return render_template("admin/users.html", user_rows=user_rows)
