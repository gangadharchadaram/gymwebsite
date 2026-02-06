from flask import send_file
import csv
from flask import Flask, render_template, request, redirect, session
import sqlite3

app = Flask(__name__)
app.secret_key = "gym_secret_key"

# ---------- Database Setup ----------
def get_db():
    return sqlite3.connect("gym.db")

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            phone TEXT,
            plan TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

# ---------- Home / Register ----------
@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        phone = request.form["phone"]
        plan = request.form["plan"]

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO members (name, email, phone, plan) VALUES (?, ?, ?, ?)",
            (name, email, phone, plan)
        )
        conn.commit()
        conn.close()

        # Show success message after submit
        return render_template("index.html", success=True)

    return render_template("index.html", success=False)

# ---------- Admin Login ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == "supriya" and password == "supriya123":
            session["admin"] = True
            return redirect("/dashboard")
        else:
            error = "Invalid username or password"

    return render_template("login.html", error=error)


# ---------- Dashboard ----------
@app.route("/dashboard")
def dashboard():
    if not session.get("admin"):
        return redirect("/login")

    search = request.args.get("search", "")

    conn = get_db()
    cursor = conn.cursor()

    # Search Query
    if search:
        cursor.execute("""
            SELECT * FROM members
            WHERE name LIKE ? OR email LIKE ? OR phone LIKE ? OR plan LIKE ?
        """, (f"%{search}%", f"%{search}%", f"%{search}%", f"%{search}%"))
    else:
        cursor.execute("SELECT * FROM members")

    members = cursor.fetchall()

    # Dashboard Stats
    cursor.execute("SELECT COUNT(*) FROM members")
    total_members = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM members WHERE plan='Basic'")
    basic_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM members WHERE plan='Premium'")
    premium_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM members WHERE plan='Elite'")
    elite_count = cursor.fetchone()[0]

    conn.close()

    return render_template(
        "dashboard.html",
        members=members,
        total=total_members,
        basic=basic_count,
        premium=premium_count,
        elite=elite_count,
        search=search
    )


# ---------- Logout ----------
@app.route("/logout")
def logout():
    session.pop("admin", None)
    return redirect("/login")

@app.route("/delete/<int:id>")
def delete_member(id):
    if not session.get("admin"):
        return redirect("/login")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM members WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/dashboard")

@app.route("/export")
def export():
    if not session.get("admin"):
        return redirect("/login")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM members")
    rows = cursor.fetchall()
    conn.close()

    file_path = "members.csv"

    with open(file_path, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["ID", "Name", "Email", "Phone", "Plan"])
        writer.writerows(rows)

    return send_file(file_path, as_attachment=True)


# ---------- Run App ----------
if __name__ == "__main__":
    app.run(debug=True)
