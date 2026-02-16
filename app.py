from flask import Flask, render_template, request, redirect, url_for, send_file, abort
import sqlite3, os
from werkzeug.utils import secure_filename

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(UPLOAD_DIR, "users.db")
UPLOAD_DIR = os.path.join(APP_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__)

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        firstname TEXT NOT NULL,
        lastname TEXT NOT NULL,
        email TEXT NOT NULL,
        address TEXT NOT NULL,
        uploaded_filename TEXT,
        word_count INTEGER
    )
    """)
    conn.commit()
    conn.close()

init_db()

@app.route("/")
def register_page():
    return render_template("register.html")

@app.route("/register", methods=["POST"])
def register():
    data = request.form
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    try:
        c.execute("""INSERT INTO users (username, password, firstname, lastname, email, address)
                     VALUES (?, ?, ?, ?, ?, ?)""",
                  (data["username"], data["password"],
                   data["firstname"], data["lastname"],
                   data["email"], data["address"]))
        conn.commit()
    except:
        conn.close()
        return "Username already exists."
    conn.close()
    return redirect(url_for("profile", username=data["username"]))

@app.route("/profile/<username>")
def profile(username):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=?", (username,))
    user = c.fetchone()
    conn.close()
    return render_template("profile.html", user=user)

@app.route("/relogin")
def relogin_page():
    return render_template("relogin.html")

@app.route("/relogin", methods=["POST"])
def relogin():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT password FROM users WHERE username=?", (request.form["username"],))
    row = c.fetchone()
    conn.close()
    if not row or row[0] != request.form["password"]:
        return "Invalid login."
    return redirect(url_for("profile", username=request.form["username"]))

@app.route("/upload/<username>", methods=["POST"])
def upload(username):
    file = request.files["file"]
    filename = secure_filename(file.filename)
    if filename.lower() != "limerick.txt":
        return "Upload Limerick.txt only."

    path = os.path.join(UPLOAD_DIR, username + "_" + filename)
    file.save(path)

    with open(path) as f:
        word_count = len(f.read().split())

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE users SET uploaded_filename=?, word_count=? WHERE username=?",
              (filename, word_count, username))
    conn.commit()
    conn.close()

    return redirect(url_for("profile", username=username))

@app.route("/download/<username>")
def download(username):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT uploaded_filename FROM users WHERE username=?", (username,))
    file = c.fetchone()
    conn.close()
    if not file or not file[0]:
        return "No file uploaded."
    return send_file(os.path.join(UPLOAD_DIR, username + "_" + file[0]), as_attachment=True)

application = app
