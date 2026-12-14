from urllib.parse import urlparse
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import or_

from models import db, User
from utils.validators import is_valid_email, is_valid_username, validate_password

auth_bp = Blueprint("auth", __name__)


def _is_safe_next_url(target: str | None) -> bool:
    if not target:
        return False
    parsed = urlparse(target)
    return parsed.scheme == "" and parsed.netloc == "" and target.startswith("/")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form_data = {"username": "", "email": ""}

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""

        form_data = {"username": username, "email": email}
        errors = []

        if not is_valid_username(username):
            errors.append(
                "Username must be 3-30 characters and use only letters, numbers, '.', '_' or '-'."
            )
        if not is_valid_email(email):
            errors.append("Please enter a valid email address.")

        pwd_ok, pwd_msg = validate_password(password)
        if not pwd_ok:
            errors.append(pwd_msg)
        elif password != confirm_password:
            errors.append("Passwords do not match.")

        if User.query.filter(db.func.lower(User.username) == username.lower()).first():
            errors.append("That username is already taken. Please choose another.")
        if User.query.filter(db.func.lower(User.email) == email).first():
            errors.append("An account with this email already exists.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template("auth/register.html", form_data=form_data), 400

        user = User(username=username, email=email, role="student")
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        login_user(user)
        flash(f"Welcome to OPPS, {user.username}! Your account has been created.", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("auth/register.html", form_data=form_data)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("main.dashboard"))

    identifier = ""
    if request.method == "POST":
        identifier = (request.form.get("identifier") or "").strip()
        password = request.form.get("password") or ""
        remember = bool(request.form.get("remember"))

        if not identifier or not password:
            flash("Please enter both your email/username and password.", "danger")
            return render_template("auth/login.html", identifier=identifier), 400

        user = User.query.filter(
            or_(
                db.func.lower(User.email) == identifier.lower(),
                db.func.lower(User.username) == identifier.lower(),
            )
        ).first()

        if not user or not user.check_password(password):
            flash("Invalid credentials. Please check your email/username and password.", "danger")
            return render_template("auth/login.html", identifier=identifier), 401

        login_user(user, remember=remember)
        flash(f"Signed in as {user.username}.", "success")

        next_page = request.args.get("next") or request.form.get("next")
        if _is_safe_next_url(next_page):
            return redirect(next_page)

        if user.is_admin:
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("main.dashboard"))

    return render_template("auth/login.html", identifier=identifier)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out securely.", "info")
    return redirect(url_for("main.index"))
