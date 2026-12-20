import os
import sqlite3
from functools import wraps
from flask import (
    Flask,
    request,
    redirect,
    url_for,
    render_template_string,
    session,
    flash,
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-me-in-prod")
DB_NAME = os.environ.get("DB_PATH", "tasks.db")
ALLOWED_PRIORITIES = {"High", "Medium", "Low"}
ALLOWED_STATUSES = {"Pending", "Done"}


def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def log_audit(conn, actor, action, details=""):
    ip = request.headers.get("X-Forwarded-For", request.remote_addr) or "unknown"
    conn.execute(
        "INSERT INTO audit_logs (actor, action, details, ip) VALUES (?, ?, ?, ?)",
        (actor, action, details[:200], ip[:64]),
    )


def init_db():
    db_dir = os.path.dirname(DB_NAME)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    with get_db_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user'
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'Medium',
                status TEXT NOT NULL DEFAULT 'Pending',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (owner_id) REFERENCES users(id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor TEXT NOT NULL,
                action TEXT NOT NULL,
                details TEXT NOT NULL,
                ip TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        admin_user = os.environ.get("ADMIN_USER", "admin")
        admin_pass = os.environ.get("ADMIN_PASS", "Admin@12345")
        demo_user = os.environ.get("DEMO_USER", "member")
        demo_pass = os.environ.get("DEMO_PASS", "Member@12345")

        existing = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
        if existing == 0:
            conn.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                (admin_user, generate_password_hash(admin_pass), "admin"),
            )
            conn.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                (demo_user, generate_password_hash(demo_pass), "user"),
            )
        conn.commit()

try:
    init_db()
except sqlite3.OperationalError:
    pass

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Admin privileges required.", "error")
            return redirect(url_for("index"))
        return fn(*args, **kwargs)
    return wrapper


LOGIN_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Login - SecureTask Manager</title>
  <style>
    body { font-family: Segoe UI, sans-serif; background:#0f172a; color:#f8fafc; display:flex; justify-content:center; align-items:center; height:100vh; margin:0; }
    .card { width:360px; background:#1e293b; padding:28px; border-radius:12px; border:1px solid #334155; }
    h2 { margin:0 0 16px; color:#38bdf8; }
    input, button { width:100%; padding:10px; margin-top:10px; border-radius:6px; border:1px solid #475569; box-sizing:border-box; }
    input { background:#0f172a; color:#f8fafc; }
    button { background:#0284c7; color:#fff; border:none; font-weight:600; cursor:pointer; }
    .err { color:#fca5a5; font-size:13px; margin-top:8px; }
    .hint { color:#94a3b8; font-size:12px; margin-top:14px; }
  </style>
</head>
<body>
  <div class="card">
    <h2>🛡️ SecureTask Login</h2>
    {% for cat, msg in get_flashed_messages(with_categories=true) %}
      <div class="err">{{ msg }}</div>
    {% endfor %}
    <form method="POST">
      <input type="text" name="username" placeholder="Username" required>
      <input type="password" name="password" placeholder="Password" required>
      <button type="submit">Sign In</button>
    </form>
    <div class="hint">Demo accounts: <b>admin</b> / <b>member</b> (check README or env).</div>
  </div>
</body>
</html>
"""

APP_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>SecureTask Manager - CENG413</title>
  <style>
    body { font-family: Segoe UI, sans-serif; background:#0f172a; color:#f8fafc; margin:0; padding:24px 14px; }
    .wrap { max-width:980px; margin:auto; background:#1e293b; padding:24px; border-radius:12px; border:1px solid #334155; }
    .top { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; }
    h1 { margin:0; color:#38bdf8; font-size:24px; }
    .stats { display:grid; grid-template-columns:repeat(4,1fr); gap:10px; margin:18px 0; }
    .stat { background:#0f172a; border:1px solid #334155; border-radius:8px; padding:12px; }
    .stat .n { font-size:22px; font-weight:700; color:#38bdf8; }
    .row { display:flex; gap:8px; flex-wrap:wrap; margin-bottom:14px; }
    input, select, button { padding:9px 12px; border-radius:6px; border:1px solid #475569; background:#0f172a; color:#f8fafc; }
    input[type="text"] { flex:1; min-width:200px; }
    button { background:#0284c7; border:none; font-weight:600; cursor:pointer; }
    .btn-ok { background:#16a34a; }
    .btn-del { background:#dc2626; }
    table { width:100%; border-collapse:collapse; margin-top:10px; }
    th, td { padding:10px; border-bottom:1px solid #334155; text-align:left; font-size:14px; }
    .badge { padding:3px 9px; border-radius:999px; font-size:12px; font-weight:600; }
    .High { background:#7f1d1d; color:#fecaca; }
    .Medium { background:#78350f; color:#fde68a; }
    .Low { background:#14532d; color:#bbf7d0; }
    .audit { margin-top:26px; background:#0f172a; padding:14px; border-radius:8px; border:1px solid #334155; }
    .flash { background:#7f1d1d; color:#fecaca; padding:8px 12px; border-radius:6px; margin-bottom:12px; }
    a { color:#38bdf8; text-decoration:none; }
  </style>
</head>
<body>
<div class="wrap">
  <div class="top">
    <div>
      <h1>🛡️ SecureTask Manager (CENG413)</h1>
      <div style="color:#94a3b8;font-size:13px;">Signed in as <b>{{ session['username'] }}</b> ({{ session['role'] }})</div>
    </div>
    <div>
    <a href="/about" style="color: #38bdf8; text-decoration: none; margin-right: 16px;">About</a>
      <a href="{{ url_for('logout') }}">Logout</a>
    </div>
  </div>

  {% for cat, msg in get_flashed_messages(with_categories=true) %}
    <div class="flash">{{ msg }}</div>
  {% endfor %}

  <div class="stats">
    <div class="stat"><div>Total</div><div class="n">{{ stats.total }}</div></div>
    <div class="stat"><div>Pending</div><div class="n">{{ stats.pending }}</div></div>
    <div class="stat"><div>Completed</div><div class="n">{{ stats.done }}</div></div>
    <div class="stat"><div>High Priority</div><div class="n">{{ stats.high }}</div></div>
  </div>

  <form class="row" method="POST" action="{{ url_for('add_task') }}">
    <input type="text" name="title" maxlength="120" placeholder="New task title..." required>
    <select name="priority">
      <option value="High">High</option>
      <option value="Medium" selected>Medium</option>
      <option value="Low">Low</option>
    </select>
    <button type="submit">+ Add Task</button>
  </form>

  <form class="row" method="GET" action="{{ url_for('index') }}">
    <input type="text" name="q" value="{{ q }}" placeholder="Search tasks...">
    <select name="status">
      <option value="">All Status</option>
      <option value="Pending" {% if status=='Pending' %}selected{% endif %}>Pending</option>
      <option value="Done" {% if status=='Done' %}selected{% endif %}>Done</option>
    </select>
    <button type="submit">Filter</button>
  </form>

  <table>
    <thead>
      <tr><th>ID</th><th>Owner</th><th>Title</th><th>Priority</th><th>Status</th><th>Actions</th></tr>
    </thead>
    <tbody>
      {% for t in tasks %}
      <tr>
        <td>#{{ t['id'] }}</td>
        <td>{{ t['owner'] }}</td>
        <td>{{ t['title'] }}</td>
        <td><span class="badge {{ t['priority'] }}">{{ t['priority'] }}</span></td>
        <td>{{ t['status'] }}</td>
        <td style="display:flex;gap:6px;">
          {% if t['status'] != 'Done' %}
          <form method="POST" action="{{ url_for('complete_task', task_id=t['id']) }}">
            <button class="btn-ok" type="submit">Complete</button>
          </form>
          {% endif %}
          {% if session['role'] == 'admin' or t['owner_id'] == session['user_id'] %}
          <form method="POST" action="{{ url_for('delete_task', task_id=t['id']) }}">
            <button class="btn-del" type="submit">Delete</button>
          </form>
          {% endif %}
        </td>
      </tr>
      {% else %}
      <tr><td colspan="6" style="text-align:center;color:#94a3b8;">No matching tasks.</td></tr>
      {% endfor %}
    </tbody>
  </table>

  {% if session['role'] == 'admin' %}
  <div class="audit">
    <h3 style="margin:0 0 10px;color:#38bdf8;">Audit Log (Recent Actions)</h3>
    <table>
      <thead><tr><th>Time</th><th>Actor</th><th>Action</th><th>Details</th><th>IP</th></tr></thead>
      <tbody>
        {% for log in logs %}
        <tr>
          <td>{{ log['created_at'] }}</td>
          <td>{{ log['actor'] }}</td>
          <td>{{ log['action'] }}</td>
          <td>{{ log['details'] }}</td>
          <td>{{ log['ip'] }}</td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
  {% endif %}
</div>
</body>
</html>
"""


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with get_db_connection() as conn:
            user = conn.execute(
                "SELECT id, username, password_hash, role FROM users WHERE username = ?",
                (username,),
            ).fetchone()
            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                session["role"] = user["role"]
                log_audit(conn, user["username"], "LOGIN_SUCCESS", f"role={user['role']}")
                conn.commit()
                return redirect(url_for("index"))
            log_audit(conn, username or "anonymous", "LOGIN_FAILED", "invalid credentials")
            conn.commit()
        flash("Invalid username or password.", "error")
    return render_template_string(LOGIN_HTML)


@app.route("/logout")
@login_required
def logout():
    with get_db_connection() as conn:
        log_audit(conn, session.get("username", "unknown"), "LOGOUT", "")
        conn.commit()
    session.clear()
    return redirect(url_for("login"))


@app.route("/", methods=["GET"])
@login_required
def index():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    if status not in ALLOWED_STATUSES:
        status = ""

    with get_db_connection() as conn:
        sql = """
            SELECT t.id, t.owner_id, u.username AS owner, t.title, t.priority, t.status
            FROM tasks t JOIN users u ON t.owner_id = u.id
            WHERE 1=1
        """
        params = []
        if session.get("role") != "admin":
            sql += " AND t.owner_id = ?"
            params.append(session["user_id"])
        if q:
            sql += " AND t.title LIKE ?"
            params.append(f"%{q}%")
        if status:
            sql += " AND t.status = ?"
            params.append(status)
        sql += " ORDER BY t.id DESC"
        tasks = conn.execute(sql, params).fetchall()

        if session.get("role") == "admin":
            stats_row = conn.execute(
                """
                SELECT COUNT(*) AS total,
                       SUM(CASE WHEN status='Pending' THEN 1 ELSE 0 END) AS pending,
                       SUM(CASE WHEN status='Done' THEN 1 ELSE 0 END) AS done,
                       SUM(CASE WHEN priority='High' THEN 1 ELSE 0 END) AS high
                FROM tasks
                """
            ).fetchone()
            logs = conn.execute(
                "SELECT created_at, actor, action, details, ip FROM audit_logs ORDER BY id DESC LIMIT 20"
            ).fetchall()
        else:
            stats_row = conn.execute(
                """
                SELECT COUNT(*) AS total,
                       SUM(CASE WHEN status='Pending' THEN 1 ELSE 0 END) AS pending,
                       SUM(CASE WHEN status='Done' THEN 1 ELSE 0 END) AS done,
                       SUM(CASE WHEN priority='High' THEN 1 ELSE 0 END) AS high
                FROM tasks WHERE owner_id = ?
                """,
                (session["user_id"],),
            ).fetchone()
            logs = []

        stats = {
            "total": stats_row["total"] or 0,
            "pending": stats_row["pending"] or 0,
            "done": stats_row["done"] or 0,
            "high": stats_row["high"] or 0,
        }

    return render_template_string(APP_HTML, tasks=tasks, stats=stats, q=q, status=status, logs=logs)


@app.route("/add", methods=["POST"])
@login_required
def add_task():
    title = request.form.get("title", "").strip()
    priority = request.form.get("priority", "Medium").strip()
    if not title or len(title) > 120:
        return redirect(url_for("index"))
    if priority not in ALLOWED_PRIORITIES:
        priority = "Medium"

    with get_db_connection() as conn:
        conn.execute(
            "INSERT INTO tasks (owner_id, title, priority, status) VALUES (?, ?, ?, 'Pending')",
            (session["user_id"], title, priority),
        )
        log_audit(conn, session["username"], "TASK_CREATED", f"priority={priority}")
        conn.commit()
    return redirect(url_for("index"))


@app.route("/complete/<int:task_id>", methods=["POST"])
@login_required
def complete_task(task_id):
    with get_db_connection() as conn:
        task = conn.execute("SELECT owner_id FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if not task:
            return redirect(url_for("index"))
        if session.get("role") != "admin" and task["owner_id"] != session["user_id"]:
            flash("Not allowed to modify this task.", "error")
            return redirect(url_for("index"))
        conn.execute("UPDATE tasks SET status = 'Done' WHERE id = ?", (task_id,))
        log_audit(conn, session["username"], "TASK_COMPLETED", f"task_id={task_id}")
        conn.commit()
    return redirect(url_for("index"))


@app.route("/delete/<int:task_id>", methods=["POST"])
@login_required
def delete_task(task_id):
    with get_db_connection() as conn:
        task = conn.execute("SELECT owner_id FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if not task:
            return redirect(url_for("index"))
        if session.get("role") != "admin" and task["owner_id"] != session["user_id"]:
            flash("Not allowed to delete this task.", "error")
            return redirect(url_for("index"))
        conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        log_audit(conn, session["username"], "TASK_DELETED", f"task_id={task_id}")
        conn.commit()
    return redirect(url_for("index"))

TEAM_MEMBERS = [
    {"name": "Ahmad Alrifai", "student_id": "220218312"},
    {"name": "Shukri gamal", "student_id": "210218355"},
    {"name": "Moustafa leila", "student_id": "210218353"},
    {"name": "Feras Abu Alhasan", "student_id": "220218384" if False else "210218384"},
]

ABOUT_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>About Team - SecureTask Manager</title>
    <style>
        body {
            margin: 0;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: #0f172a;
            color: #e2e8f0;
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 24px;
            box-sizing: border-box;
        }
        .card {
            background: #1e293b;
            border: 1px solid #334155;
            border-radius: 14px;
            padding: 32px;
            width: 100%;
            max-width: 720px;
            box-shadow: 0 10px 25px rgba(0, 0, 0, 0.35);
        }
        .header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 24px;
            flex-wrap: wrap;
            gap: 12px;
        }
        h1 {
            margin: 0;
            color: #38bdf8;
            font-size: 1.5rem;
        }
        .subtitle {
            color: #94a3b8;
            font-size: 0.92rem;
            margin-top: 6px;
        }
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 16px;
            margin-top: 20px;
        }
        .member {
            background: #0f172a;
            border: 1px solid #334155;
            border-radius: 10px;
            padding: 18px;
        }
        .member-name {
            font-weight: 600;
            font-size: 1.05rem;
            color: #f8fafc;
            margin-bottom: 6px;
        }
        .member-id {
            color: #38bdf8;
            font-family: monospace;
            font-size: 0.95rem;
        }
        .back-btn {
            text-decoration: none;
            background: #0284c7;
            color: white;
            padding: 8px 16px;
            border-radius: 8px;
            font-size: 0.9rem;
            font-weight: 500;
        }
        .back-btn:hover {
            background: #0369a1;
        }
    </style>
</head>
<body>
    <div class="card">
        <div class="header">
            <div>
                <h1>👥 About Our Team</h1>
                <div class="subtitle">CENG413 — SecureTask Manager Project</div>
            </div>
            <a class="back-btn" href="/">← Back to App</a>
        </div>
        <div class="grid">
            {% for member in members %}
            <div class="member">
                <div class="member-name">{{ member.name }}</div>
                <div class="member-id">ID: {{ member.student_id }}</div>
            </div>
            {% endfor %}
        </div>
    </div>
</body>
</html>
"""

@app.route("/about")
def about():
    return render_template_string(ABOUT_TEMPLATE, members=TEAM_MEMBERS)
@app.route("/healthz")
def healthz():
    return "ok", 200

@app.route("/readyz")
def readyz():
    return "ok", 200

@app.errorhandler(Exception)
def _all_err(e):
    import traceback
    return f"<pre>{traceback.format_exc()}</pre>", 500

if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=False)