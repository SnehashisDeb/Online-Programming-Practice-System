from datetime import datetime, timezone
from models import db


ALLOWED_DIFFICULTIES = ("Easy", "Medium", "Hard")
ALLOWED_TOPICS = (
    "Arrays",
    "Strings",
    "Loops",
    "Sorting",
    "Searching",
    "Mathematics",
    "Dynamic Programming",
)
DIFFICULTY_WEIGHTS = {
    "Easy": 10,
    "Medium": 25,
    "Hard": 50,
}


class Problem(db.Model):
    """Coding problem with description, constraints, starter code, and test cases."""

    __tablename__ = "problems"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), unique=True, nullable=False)
    slug = db.Column(db.String(180), unique=True, nullable=False, index=True)
    difficulty = db.Column(db.String(20), nullable=False, index=True)
    topic = db.Column(db.String(60), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    input_format = db.Column(db.Text, nullable=False, default="")
    output_format = db.Column(db.Text, nullable=False, default="")
    constraints = db.Column(db.Text, nullable=False, default="")

    starter_c = db.Column(db.Text, nullable=False, default="")
    starter_cpp = db.Column(db.Text, nullable=False, default="")
    starter_java = db.Column(db.Text, nullable=False, default="")
    starter_python = db.Column(db.Text, nullable=False, default="")

    time_limit_sec = db.Column(db.Float, nullable=False, default=2.0)
    memory_limit_kb = db.Column(db.Integer, nullable=False, default=128000)

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    test_cases = db.relationship(
        "TestCase",
        back_populates="problem",
        cascade="all, delete-orphan",
        order_by="TestCase.order_index, TestCase.id",
    )
    submissions = db.relationship(
        "Submission",
        back_populates="problem",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    progress_records = db.relationship(
        "UserProgress",
        back_populates="problem",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    @property
    def public_test_cases(self):
        return [tc for tc in self.test_cases if not tc.is_hidden]

    @property
    def hidden_test_cases(self):
        return [tc for tc in self.test_cases if tc.is_hidden]

    @property
    def total_submissions_count(self) -> int:
        return self.submissions.count()

    @property
    def accepted_submissions_count(self) -> int:
        return self.submissions.filter_by(verdict="AC").count()

    @property
    def acceptance_rate(self) -> float:
        total = self.total_submissions_count
        if total == 0:
            return 0.0
        return round((self.accepted_submissions_count / total) * 100, 1)

    def get_starter_code(self, language: str) -> str:
        mapping = {
            "c": self.starter_c,
            "cpp": self.starter_cpp,
            "java": self.starter_java,
            "python": self.starter_python,
        }
        return mapping.get(language, self.starter_python) or ""

    def __repr__(self) -> str:
        return f"<Problem {self.id}: {self.title} [{self.difficulty}]>"
