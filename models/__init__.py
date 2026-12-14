from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from models.user import User  # noqa: E402, F401
from models.problem import Problem  # noqa: E402, F401
from models.test_case import TestCase  # noqa: E402, F401
from models.submission import Submission  # noqa: E402, F401
from models.user_progress import UserProgress  # noqa: E402, F401
