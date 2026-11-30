import os, sqlite3
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, g
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "campus_resale.db")
UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-for-production")
app.config["UPLOAD_FOLDER"] = UPLOAD_DIR
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
os.makedirs(UPLOAD_DIR, exist_ok=True)

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(_error):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
      college TEXT NOT NULL, password TEXT NOT NULL,
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS products (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL, title TEXT NOT NULL,
      description TEXT NOT NULL, category TEXT NOT NULL,
      item_type TEXT NOT NULL DEFAULT 'Sell',
      price REAL NOT NULL, condition TEXT NOT NULL,
      image TEXT, status TEXT NOT NULL DEFAULT 'Available',
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(user_id) REFERENCES users(id)
    );
    CREATE TABLE IF NOT EXISTS reviews (
      id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER NOT NULL,
      user_id INTEGER NOT NULL, rating INTEGER NOT NULL,
      comment TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(product_id) REFERENCES products(id),
      FOREIGN KEY(user_id) REFERENCES users(id)
    );
    CREATE TABLE IF NOT EXISTS reports (
      id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER NOT NULL,
      user_id INTEGER NOT NULL, reason TEXT NOT NULL,
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    # Demo data makes the first launch useful.
    count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if count == 0:
        conn.execute("INSERT INTO users(name,email,college,password) VALUES(?,?,?,?)",
                     ("Campus Demo Seller", "demo@college.edu", "Demo College",
                      generate_password_hash("demo123")))
        uid = conn.execute("SELECT id FROM users WHERE email='demo@college.edu'").fetchone()[0]
        samples = [
            ("Engineering Mathematics Textbook", "Good condition textbook. Useful for first-year students.", "Books", "Sell", 250, "Good"),
            ("Scientific Calculator", "Fully working calculator, lightly used.", "Electronics", "Sell", 450, "Like New"),
            ("Engineering Drawing Kit", "Complete drawing kit for practical sessions.", "Stationery", "Rent", 50, "Good"),
            ("Hostel Study Lamp", "LED study lamp. Pickup near the campus library.", "Hostel", "Sell", 180, "Good"),
        ]
        conn.executemany("""INSERT INTO products(user_id,title,description,category,item_type,price,condition)
                            VALUES(?,?,?,?,?,?,?)""", [(uid, *p) for p in samples])
    conn.commit()
    conn.close()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    item_type = request.args.get("type", "").strip()
    sql = """SELECT products.*, users.name AS seller, users.college
             FROM products JOIN users ON users.id=products.user_id
             WHERE products.status='Available'"""
    params = []
    if q:
        sql += " AND (products.title LIKE ? OR products.description LIKE ?)"
        params += [f"%{q}%", f"%{q}%"]
    if category:
        sql += " AND products.category=?"; params.append(category)
    if item_type in ("Sell", "Rent"):
        sql += " AND products.item_type=?"; params.append(item_type)
    sql += " ORDER BY products.created_at DESC"
    products = db().execute(sql, params).fetchall()
    return render_template("index.html", products=products, q=q, category=category, item_type=item_type)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        college = request.form.get("college", "").strip()
        password = request.form.get("password", "")
        # Demo verification rule: require a college-style email address.
        if not name or not email or not college or len(password) < 6:
            flash("Complete every field. Password must contain at least 6 characters.", "danger")
        elif "@" not in email or "." not in email.split("@")[-1]:
            flash("Enter a valid college email address.", "danger")
        else:
            try:
                db().execute("INSERT INTO users(name,email,college,password) VALUES(?,?,?,?)",
                             (name, email, college, generate_password_hash(password)))
                db().commit()
                flash("Account created. You can now log in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("This email is already registered.", "danger")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = db().execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password"], request.form.get("password", "")):
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            flash(f"Welcome, {user['name']}!", "success")
            return redirect(url_for("index"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))

@app.route("/sell", methods=["GET", "POST"])
@login_required
def sell():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "")
        item_type = request.form.get("item_type", "Sell")
        condition = request.form.get("condition", "Good")
        try:
            price = float(request.form.get("price", ""))
            if price < 0: raise ValueError()
        except ValueError:
            flash("Enter a valid non-negative price.", "danger")
            return redirect(url_for("sell"))
        if not title or not description:
            flash("Title and description are required.", "danger")
            return redirect(url_for("sell"))
        image_name = None
        uploaded = request.files.get("image")
        if uploaded and uploaded.filename:
            if not allowed_file(uploaded.filename):
                flash("Image must be PNG, JPG, JPEG, WEBP or GIF.", "danger")
                return redirect(url_for("sell"))
            image_name = secure_filename(uploaded.filename)
            stem, ext = os.path.splitext(image_name)
            image_name = f"{stem}_{session['user_id']}{ext}"
            uploaded.save(os.path.join(UPLOAD_DIR, image_name))
        db().execute("""INSERT INTO products(user_id,title,description,category,item_type,price,condition,image)
                        VALUES(?,?,?,?,?,?,?,?)""",
                     (session["user_id"], title, description, category, item_type, price, condition, image_name))
        db().commit()
        flash("Your item is now listed on CampusResale.", "success")
        return redirect(url_for("index"))
    return render_template("sell.html")

@app.route("/product/<int:product_id>", methods=["GET", "POST"])
def product_detail(product_id):
    if request.method == "POST":
        if not session.get("user_id"):
            flash("Log in to leave a review or report a listing.", "warning")
            return redirect(url_for("login"))
        action = request.form.get("action")
        if action == "review":
            try: rating = int(request.form.get("rating", "5"))
            except ValueError: rating = 5
            rating = max(1, min(5, rating))
            comment = request.form.get("comment", "").strip()
            if comment:
                db().execute("INSERT INTO reviews(product_id,user_id,rating,comment) VALUES(?,?,?,?)",
                             (product_id, session["user_id"], rating, comment))
                db().commit()
                flash("Review submitted.", "success")
        elif action == "report":
            reason = request.form.get("reason", "").strip()
            if reason:
                db().execute("INSERT INTO reports(product_id,user_id,reason) VALUES(?,?,?)",
                             (product_id, session["user_id"], reason))
                db().commit()
                flash("Listing reported. The campus team can review it.", "info")
        return redirect(url_for("product_detail", product_id=product_id))
    product = db().execute("""SELECT products.*, users.name seller, users.email seller_email, users.college
                              FROM products JOIN users ON users.id=products.user_id WHERE products.id=?""",
                           (product_id,)).fetchone()
    if not product:
        flash("Listing not found.", "danger")
        return redirect(url_for("index"))
    reviews = db().execute("""SELECT reviews.*, users.name FROM reviews JOIN users ON users.id=reviews.user_id
                              WHERE product_id=? ORDER BY reviews.created_at DESC""", (product_id,)).fetchall()
    return render_template("detail.html", product=product, reviews=reviews)

@app.route("/my-listings")
@login_required
def my_listings():
    products = db().execute("SELECT * FROM products WHERE user_id=? ORDER BY created_at DESC",
                            (session["user_id"],)).fetchall()
    return render_template("my_listings.html", products=products)

@app.route("/mark-traded/<int:product_id>", methods=["POST"])
@login_required
def mark_traded(product_id):
    db().execute("UPDATE products SET status='Traded' WHERE id=? AND user_id=?",
                 (product_id, session["user_id"]))
    db().commit()
    flash("Listing marked as traded.", "success")
    return redirect(url_for("my_listings"))

@app.errorhandler(413)
def too_large(_):
    flash("Image is too large. Maximum upload size is 5 MB.", "danger")
    return redirect(url_for("sell"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
