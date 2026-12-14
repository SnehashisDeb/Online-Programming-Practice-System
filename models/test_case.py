from models import db


class TestCase(db.Model):
    """Public (sample) or hidden test case associated with a problem."""

    __tablename__ = "test_cases"

    id = db.Column(db.Integer, primary_key=True)
    problem_id = db.Column(
        db.Integer,
        db.ForeignKey("problems.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    input_data = db.Column(db.Text, nullable=False, default="")
    expected_output = db.Column(db.Text, nullable=False, default="")
    is_hidden = db.Column(db.Boolean, nullable=False, default=False)
    explanation = db.Column(db.Text, nullable=True)
    order_index = db.Column(db.Integer, nullable=False, default=0)

    problem = db.relationship("Problem", back_populates="test_cases")

    def __repr__(self) -> str:
        visibility = "Hidden" if self.is_hidden else "Sample"
        return f"<TestCase {self.id} Problem={self.problem_id} ({visibility})>"
