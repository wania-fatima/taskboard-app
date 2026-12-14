"""TaskBoard - a simple Flask + MySQL to-do web application."""
import os
import time

import pymysql
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key")

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "db"),
    "port": int(os.environ.get("DB_PORT", "3306")),
    "user": os.environ.get("DB_USER", "taskuser"),
    "password": os.environ.get("DB_PASSWORD", "taskpass"),
    "database": os.environ.get("DB_NAME", "taskdb"),
    "cursorclass": pymysql.cursors.DictCursor,
    "autocommit": True,
}

PRIORITIES = ["Low", "Medium", "High"]
MAX_TITLE_LEN = 100


def get_conn():
    return pymysql.connect(**DB_CONFIG)


def query(sql, args=None, one=False):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, args)
        if one:
            return cur.fetchone()
        return cur.fetchall()


def init_db(retries=40, delay=3):
    """Create the tasks table, waiting for MySQL to be ready."""
    for _ in range(retries):
        try:
            query(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    title VARCHAR(100) NOT NULL,
                    priority ENUM('Low','Medium','High') NOT NULL DEFAULT 'Medium',
                    done BOOLEAN NOT NULL DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            return
        except pymysql.err.OperationalError:
            time.sleep(delay)
    raise RuntimeError("Database not reachable")


def validate(title, priority):
    title = (title or "").strip()
    if not title:
        return None, "Task title cannot be empty."
    if len(title) > MAX_TITLE_LEN:
        return None, f"Task title must be at most {MAX_TITLE_LEN} characters."
    if priority not in PRIORITIES:
        return None, "Invalid priority."
    return title, None


@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    if q:
        tasks = query(
            "SELECT * FROM tasks WHERE title LIKE %s ORDER BY id DESC", (f"%{q}%",)
        )
    else:
        tasks = query("SELECT * FROM tasks ORDER BY id DESC")
    counts = query(
        "SELECT COUNT(*) AS total, COALESCE(SUM(done),0) AS done FROM tasks", one=True
    )
    return render_template(
        "index.html",
        tasks=tasks,
        q=q,
        total=int(counts["total"]),
        done=int(counts["done"]),
        priorities=PRIORITIES,
    )


@app.route("/add", methods=["POST"])
def add():
    title, error = validate(request.form.get("title"), request.form.get("priority", "Medium"))
    if error:
        flash(error, "error")
    else:
        query(
            "INSERT INTO tasks (title, priority) VALUES (%s, %s)",
            (title, request.form.get("priority", "Medium")),
        )
        flash("Task added successfully.", "success")
    return redirect(url_for("index"))


@app.route("/toggle/<int:task_id>", methods=["POST"])
def toggle(task_id):
    query("UPDATE tasks SET done = NOT done WHERE id = %s", (task_id,))
    flash("Task status updated.", "success")
    return redirect(url_for("index"))


@app.route("/edit/<int:task_id>", methods=["GET", "POST"])
def edit(task_id):
    task = query("SELECT * FROM tasks WHERE id = %s", (task_id,), one=True)
    if task is None:
        return render_template("404.html"), 404
    if request.method == "POST":
        title, error = validate(request.form.get("title"), request.form.get("priority"))
        if error:
            flash(error, "error")
            return render_template("edit.html", task=task, priorities=PRIORITIES)
        query(
            "UPDATE tasks SET title = %s, priority = %s WHERE id = %s",
            (title, request.form.get("priority"), task_id),
        )
        flash("Task updated successfully.", "success")
        return redirect(url_for("index"))
    return render_template("edit.html", task=task, priorities=PRIORITIES)


@app.route("/delete/<int:task_id>", methods=["POST"])
def delete(task_id):
    query("DELETE FROM tasks WHERE id = %s", (task_id,))
    flash("Task deleted.", "success")
    return redirect(url_for("index"))


@app.route("/clear-completed", methods=["POST"])
def clear_completed():
    query("DELETE FROM tasks WHERE done = TRUE")
    flash("Completed tasks cleared.", "success")
    return redirect(url_for("index"))


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/health")
def health():
    try:
        query("SELECT 1", one=True)
        return jsonify(status="ok", database="connected")
    except Exception:  # noqa: BLE001
        return jsonify(status="error", database="unreachable"), 503


@app.errorhandler(404)
def not_found(_e):
    return render_template("404.html"), 404


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
