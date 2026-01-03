from flask import Flask, render_template, request, redirect, session
from flask_session import Session
from cs50 import SQL
from werkzeug.security import generate_password_hash, check_password_hash
from helper import login_required, manager_required, apology
from flask import make_response, request
from weasyprint import HTML


app = Flask (__name__)

app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

db = SQL("sqlite:///orderly.db")

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/login", methods=["GET","POST"])
def login():
    session.clear()

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if not username or not password:
            return apology("Missing username or password")

        rows = db.execute("SELECT * FROM users WHERE username = ?", username)

        if len(rows) != 1 or not check_password_hash(rows[0]["hash"], password):
            return apology("Invalid username or password")

        session["user_id"] = rows[0]["id"]


        if rows[0]["role"] == "employee":
            return redirect("/add_order")
        else:
            return redirect("/dashboard")   
    else:
        return render_template("login.html")
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        place_name = request.form.get("place_name")
        role = request.form.get("role")

        if not username or not password or not place_name or not role:
            return apology("Missing fields")

        hash_pw = generate_password_hash(password)

        try:
            db.execute(
                "INSERT INTO users (username, hash, place_name, role) VALUES (?, ?, ?, ?)",
                username, hash_pw, place_name, role
            )
        except:
            return apology("Username already exists")

        return redirect("/login")

    return render_template("register.html")


@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    user = manager_required()


    selected_date = request.args.get("date")

    if request.method == "POST":
        emp_name = request.form.get("emp_name")
        emp_password = request.form.get("emp_password")

        if not emp_name or not emp_password:
            return apology("must have username and password")

        hash_pw = generate_password_hash(emp_password)

        try:
            db.execute(
                "INSERT INTO users (username, hash, place_name) VALUES (?, ?, ?)",
                emp_name, hash_pw, user["place_name"]
            )
        except:
            return apology("username already exists")

        return redirect("/dashboard")


    employees = db.execute(
        "SELECT * FROM users WHERE role = 'employee' AND place_name = ?",
        user["place_name"]
    )


    if selected_date:
        orders = db.execute("""
            SELECT orders.id,
                orders.title,
                orders.department,
                orders.description,
                orders.created_at,
                users.username
            FROM orders
            JOIN users ON orders.user_id = users.id
            WHERE users.place_name = ?
            AND DATE(orders.created_at) = ?
            ORDER BY orders.created_at DESC
        """, user["place_name"], selected_date)
    else:
        orders = db.execute("""
            SELECT orders.id,
                orders.title,
                orders.department,
                orders.description,
                orders.created_at,
                users.username
            FROM orders
            JOIN users ON orders.user_id = users.id
            WHERE users.place_name = ?
            ORDER BY orders.created_at DESC
        """, user["place_name"])

    return render_template(
        "dashboard.html",
        user=user,
        employees=employees,
        orders=orders,
        selected_date=selected_date
    )

@app.route("/add_order", methods=["GET", "POST"])
def add_order():
    user = login_required()

    if request.method == "POST":
        department = request.form.get("department")
        order_title = request.form.get("order_title")
        description = request.form.get("description")

        if not order_title:
            return apology("Order title required")

        db.execute(
            "INSERT INTO orders (user_id, department, title, description) VALUES (?, ?, ?, ?)",
            user["id"], department, order_title, description
        )

        return redirect("/add_order")


    orders = db.execute("SELECT * FROM orders WHERE user_id = ?", user["id"])
    return render_template("add_order.html", user=user, orders=orders)




@app.route("/print-orders")
def print_orders():

    user = manager_required()


    if user["role"].strip().lower() != "manager":
        return abort(403)

    selected_date = request.args.get("date")
    if not selected_date:
        return apology("date required")

    orders = db.execute("""
        SELECT orders.id,
               orders.title,
               orders.department,
               orders.description,
               orders.created_at,
               users.username
        FROM orders
        JOIN users ON orders.user_id = users.id
        WHERE users.place_name = ?
        AND DATE(orders.created_at) = ?
        ORDER BY orders.created_at DESC
    """, user["place_name"], selected_date)

    html = render_template(
        "order_pdf.html",
        orders=orders,
        manager_name=user["username"],
        store_name=user["place_name"],
        selected_date=selected_date
    )

    pdf = HTML(string=html).write_pdf()

    response = make_response(pdf)
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = "inline; filename=orders.pdf"

    return response


@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")




if __name__ =="__main__":
    app.run(debug=True)









