from flask import Flask, request, redirect, session, jsonify, render_template_string
import sqlite3
from datetime import date
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "medicine-secret-key"

def db():
    conn = sqlite3.connect("medicine.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = db()
    conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, password TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS medicines (id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, dose TEXT, reminder_time TEXT, expiry_date TEXT)")
    conn.commit()
    conn.close()

init_db()

PAGE = """
<h2>{{title}}</h2>
<form method="post">
{% if title == 'Register' %}<input name="name" placeholder="Name" required><br><br>{% endif %}
<input name="email" type="email" placeholder="Email" required><br><br>
<input name="password" type="password" placeholder="Password" required><br><br>
<button>{{title}}</button>
</form>
<p>{{msg}}</p>
<a href="/register">Register</a> | <a href="/login">Login</a>
"""

@app.route("/")
def home():
    return redirect("/dashboard" if "user_id" in session else "/login")

@app.route("/register", methods=["GET", "POST"])
def register():
    msg = ""
    if request.method == "POST":
        try:
            conn = db()
            conn.execute("INSERT INTO users (name,email,password) VALUES (?,?,?)",
                (request.form["name"], request.form["email"], generate_password_hash(request.form["password"])))
            conn.commit(); conn.close()
            return redirect("/login")
        except:
            msg = "Email already registered"
    return render_template_string(PAGE, title="Register", msg=msg)

@app.route("/login", methods=["GET", "POST"])
def login():
    msg = ""
    if request.method == "POST":
        conn = db()
        user = conn.execute("SELECT * FROM users WHERE email=?", (request.form["email"],)).fetchone()
        conn.close()
        if user and check_password_hash(user["password"], request.form["password"]):
            session["user_id"] = user["id"]
            return redirect("/dashboard")
        msg = "Wrong email or password"
    return render_template_string(PAGE, title="Login", msg=msg)

@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if "user_id" not in session:
        return redirect("/login")
    conn = db()
    if request.method == "POST":
        conn.execute("INSERT INTO medicines (user_id,name,dose,reminder_time,expiry_date) VALUES (?,?,?,?,?)",
            (session["user_id"], request.form["name"], request.form["dose"], request.form["reminder_time"], request.form["expiry_date"]))
        conn.commit()
    meds = conn.execute("SELECT * FROM medicines WHERE user_id=?", (session["user_id"],)).fetchall()
    conn.close()

    html = "<h2>Medicine Reminder and Expiry Alert</h2>"
    html += """<form method="post">
    <input name="name" placeholder="Medicine name" required>
    <input name="dose" placeholder="Dose e.g. 1 tablet" required>
    <input name="reminder_time" type="time" required>
    <input name="expiry_date" type="date" required>
    <button>Add Medicine</button></form><hr>"""

    today = date.today()
    for m in meds:
        expiry = date.fromisoformat(m["expiry_date"])
        days = (expiry - today).days
        if days < 0:
            alert = "<b style='color:red'>EXPIRED</b>"
        elif days <= 30:
            alert = f"<b style='color:orange'>Expiring soon: {days} days left</b>"
        else:
            alert = "<b style='color:green'>Safe</b>"
        html += f"<p><b>{m['name']}</b> - {m['dose']} - Reminder: {m['reminder_time']} - Expiry: {m['expiry_date']} - {alert} <a href='/delete/{m['id']}'>Delete</a></p>"

    html += "<br><a href='/logout'>Logout</a>"
    return html

@app.route("/delete/<int:id>")
def delete(id):
    if "user_id" in session:
        conn = db()
        conn.execute("DELETE FROM medicines WHERE id=? AND user_id=?", (id, session["user_id"]))
        conn.commit(); conn.close()
    return redirect("/dashboard")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/api/medicines", methods=["GET", "POST"])
def api_medicines():
    conn = db()
    if request.method == "POST":
        data = request.get_json()
        conn.execute("INSERT INTO medicines (user_id,name,dose,reminder_time,expiry_date) VALUES (1,?,?,?,?)",
            (data["name"], data["dose"], data["reminder_time"], data["expiry_date"]))
        conn.commit()
    meds = conn.execute("SELECT * FROM medicines").fetchall()
    conn.close()
    return jsonify([dict(m) for m in meds])

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
