from flask import Flask,render_template,request,redirect,url_for,session
from werkzeug.security import generate_password_hash,check_password_hash
import db
import sqlite3
import uuid
app=Flask(__name__)
app.secret_key="super_secret_key_change_this"
def get_db():
    db=sqlite3.connect("database.db")
    db.row_factory=sqlite3.Row
    return db
@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return render_template("index.html")
@app.route("/register",methods=["GET","POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    if request.method=="GET":
        return render_template("register.html")
    username=request.form["username"]
    password=request.form["password"]
    realname=request.form["realname"]
    invite_code=request.form["invite_code"]
    hashed_password=generate_password_hash(password)

    db=get_db()
    code_record=db.execute(
        "SELECT * FROM invite_codes WHERE code=? AND is_used=0", (invite_code,)
    ).fetchone()
    if not code_record:
        return "<h1>Invalid or already used invite code</h1>"
    new_user=db.execute(
        "INSERT INTO users (username, password, realname) VALUES (?, ?, ?)",
               (username, hashed_password, realname)
    )
    new_user_id=new_user.lastrowid
    db.execute(
        "UPDATE invite_codes SET is_used=1, used_by=? WHERE code=?"
        , (new_user_id, invite_code)
    )
    db.commit()
    db.close()
    return render_template("register_success.html")
@app.route("/login",methods=["GET","POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    if request.method=="GET":
        return render_template("login.html")
    username=request.form["username"]
    password=request.form["password"]
    db=get_db()
    user=db.execute(
        "SELECT * FROM users WHERE username=?", (username,)
    ).fetchone()
    db.close()
    if user and check_password_hash(user["password"], password):
        session["user_id"]=user["id"]
        return redirect(url_for("dashboard"))
    return render_template("login_error.html")
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))
    db=get_db()
    user=db.execute(
        "SELECT * FROM users WHERE id=?", (session["user_id"],)
    ).fetchone()
    posts=db.execute(
        "SELECT p.*, u.username FROM posts p JOIN users u ON p.user_id=u.id ORDER BY p.created_at DESC"
    ).fetchall()
    db.close()
    return render_template("dashboard.html", user=user, posts=posts)
@app.route("/logout")
def logout():
    session.pop("user_id", None)
    return redirect(url_for("home"))
@app.route("/admin",methods=["GET","POST"])
def admin():
    db=get_db()
    if request.method=="POST":
        new_code=str(uuid.uuid4())
        db.execute(
            "INSERT INTO invite_codes (code, is_used) VALUES (?, 0)", (new_code,)
        )
        db.commit()
    codes=db.execute(
        "SELECT * FROM invite_codes"
    ).fetchall()
    db.close()
    return render_template("admin.html", codes=codes,new_code=new_code if request.method=="POST" else None)
if __name__=="__main__":
    app.run(debug=True)
