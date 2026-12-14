import os
import click
from flask import Flask, jsonify, render_template, request
from flask_login import LoginManager
from flask_wtf.csrf import CSRFError, CSRFProtect

from config import Config, is_strong_secret_key
from models import db, User
from seed import seed_database
from utils.validators import is_valid_email, is_valid_username, validate_password


login_manager = LoginManager()
csrf = CSRFProtect()


def create_app(config_class=Config, seed_on_startup: bool = True) -> Flask:
    """Application factory for OPPS."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    if not app.config.get("TESTING") and app.config.get("IS_PRODUCTION"):
        if not is_strong_secret_key(app.config.get("SECRET_KEY")):
            raise RuntimeError(
                "Refusing to start in production without a strong SECRET_KEY (>= 32 chars)."
            )

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please sign in to access this page."
    login_manager.login_message_category = "warning"

    @login_manager.user_loader
    def load_user(user_id: str):
        return db.session.get(User, int(user_id))

    @login_manager.unauthorized_handler
    def handle_unauthorized():
        if request.is_json or request.path.endswith(("/run", "/submit")):
            return jsonify({"ok": False, "error": "Please sign in to run or submit code."}), 401
        from flask import flash, redirect, url_for

        flash("Please sign in to access this page.", "warning")
        return redirect(url_for("auth.login", next=request.url))

    from routes.auth import auth_bp
    from routes.main import main_bp
    from routes.problems import problems_bp
    from routes.submissions import submissions_bp
    from routes.admin import admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(problems_bp)
    app.register_blueprint(submissions_bp)
    app.register_blueprint(admin_bp)

    @app.errorhandler(403)
    def forbidden(_err):
        if request.is_json:
            return jsonify({"error": "Access denied."}), 403
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_err):
        if request.is_json:
            return jsonify({"error": "Resource not found."}), 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(CSRFError)
    def handle_csrf_error(err):
        if request.is_json or request.path.endswith(("/run", "/submit")):
            return jsonify({"ok": False, "error": f"Security token error: {err.description}"}), 400
        return render_template("errors/403.html", message=err.description), 400

    @app.cli.command("create-admin")
    @click.option("--username", prompt="Admin username")
    @click.option("--email", prompt="Admin email")
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    def create_admin_command(username: str, email: str, password: str) -> None:
        """Create an administrator account securely from the command line."""
        username = username.strip()
        email = email.strip().lower()
        if not is_valid_username(username):
            raise click.ClickException("Invalid username (3-30 chars: letters, numbers, _, ., -).")
        if not is_valid_email(email):
            raise click.ClickException("Invalid email address.")
        ok, msg = validate_password(password)
        if not ok:
            raise click.ClickException(msg)
        if User.query.filter((User.email == email) | (User.username == username)).first():
            raise click.ClickException("A user with that email or username already exists.")

        admin = User(username=username, email=email, role="admin")
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Administrator '{username}' ({email}) created successfully.")

    with app.app_context():
        db.create_all()
        if seed_on_startup:
            seed_database()

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_ENV", "development").lower() == "development"
    app.run(host="0.0.0.0", port=port, debug=debug)
