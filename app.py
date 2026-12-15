from flask import Flask, render_template_string, request, redirect, url_for
import sqlite3
import html
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secure-key-2026")
DB_NAME = "tasks.db"


def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                priority TEXT NOT NULL,
                status TEXT DEFAULT 'Pending'
            )
        """)


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>SecureTask - CENG413 Quality Project</title>
    <style>
        body { font-family: Arial, sans-serif; background: #0f172a; color: #f8fafc; max-width: 800px; margin: 40px auto; padding: 20px; }
        .card { background: #1e293b; padding: 20px; border-radius: 10px; margin-bottom: 20px; box-shadow: 0 4px 6px rgba(0,0,0,0.3); }
        input, select, button { padding: 10px; border-radius: 6px; border: none; margin-right: 8px; }
        input { width: 45%; }
        button { background: #3b82f6; color: white; cursor: pointer; font-weight: bold; }
        button:hover { background: #2563eb; }
        .badge { padding: 4px 8px; border-radius: 4px; font-size: 12px; font-weight: bold; }
        .High { background: #ef4444; }
        .Medium { background: #f59e0b; }
        .Low { background: #10b981; }
        .Done { text-decoration: line-through; opacity: 0.6; }
        table { width: 100%; border-collapse: collapse; margin-top: 15px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #334155; }
    </style>
</head>
<body>
    <div class="card">
        <h2>🛡️ SecureTask Manager (CENG413 Project)</h2>
        <p>Built with AI-Assisted Vibe Coding & ISO/IEC 25010 Quality Standards</p>
        <form method="POST" action="/add">
            <input type="text" name="title" placeholder="Enter task description..." required maxlength="100">
            <select name="priority">
                <option value="High">High Priority</option>
                <option value="Medium" selected>Medium Priority</option>
                <option value="Low">Low Priority</option>
            </select>
            <button type="submit">+ Add Task</button>
        </form>
    </div>

    <div class="card">
        <h3>Project Tasks ({{ tasks|length }})</h3>
        <table>
            <tr><th>ID</th><th>Task</th><th>Priority</th><th>Status</th><th>Action</th></tr>
            {% for task in tasks %}
            <tr>
                <td>#{{ task[0] }}</td>
                <td class="{{ task[3] }}">{{ task[1] }}</td>
                <td><span class="badge {{ task[2] }}">{{ task[2] }}</span></td>
                <td>{{ task[3] }}</td>
                <td>
                    {% if task[3] == 'Pending' %}
                    <a href="/complete/{{ task[0] }}" style="color:#38bdf8;">✔ Complete</a>
                    {% else %}
                    <span style="color:#10b981;">Completed</span>
                    {% endif %}
                </td>
            </tr>
            {% endfor %}
        </table>
    </div>
</body>
</html>
"""


@app.route("/", methods=["GET"])
def index():
    with sqlite3.connect(DB_NAME) as conn:
        tasks = conn.execute("SELECT * FROM tasks ORDER BY id DESC").fetchall()
    return render_template_string(HTML_TEMPLATE, tasks=tasks)


@app.route("/add", methods=["POST"])
def add_task():
    raw_title = request.form.get("title", "").strip()
    priority = request.form.get("priority", "Medium")

    # Input Validation & Sanitization (OWASP XSS & Injection Prevention)
    if not raw_title or len(raw_title) > 100:
        return redirect(url_for("index"))
    if priority not in ["High", "Medium", "Low"]:
        priority = "Medium"
    clean_title = html.escape(raw_title)

    with sqlite3.connect(DB_NAME) as conn:
        # Parameterized Query to prevent SQL Injection
        conn.execute(
            "INSERT INTO tasks (title, priority) VALUES (?, ?)",
            (clean_title, priority),
        )
    return redirect(url_for("index"))


@app.route("/complete/<int:task_id>")
def complete_task(task_id):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("UPDATE tasks SET status = 'Done' WHERE id = ?", (task_id,))
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(debug=False, host="127.0.0.1", port=5000)