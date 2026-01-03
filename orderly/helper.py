from flask import session, redirect, abort
from cs50 import SQL
from flask import render_template


db = SQL("sqlite:///orderly.db")

def login_required():

    if "user_id" not in session:
        return redirect("/login")

    user = db.execute("SELECT * FROM users WHERE id = ?", session["user_id"])[0]
    if user["role"] != "employee":
        abort(403)
    return user

def manager_required():
    user = db.execute("SELECT * FROM users WHERE id = ?", session["user_id"])[0]
    print("Role:", user["role"])  # exactly 4 spaces inside function
    if user["role"] != "manager":
        abort(403)
    return user
   

def apology(message):
    return render_template("apology.html", message=message)
