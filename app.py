from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
from datetime import datetime, date
import numpy as np
import requests
from sklearn.linear_model import LinearRegression
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "claritysecret"


# ---------------- DATABASE ---------------- #

def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cursor = conn.cursor()

    # Users
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        email TEXT UNIQUE,
        password TEXT
    )
    """)

    # Test Results
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS results(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        score INTEGER,
        level TEXT,
        date TEXT
    )
    """)

    # Mood Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS mood(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        mood TEXT,
        day TEXT
    )
    """)

    conn.commit()
    conn.close()


init_db()


# ---------------- AI PREDICTION ---------------- #

def predict_stress(scores):
    if len(scores) < 2:
        return "Not enough data"

    try:
        X = np.array(range(len(scores))).reshape(-1,1)
        y = np.array(scores)

        model = LinearRegression()
        model.fit(X,y)

        predicted_score = model.predict([[len(scores)]])[0]

        if predicted_score <= 30:
            level = "Low"
        elif predicted_score <= 70:
            level = "Moderate"
        else:
            level = "High"

        return f"{round(predicted_score,1)} ({level})"

    except:
        return "Prediction Error"


# ---------------- HOME ---------------- #

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/sign")
def sign():
    return render_template("sign.html")


# ---------------- LOGIN ---------------- #

@app.route("/login", methods=["POST"])
def login():

    email = request.form["email"]
    password = request.form["password"]

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users WHERE email=?", (email,))
    user = cursor.fetchone()
    conn.close()

    if user and check_password_hash(user["password"], password):
        session["user"] = user["username"]
        return redirect(url_for("home"))
    else:
        return redirect(url_for("sign"))


# ---------------- LOGOUT ---------------- #

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# ---------------- SIGNUP ---------------- #

@app.route("/signup", methods=["GET", "POST"])
def signup():

    error = None

    if request.method == "POST":

        username = request.form["username"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM users WHERE email=?", (email,))
        existing = cursor.fetchone()

        if existing:
            error = "Email already registered"
        else:
            cursor.execute(
                "INSERT INTO users(username,email,password) VALUES(?,?,?)",
                (username, email, password)
            )
            conn.commit()
            conn.close()
            return redirect(url_for("sign"))

        conn.close()

    return render_template("signup.html", error=error)





# ---------------- TEST ---------------- #

@app.route("/test")
def test():
    if "user" not in session:
        return redirect(url_for("sign"))
    return render_template("test.html")


# ---------------- RESULT ---------------- #

@app.route("/result", methods=["POST"])
def result():

    if "user" not in session:
        return redirect(url_for("sign"))

    score = sum(int(v) for v in request.form.values())

    if score <= 30:
        level = "Low Overthinking"
    elif score <= 70:
        level = "Moderate Overthinking"
    else:
        level = "High Overthinking"

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO results(username,score,level,date) VALUES(?,?,?,?)",
        (
            session["user"],
            score,
            level,
            datetime.now().strftime("%Y-%m-%d %H:%M")
        )
    )

    conn.commit()
    conn.close()

    return render_template("result.html", score=score, level=level)


# ---------------- PROGRESS ---------------- #

@app.route("/progress")
def progress():

    if "user" not in session:
        return redirect(url_for("sign"))

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT score, level, date FROM results WHERE username=? ORDER BY id",
        (session["user"],)
    )

    rows = cursor.fetchall()

    scores = [row["score"] for row in rows]

    history = [{
        "score": row["score"],
        "level": row["level"],
        "date": row["date"]
    } for row in rows]

    total_tests = len(scores)
    avg_score = int(sum(scores)/total_tests) if total_tests else 0
    change = scores[-1] - scores[-2] if total_tests >= 2 else 0
    streak = total_tests

    conn.close()

    return render_template(
        "progress.html",
        scores=scores,
        total_tests=total_tests,
        avg_score=avg_score,
        change=change,
        streak=streak,
        history=history
    )


# ---------------- DELETE HISTORY ---------------- #

@app.route("/delete_history")
def delete_history():

    if "user" not in session:
        return redirect(url_for("sign"))

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM results WHERE username=?",
        (session["user"],)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("progress"))


# ---------------- MOTIVATION ---------------- #

@app.route("/motivation")
def motivation():

    if "user" not in session:
        return redirect(url_for("sign"))

    try:
        data = requests.get("https://zenquotes.io/api/random").json()
        quote = data[0]["q"]
        author = data[0]["a"]
    except:
        quote = "Stay calm and keep moving forward."
        author = "Clarity AI"

    return render_template("motivation.html", quote=quote, author=author)


# ---------------- OTHER PAGES ---------------- #

@app.route("/quotes")
def quotes():
    return render_template("quotes.html")


@app.route("/affirmations")
def affirmations():
    return render_template("affirmations.html")


@app.route("/stories")
def stories():
    return render_template("stories.html")


@app.route("/breathing")
def breathing():
    return render_template("breathing.html")


@app.route("/relax")
def relax():
    return render_template("relaxation.html")


@app.route("/tools")
def tools():
    return render_template("tools.html")


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/contact')
def contact():
    return render_template('contact.html')


# ---------------- RUN ---------------- #

if __name__ == "__main__":
    app.run(debug=True)