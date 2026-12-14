# OPPS – Online Programming Practice System

**OPPS (Online Programming Practice System)** is a full-stack coding practice and automated judging web application built with **Python Flask**, **SQLAlchemy**, **Bootstrap 5**, **Monaco Editor**, and the **Judge0 API**.

---

## Features

- **Authentication & Role-Based Access Control**
  - Student registration with email/username validation and duplicate account prevention
  - Secure password hashing (`Werkzeug`), `Flask-Login` sessions, and `Flask-WTF` CSRF protection
  - Student and Admin roles with `@login_required` and `@admin_required` route protection
- **Student Dashboard**
  - Live database statistics: solved problems, total submissions, acceptance rate, weighted score, Easy/Medium/Hard progress bars, Chart.js progress chart, and recent submissions
- **Problem Browsing & Filtering**
  - 16 pre-seeded programming problems across 7 topics (`Arrays`, `Strings`, `Loops`, `Sorting`, `Searching`, `Mathematics`, `Dynamic Programming`)
  - Search by title and filter by difficulty, topic, and Solved/Unsolved status
- **Online Code Editor & Judge0 Compilation**
  - Integrated **Monaco Editor** with syntax highlighting, line numbers, language switching, starter templates, and Light/Dark mode
  - Supports **C**, **C++**, **Java**, and **Python**
  - Custom input **Run** and full test-suite **Submit** via Judge0 (user code is never executed on the Flask server)
- **Automated Evaluation & Hidden Test Cases**
  - Evaluates both public sample test cases and backend-only hidden test cases (never exposed to students)
  - Supports **AC** (Accepted), **WA** (Wrong Answer), **TLE** (Time Limit Exceeded), **MLE** (Memory Limit Exceeded), **CE** (Compilation Error), and **RE** (Runtime Error)
  - Displays execution time (`ms`) and memory usage (`KB`)
- **Submission History, Leaderboard & Admin Panel**
  - Private per-student submission history with problem/verdict filters and source code viewer
  - Database-calculated Leaderboard ranked by difficulty-weighted score (`Easy: 10`, `Medium: 25`, `Hard: 50`) and submission accuracy
  - Admin panel to create, edit, and delete problems (including sample and hidden test cases) and view registered users and submission stats

---

## Project Structure

```text
├── app.py                  # Flask application factory, CLI commands, and entry point
├── config.py               # Environment configuration (DB, Judge0, Secret Key policy)
├── seed.py                 # Database seeding (16 problems + optional env-configured accounts)
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variables template
├── pytest.ini              # Pytest markers and configuration
├── Procfile                # Production Gunicorn process definition
├── models/                 # SQLAlchemy models (User, Problem, TestCase, Submission, UserProgress)
├── routes/                 # Flask Blueprints (auth, main, problems, submissions, admin)
├── services/               # Judge0 API integration service
├── utils/                  # Validators & @admin_required decorator
├── templates/              # Jinja2 HTML templates
├── static/                 # Custom CSS and JavaScript (theme + Monaco workspace)
└── tests/
    ├── test_opps.py        # Offline unit & integration tests (mocked Judge0)
    └── test_judge0_live.py # Live Judge0 API integration tests (C/C++/Java/Python + verdicts)
```

---

## Windows Setup Instructions

### 1. Prerequisites
- **Python 3.11+** (installed and available on PATH, or via `AppData\Local\Python\bin\python.exe`)
- **Git** (optional, for pushing to GitHub)

### 2. Create a Virtual Environment & Install Dependencies
Open **PowerShell** inside the project folder and run:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

*(If `python` points to a disabled Windows Store alias on your PC, use your actual Python path, e.g., `& "$env:LOCALAPPDATA\Python\bin\python.exe" -m venv venv`.)*

### 3. Configure Environment Variables
Copy `.env.example` to `.env`:

```powershell
copy .env.example .env
```

Edit `.env` to configure your settings (`.env` is ignored by `.gitignore` and never committed to GitHub).

#### Environment Variables Reference

| Variable | Required? | Description |
|----------|-----------|-------------|
| `FLASK_ENV` | Recommended | `development` locally, `production` on deployed servers |
| `SECRET_KEY` | **Required in production** | Strong random string (>= 32 chars). Generate with `python -c "import secrets; print(secrets.token_hex(32))"`. In development, an instance-local random key is generated automatically if omitted. |
| `DATABASE_URL` | Optional locally | Leave blank locally to use persistent SQLite (`instance/opps.db`). Set to a PostgreSQL URL (`postgresql://...`) in production. |
| `JUDGE0_API_URL` | Optional | Defaults to `https://ce.judge0.com`. Use `https://judge0-ce.p.rapidapi.com` for RapidAPI. |
| `JUDGE0_API_KEY` | Optional | RapidAPI key (if using RapidAPI Judge0) or auth token for self-hosted Judge0. |
| `JUDGE0_RAPIDAPI_HOST` | Optional | Defaults to `judge0-ce.p.rapidapi.com`. |
| `JUDGE0_TIMEOUT` | Optional | HTTP timeout in seconds (default `15`). |
| `ADMIN_EMAIL` / `ADMIN_USERNAME` / `ADMIN_PASSWORD` | Optional | If set, automatically seeds the admin account on startup. You can also create an admin interactively using `flask create-admin`. |

### 4. Create an Admin Account
Either set `ADMIN_EMAIL` and `ADMIN_PASSWORD` in `.env`, or run the CLI command in PowerShell:

```powershell
.\venv\Scripts\flask.exe --app app create-admin
```

### 5. Run the Application Locally
Start the server on default port `5000`:

```powershell
.\venv\Scripts\python.exe app.py
```

If port `5000` is already used by another program on your laptop, run on port `5050`:

```powershell
$env:PORT = "5050"
.\venv\Scripts\python.exe app.py
```

Open **`http://127.0.0.1:5000`** (or **`http://127.0.0.1:5050`**) in your browser.

---

## Running Automated Tests

The test suite clearly separates **offline mocked tests** from **live Judge0 integration tests**:

1. **Offline Unit & Integration Tests (mocked Judge0, fast, in-memory SQLite):**
   ```powershell
   .\venv\Scripts\python.exe -m pytest tests/test_opps.py -v
   ```

2. **Live Judge0 Integration Tests (connects to real Judge0 API for C, C++, Java, Python, AC, CE, RE, TLE, MLE):**
   ```powershell
   $env:OPPS_RUN_LIVE_JUDGE0 = "1"
   .\venv\Scripts\python.exe -m pytest tests/test_judge0_live.py -v
   ```

3. **Run Both Together:**
   ```powershell
   $env:OPPS_RUN_LIVE_JUDGE0 = "1"
   .\venv\Scripts\python.exe -m pytest -v
   ```

---

## Production Deployment (Linux / Cloud PaaS)

1. Provision a PostgreSQL database and a Linux web service (e.g., Render, Railway, Fly.io, or a VPS).
2. Set environment variables on your host:
   - `FLASK_ENV=production`
   - `SECRET_KEY=<64-char random hex string>`
   - `DATABASE_URL=<your PostgreSQL connection string>`
   - `JUDGE0_API_URL` and `JUDGE0_API_KEY` (recommended: RapidAPI or self-hosted Judge0 for production reliability)
   - `ADMIN_EMAIL` / `ADMIN_PASSWORD` (to bootstrap your initial admin securely)
3. Start the app with **Gunicorn** (also defined in `Procfile`):
   ```bash
   gunicorn --bind 0.0.0.0:${PORT:-5000} --workers 2 --threads 4 app:app
   ```

---

## Pushing to GitHub

`.gitignore` excludes `venv/`, `__pycache__/`, `.pytest_cache/`, `instance/`, `*.db`, and `.env` so no virtual environments, local databases, or secrets are uploaded.

```bash
git init -b main
git add .
git commit -m "OPPS: Online Programming Practice System"
git remote add origin https://github.com/<your-username>/<your-repo-name>.git
git push -u origin main
```
