from datetime import datetime, timezone
from models import db


class UserProgress(db.Model):
    """Tracks per-user per-problem solve status and best runtime."""

    __tablename__ = "user_progress"
    __table_args__ = (
        db.UniqueConstraint("user_id", "problem_id", name="uq_user_problem_progress"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    problem_id = db.Column(
        db.Integer,
        db.ForeignKey("problems.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status = db.Column(db.String(20), nullable=False, default="Attempted")
    attempts = db.Column(db.Integer, nullable=False, default=0)
    best_time_ms = db.Column(db.Float, nullable=True)
    solved_at = db.Column(db.DateTime(timezone=True), nullable=True)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    user = db.relationship("User", back_populates="progress_records")
    problem = db.relationship("Problem", back_populates="progress_records")

    def __repr__(self) -> str:
        return f"<UserProgress User={self.user_id} Problem={self.problem_id} {self.status}>"
