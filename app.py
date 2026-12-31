import os, sqlite3
from datetime import date, datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "expenzrol.db")
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-before-deployment")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS users (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          name TEXT NOT NULL,
          email TEXT NOT NULL UNIQUE,
          password TEXT NOT NULL,
          created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS transactions (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
          kind TEXT NOT NULL CHECK(kind IN ('income','expense')),
          category TEXT NOT NULL,
          amount REAL NOT NULL CHECK(amount > 0),
          note TEXT DEFAULT '',
          txn_date TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS budgets (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
          category TEXT NOT NULL,
          amount REAL NOT NULL CHECK(amount > 0),
          month TEXT NOT NULL,
          UNIQUE(user_id, category, month)
        );
        CREATE TABLE IF NOT EXISTS loans (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
          title TEXT NOT NULL,
          principal REAL NOT NULL,
          annual_rate REAL NOT NULL,
          tenure_months INTEGER NOT NULL,
          start_date TEXT NOT NULL,
          emi REAL NOT NULL,
          paid_installments INTEGER NOT NULL DEFAULT 0
        );
        """)

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

def current_month():
    return date.today().strftime("%Y-%m")

def money(v):
    return f"₹{(v or 0):,.2f}"

@app.context_processor
def inject_globals():
    return {"today": date.today().isoformat(), "money": money, "current_user_name": session.get("name")}

@app.route("/")
def index():
    return redirect(url_for("dashboard") if "user_id" in session else url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 8:
            flash("Enter your name and email, and use a password with at least 8 characters.", "error")
        else:
            try:
                with db() as con:
                    cur = con.execute("INSERT INTO users(name,email,password) VALUES(?,?,?)",
                                      (name, email, generate_password_hash(password)))
                    session["user_id"], session["name"] = cur.lastrowid, name
                flash("Your EXPENZROL account is ready.", "success")
                return redirect(url_for("dashboard"))
            except sqlite3.IntegrityError:
                flash("An account with that email already exists.", "error")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with db() as con:
            user = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password"], password):
            session["user_id"], session["name"] = user["id"], user["name"]
            return redirect(url_for("dashboard"))
        flash("Email or password was not recognised.", "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    uid, month = session["user_id"], current_month()
    with db() as con:
        rows = con.execute("""SELECT kind, SUM(amount) total FROM transactions
                              WHERE user_id=? AND substr(txn_date,1,7)=? GROUP BY kind""", (uid, month)).fetchall()
        recent = con.execute("SELECT * FROM transactions WHERE user_id=? ORDER BY txn_date DESC,id DESC LIMIT 6", (uid,)).fetchall()
        loans = con.execute("SELECT * FROM loans WHERE user_id=?", (uid,)).fetchall()
        budgets = con.execute("""SELECT b.*, COALESCE((SELECT SUM(t.amount) FROM transactions t
                          WHERE t.user_id=b.user_id AND t.kind='expense' AND t.category=b.category
                          AND substr(t.txn_date,1,7)=b.month),0) spent
                          FROM budgets b WHERE b.user_id=? AND b.month=?""", (uid, month)).fetchall()
    totals = {r["kind"]: r["total"] or 0 for r in rows}
    income, expense = totals.get("income", 0), totals.get("expense", 0)
    return render_template("dashboard.html", income=income, expense=expense, balance=income-expense,
                           recent=recent, loans=loans, budgets=budgets, month=month)

@app.route("/transactions", methods=["GET", "POST"])
@login_required
def transactions():
    uid = session["user_id"]
    if request.method == "POST":
        try:
            amount = float(request.form["amount"])
            if amount <= 0: raise ValueError()
            with db() as con:
                con.execute("""INSERT INTO transactions(user_id,kind,category,amount,note,txn_date)
                               VALUES(?,?,?,?,?,?)""",
                            (uid, request.form["kind"], request.form["category"].strip(), amount,
                             request.form.get("note","").strip(), request.form["txn_date"]))
            flash("Transaction saved.", "success")
        except (ValueError, KeyError):
            flash("Please enter a valid amount and transaction details.", "error")
        return redirect(url_for("transactions"))
    with db() as con:
        items = con.execute("SELECT * FROM transactions WHERE user_id=? ORDER BY txn_date DESC,id DESC", (uid,)).fetchall()
    return render_template("transactions.html", items=items)

@app.route("/transactions/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_transaction(item_id):
    with db() as con:
        con.execute("DELETE FROM transactions WHERE id=? AND user_id=?", (item_id, session["user_id"]))
    flash("Transaction deleted.", "success")
    return redirect(url_for("transactions"))

@app.route("/budgets", methods=["GET", "POST"])
@login_required
def budgets():
    uid = session["user_id"]
    if request.method == "POST":
        try:
            amount = float(request.form["amount"])
            if amount <= 0: raise ValueError()
            with db() as con:
                con.execute("""INSERT INTO budgets(user_id,category,amount,month) VALUES(?,?,?,?)
                               ON CONFLICT(user_id,category,month) DO UPDATE SET amount=excluded.amount""",
                            (uid, request.form["category"].strip(), amount, request.form["month"]))
            flash("Budget saved.", "success")
        except (ValueError, KeyError):
            flash("Enter a valid budget amount.", "error")
        return redirect(url_for("budgets"))
    with db() as con:
        items = con.execute("""SELECT b.*, COALESCE((SELECT SUM(t.amount) FROM transactions t
                           WHERE t.user_id=b.user_id AND t.kind='expense' AND t.category=b.category
                           AND substr(t.txn_date,1,7)=b.month),0) spent
                           FROM budgets b WHERE b.user_id=? ORDER BY b.month DESC,b.category""", (uid,)).fetchall()
    return render_template("budgets.html", items=items, month=current_month())

def calculate_emi(principal, annual_rate, months):
    r = annual_rate / 1200
    if r == 0: return principal / months
    return principal * r * (1+r)**months / ((1+r)**months - 1)

@app.route("/emi", methods=["GET", "POST"])
@login_required
def emi():
    result = None
    if request.method == "POST":
        try:
            principal = float(request.form["principal"])
            rate = float(request.form["rate"])
            months = int(request.form["months"])
            if principal <= 0 or rate < 0 or months <= 0 or months > 600: raise ValueError()
            monthly = calculate_emi(principal, rate, months)
            total = monthly * months
            result = {"principal": principal, "rate": rate, "months": months, "emi": monthly,
                      "interest": total-principal, "total": total}
        except (ValueError, KeyError):
            flash("Check the loan amount, interest rate and tenure.", "error")
    return render_template("emi.html", result=result)

@app.route("/loans", methods=["GET", "POST"])
@login_required
def loans():
    uid = session["user_id"]
    if request.method == "POST":
        try:
            principal, rate, months = float(request.form["principal"]), float(request.form["rate"]), int(request.form["months"])
            if principal <= 0 or rate < 0 or months <= 0: raise ValueError()
            monthly = calculate_emi(principal, rate, months)
            with db() as con:
                con.execute("""INSERT INTO loans(user_id,title,principal,annual_rate,tenure_months,start_date,emi)
                               VALUES(?,?,?,?,?,?,?)""",
                            (uid, request.form["title"].strip(), principal, rate, months,
                             request.form["start_date"], monthly))
            flash("Loan added to your tracker.", "success")
        except (ValueError, KeyError):
            flash("Please check the loan details.", "error")
        return redirect(url_for("loans"))
    with db() as con:
        items = con.execute("SELECT * FROM loans WHERE user_id=? ORDER BY start_date DESC", (uid,)).fetchall()
    return render_template("loans.html", items=items)

@app.route("/loans/<int:loan_id>/payment", methods=["POST"])
@login_required
def loan_payment(loan_id):
    with db() as con:
        loan = con.execute("SELECT * FROM loans WHERE id=? AND user_id=?", (loan_id, session["user_id"])).fetchone()
        if loan:
            con.execute("UPDATE loans SET paid_installments=MIN(paid_installments+1,tenure_months) WHERE id=? AND user_id=?",
                        (loan_id, session["user_id"]))
            flash("One EMI marked as paid.", "success")
    return redirect(url_for("loans"))

@app.route("/loans/<int:loan_id>/delete", methods=["POST"])
@login_required
def delete_loan(loan_id):
    with db() as con:
        con.execute("DELETE FROM loans WHERE id=? AND user_id=?", (loan_id, session["user_id"]))
    flash("Loan removed.", "success")
    return redirect(url_for("loans"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
