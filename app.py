from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from datetime import datetime, timedelta
from repository import Repository
from db import init_db
from utils.security import verify_password, create_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = "change-this-in-production"  # set a secure random key
repo = Repository()
init_db(repo)

# ---------- helpers ----------
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login", next=request.path))
        return f(*args, **kwargs)
    return wrapper

def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        u = session.get("user")
        if not u or not u.get("is_admin"):
            abort(403)
        return f(*args, **kwargs)
    return wrapper

def current_user():
    return session.get("user")

# ---------- routes ----------
@app.route("/")
def index():
    if "user" in session:
        return redirect(url_for("books"))
    return redirect(url_for("login"))

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username","").strip()
        password = request.form.get("password","")
        row = repo.get_user_by_username(username)
        if not row:
            flash("Nepostojeći korisnik.", "danger")
        else:
            user_id, uname, phash, psalt, is_admin = row
            if verify_password(password, phash, psalt):
                session["user"] = {"id": user_id, "username": uname, "is_admin": bool(is_admin)}
                flash(f"Dobrodošli, {uname}!", "success")
                return redirect(request.args.get("next") or url_for("books"))
            else:
                flash("Pogrešna šifra.", "danger")
    return render_template("login.html", user=current_user())

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username","").strip()
        p1 = request.form.get("password","")
        p2 = request.form.get("password2","")
        # strong password min 6 + upper/lower/digit/special
        import re
        def strong(p: str):
            if len(p) < 6: return False, "Šifra mora imati najmanje 6 znakova."
            if not re.search(r"[A-Z]", p): return False, "Mora sadržati bar jedno VELIKO slovo."
            if not re.search(r"[a-z]", p): return False, "Mora sadržati bar jedno malo slovo."
            if not re.search(r"[0-9]", p): return False, "Mora sadržati bar jednu cifru."
            if not re.search(r"[^A-Za-z0-9]", p): return False, "Mora sadržati bar jedan specijalni znak."
            return True, ""
        if len(username) < 3:
            flash("Username mora imati bar 3 znaka.", "danger")
        elif repo.get_user_by_username(username):
            flash("Username je zauzet.", "danger")
        else:
            ok,msg = strong(p1)
            if not ok:
                flash(msg, "danger")
            elif p1 != p2:
                flash("Šifre se ne poklapaju.", "danger")
            else:
                h,s = create_password_hash(p1)
                repo.create_user(username, h, s, False)
                flash("Nalog kreiran. Sada se prijavite.", "success")
                return redirect(url_for("login"))
    return render_template("register.html", user=current_user())

@app.route("/logout")
def logout():
    session.clear()
    flash("Odjavljeni ste.", "info")
    return redirect(url_for("login"))

@app.route("/books")
@login_required
def books():
    q = request.args.get("q","").strip()
    genre = request.args.get("genre","").strip() or None
    rows = repo.search_books(q, None if genre in (None,"","(All)") else genre)
    genres = [g[1] for g in repo.list_genres()]
    return render_template("books.html", rows=rows, q=q, genre=genre or "(All)", genres=genres, user=current_user())

@app.route("/books/add", methods=["GET","POST"])
@admin_required
def add_book():
    if request.method == "POST":
        t = request.form.get("title","").strip()
        a = request.form.get("author","").strip()
        g = request.form.get("genre","").strip() or None
        y = int(request.form.get("year") or 0)
        i = request.form.get("isbn","").strip()
        tot = int(request.form.get("total") or 1)
        if not t or not a:
            flash("Naslov i autor su obavezni.", "danger")
        else:
            repo.add_book(t,a,g,y,i,tot)
            flash("Knjiga dodata.", "success")
            return redirect(url_for("books"))
    return render_template("book_form.html", mode="add", data={}, user=current_user())

@app.route("/books/<int:book_id>/edit", methods=["GET","POST"])
@admin_required
def edit_book(book_id):
    # fetch single book via search by id
    rows = [r for r in repo.search_books() if r[0] == book_id]
    if not rows: abort(404)
    b = rows[0]
    if request.method == "POST":
        t = request.form.get("title","").strip()
        a = request.form.get("author","").strip()
        g = request.form.get("genre","").strip() or None
        y = int(request.form.get("year") or 0)
        i = request.form.get("isbn","").strip()
        tot = int(request.form.get("total") or 1)
        if not t or not a:
            flash("Naslov i autor su obavezni.", "danger")
        else:
            repo.update_book(book_id, t,a,g,y,i,tot)
            flash("Knjiga izmenjena.", "success")
            return redirect(url_for("books"))
    data = {"id": b[0], "title": b[1], "author": b[2], "genre": b[3], "year": b[4], "isbn": b[5], "total": b[6]}
    return render_template("book_form.html", mode="edit", data=data, user=current_user())

@app.route("/books/<int:book_id>/delete", methods=["POST"])
@admin_required
def delete_book(book_id):
    if repo.book_has_active_loans(book_id):
        flash("Knjiga ima aktivne pozajmice i ne može biti obrisana.", "danger")
        return redirect(url_for("books"))
    repo.delete_book(book_id)
    flash("Knjiga obrisana.", "success")
    return redirect(url_for("books"))

@app.route("/loans/borrow/<int:book_id>", methods=["POST"])
@login_required
def borrow(book_id):
    u = current_user()
    try:
        repo.loan_book(u["id"], book_id)
        flash("Knjiga iznajmljena.", "success")
    except Exception as e:
        flash(str(e), "danger")
    return redirect(url_for("books"))

@app.route("/loans/my")
@login_required
def my_loans():
    u = current_user()
    rows = repo.list_user_loans(u["id"])
    now = datetime.utcnow().isoformat()
    return render_template("loans.html", rows=rows, now=now, user=u, mine=True)

@app.route("/loans/return/<int:loan_id>", methods=["POST"])
@login_required
def return_loan(loan_id):
    try:
        repo.return_book(loan_id)
        flash("Knjiga vraćena.", "success")
    except Exception as e:
        flash(str(e), "danger")
    return redirect(url_for("my_loans"))

@app.route("/stats")
@login_required
def stats():
    s = repo.stats()
    return render_template("stats.html", s=s, user=current_user())

# Admin overview of active loans
@app.route("/loans")
@admin_required
def loans_admin():
    rows = repo.list_active_loans()
    now = datetime.utcnow().isoformat()
    return render_template("loans.html", rows=rows, now=now, user=current_user(), mine=False)

if __name__ == "__main__":
    app.run(debug=True)
