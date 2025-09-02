from flask import Flask, render_template, request, redirect, session, url_for
from pymongo import MongoClient
from bson.objectid import ObjectId
import io, contextlib

app = Flask(__name__)
app.secret_key = "your_secret_key"

# MongoDB 연결
client = MongoClient("mongodb://localhost:27017")
db = client.coding_game

# -----------------------------
# 회원가입
# -----------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        age = int(request.form["age"])
        username = request.form["username"]
        password = request.form["password"]

        if db.users.find_one({"username": username}):
            return "이미 존재하는 아이디입니다."

        db.users.insert_one({
            "name": name,
            "age": age,
            "username": username,
            "password": password,
            "score": 1000
        })
        return redirect(url_for("login"))

    return render_template("index.html")

# -----------------------------
# 로그인
# -----------------------------
@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        user = db.users.find_one({"username": username, "password": password})
        if user:
            session["user"] = str(user["_id"])
            return redirect(url_for("lobby"))
        else:
            return "로그인 실패"
    return render_template("index.html")

# -----------------------------
# 게임 로비 / 문제 제출
# -----------------------------
@app.route("/lobby", methods=["GET", "POST"])
def lobby():
    if "user" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        problem_id = request.form["problem_id"]
        user_code = request.form["code"]
        result = grade_code(problem_id, user_code)
        return f"채점 결과: {'정답' if result else '오답'}"

    problems = list(db.problems.find())
    return render_template("lobby.html", problems=problems)

# -----------------------------
# 채점기 (Python 코드만)
# -----------------------------
def grade_code(problem_id, user_code):
    problem = db.problems.find_one({"_id": ObjectId(problem_id)})
    for test in problem["tests"]:
        try:
            input_data = io.StringIO(test["input"])
            output_data = io.StringIO()
            with contextlib.redirect_stdout(output_data):
                with contextlib.redirect_stdin(input_data):
                    exec(user_code, {})
            if output_data.getvalue().strip() != test["output"].strip():
                return False
        except Exception:
            return False
    return True

# -----------------------------
# 점수 랭킹
# -----------------------------
@app.route("/ranking")
def ranking():
    users = list(db.users.find().sort("score", -1))
    return render_template("ranking.html", users=users)

# -----------------------------
# 로그아웃
# -----------------------------
@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True)
