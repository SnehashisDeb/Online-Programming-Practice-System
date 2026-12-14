from datetime import datetime, timezone
from models import db


VERDICT_LABELS = {
    "AC": "Accepted",
    "WA": "Wrong Answer",
    "CE": "Compilation Error",
    "RE": "Runtime Error",
    "TLE": "Time Limit Exceeded",
    "MLE": "Memory Limit Exceeded",
    "ERR": "Execution Error",
}


class Submission(db.Model):
    """Stores every code submission and automated evaluation result."""

    __tablename__ = "submissions"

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
    language = db.Column(db.String(20), nullable=False)
    source_code = db.Column(db.Text, nullable=False)
    verdict = db.Column(db.String(10), nullable=False, index=True)
    passed_cases = db.Column(db.Integer, nullable=False, default=0)
    total_cases = db.Column(db.Integer, nullable=False, default=0)
    execution_time_ms = db.Column(db.Float, nullable=True)
    memory_kb = db.Column(db.Integer, nullable=True)
    error_message = db.Column(db.Text, nullable=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )

    user = db.relationship("User", back_populates="submissions")
    problem = db.relationship("Problem", back_populates="submissions")

    @property
    def verdict_label(self) -> str:
        return VERDICT_LABELS.get(self.verdict, self.verdict)

    def __repr__(self) -> str:
        return f"<Submission {self.id} User={self.user_id} Problem={self.problem_id} {self.verdict}>"
