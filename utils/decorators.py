from functools import wraps
from flask import abort, flash, jsonify, redirect, request, url_for
from flask_login import current_user


def admin_required(view_func):
    """Restrict access to authenticated users with the admin role."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            if request.is_json or request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required."}), 401
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login", next=request.url))

        if not current_user.is_admin:
            if request.is_json or request.path.startswith("/api/"):
                return jsonify({"error": "Administrator access required."}), 403
            abort(403)

        return view_func(*args, **kwargs)

    return wrapped
