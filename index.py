"""
Paws & Clover — Full-Stack Boutique Pet Store Backend (Flask + SQL)
Deployable directly to Vercel (@vercel/python) or run locally.
"""

import os
import re
import secrets
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory, session
from werkzeug.security import check_password_hash, generate_password_hash

from api.db import DBConnection, get_dialect
from api.schema import init_db

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

load_dotenv(BASE_DIR / ".env")

app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path="/static")
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY") or "dev-paws-and-clover-change-in-prod"
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Ensure schema and seed data exist on cold start
_db_ready = False


def ensure_db() -> None:
    global _db_ready
    if not _db_ready:
        init_db()
        _db_ready = True


@app.before_request
def before_any_request():
    ensure_db()


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _slugify(value: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return s or f"product-{secrets.token_hex(3)}"


def _current_user() -> dict | None:
    uid = session.get("user_id")
    if not uid:
        return None
    with DBConnection() as db:
        return db.fetchone(
            "SELECT id, name, email, role, phone, address, created_at FROM users WHERE id = ?",
            (uid,),
        )


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = _current_user()
        if not user:
            return jsonify({"error": "Please sign in to continue."}), 401
        return fn(user, *args, **kwargs)
    return wrapper


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = _current_user()
        if not user:
            return jsonify({"error": "Authentication required."}), 401
        if user["role"] != "admin":
            return jsonify({"error": "Admin access required."}), 403
        return fn(user, *args, **kwargs)
    return wrapper


def _valid_email(email: str) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email))


# ------------------------------------------------------------------
# Static Page Routes (for local Flask server; Vercel serves /static)
# ------------------------------------------------------------------
@app.route("/")
def serve_home():
    return send_from_directory(str(STATIC_DIR), "index.html")


@app.route("/dashboard")
@app.route("/dashboard.html")
def serve_dashboard():
    return send_from_directory(str(STATIC_DIR), "dashboard.html")


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "database": get_dialect(), "store": "Paws & Clover"})


# ------------------------------------------------------------------
# Authentication & Profile
# ------------------------------------------------------------------
@app.route("/api/auth/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    phone = (data.get("phone") or "").strip()
    address = (data.get("address") or "").strip()

    if len(name) < 2:
        return jsonify({"error": "Please enter your full name."}), 400
    if not _valid_email(email):
        return jsonify({"error": "Please enter a valid email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters."}), 400

    with DBConnection() as db:
        existing = db.fetchone("SELECT id FROM users WHERE email = ?", (email,))
        if existing:
            return jsonify({"error": "An account with this email already exists."}), 409
        uid = db.insert_returning_id(
            """INSERT INTO users (name, email, password_hash, role, phone, address, created_at)
               VALUES (?, ?, ?, 'customer', ?, ?, ?)""",
            (name, email, generate_password_hash(password), phone, address, _now_iso()),
        )
        user = db.fetchone(
            "SELECT id, name, email, role, phone, address, created_at FROM users WHERE id = ?",
            (uid,),
        )

    session["user_id"] = user["id"]
    return jsonify({"user": user}), 201


@app.route("/api/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    with DBConnection() as db:
        user = db.fetchone("SELECT * FROM users WHERE email = ?", (email,))
        if not user or not check_password_hash(user["password_hash"], password):
            return jsonify({"error": "Invalid email or password."}), 401

    session["user_id"] = user["id"]
    safe_user = {k: user[k] for k in ("id", "name", "email", "role", "phone", "address", "created_at")}
    return jsonify({"user": safe_user})


@app.route("/api/auth/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"ok": True})


@app.route("/api/auth/me")
def me():
    return jsonify({"user": _current_user()})


@app.route("/api/auth/profile", methods=["PUT"])
@login_required
def update_profile(user):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or user["name"]).strip()
    phone = (data.get("phone") or "").strip()
    address = (data.get("address") or "").strip()
    if len(name) < 2:
        return jsonify({"error": "Name cannot be empty."}), 400
    with DBConnection() as db:
        db.execute(
            "UPDATE users SET name = ?, phone = ?, address = ? WHERE id = ?",
            (name, phone, address, user["id"]),
        )
        updated = db.fetchone(
            "SELECT id, name, email, role, phone, address, created_at FROM users WHERE id = ?",
            (user["id"],),
        )
    return jsonify({"user": updated})


# ------------------------------------------------------------------
# Products & Reviews
# ------------------------------------------------------------------
def _attach_ratings(db: DBConnection, products: list[dict]) -> list[dict]:
    if not products:
        return products
    rows = db.fetchall(
        "SELECT product_id, AVG(rating) AS avg_rating, COUNT(*) AS review_count FROM reviews GROUP BY product_id"
    )
    rating_map = {r["product_id"]: (round(float(r["avg_rating"]), 1), int(r["review_count"])) for r in rows}
    for p in products:
        avg_r, cnt = rating_map.get(p["id"], (0.0, 0))
        p["avg_rating"] = avg_r
        p["review_count"] = cnt
    return products


@app.route("/api/products")
def list_products():
    q = (request.args.get("q") or "").strip().lower()
    category = (request.args.get("category") or "").strip()
    pet_type = (request.args.get("pet_type") or "").strip()
    in_stock = request.args.get("in_stock") == "true"
    max_price = request.args.get("max_price", type=float)
    sort = request.args.get("sort") or "featured"

    clauses = ["1=1"]
    params: list = []

    if q:
        clauses.append("(LOWER(name) LIKE ? OR LOWER(description) LIKE ? OR LOWER(category) LIKE ? OR LOWER(pet_type) LIKE ?)")
        like = f"%{q}%"
        params.extend([like, like, like, like])
    if category and category != "All":
        clauses.append("category = ?")
        params.append(category)
    if pet_type and pet_type != "All":
        clauses.append("pet_type = ?")
        params.append(pet_type)
    if in_stock:
        clauses.append("stock > 0")
    if max_price is not None and max_price > 0:
        clauses.append("price <= ?")
        params.append(max_price)

    order_map = {
        "featured": "id ASC",
        "price_asc": "price ASC",
        "price_desc": "price DESC",
        "newest": "id DESC",
    }
    order_sql = order_map.get(sort, "id ASC")

    with DBConnection() as db:
        products = db.fetchall(
            f"SELECT * FROM products WHERE {' AND '.join(clauses)} ORDER BY {order_sql}",
            params,
        )
        _attach_ratings(db, products)
        cats = [r["category"] for r in db.fetchall("SELECT DISTINCT category FROM products ORDER BY category")]
        pet_types = [r["pet_type"] for r in db.fetchall("SELECT DISTINCT pet_type FROM products ORDER BY pet_type")]

    return jsonify({"products": products, "categories": cats, "pet_types": pet_types})


@app.route("/api/products/<int:product_id>")
def get_product(product_id: int):
    with DBConnection() as db:
        product = db.fetchone("SELECT * FROM products WHERE id = ?", (product_id,))
        if not product:
            return jsonify({"error": "Product not found."}), 404
        _attach_ratings(db, [product])
        reviews = db.fetchall(
            "SELECT id, user_name, rating, comment, created_at FROM reviews WHERE product_id = ? ORDER BY id DESC",
            (product_id,),
        )
    product["reviews"] = reviews
    return jsonify({"product": product})


@app.route("/api/products/<int:product_id>/reviews", methods=["POST"])
@login_required
def add_review(user, product_id: int):
    data = request.get_json(silent=True) or {}
    rating = int(data.get("rating") or 0)
    comment = (data.get("comment") or "").strip()
    if rating < 1 or rating > 5:
        return jsonify({"error": "Rating must be between 1 and 5."}), 400
    if len(comment) < 4:
        return jsonify({"error": "Please write a short review (at least 4 characters)."}), 400

    with DBConnection() as db:
        product = db.fetchone("SELECT id FROM products WHERE id = ?", (product_id,))
        if not product:
            return jsonify({"error": "Product not found."}), 404
        rid = db.insert_returning_id(
            """INSERT INTO reviews (product_id, user_id, user_name, rating, comment, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (product_id, user["id"], user["name"], rating, comment, _now_iso()),
        )
        review = db.fetchone(
            "SELECT id, user_name, rating, comment, created_at FROM reviews WHERE id = ?",
            (rid,),
        )
    return jsonify({"review": review}), 201


# ------------------------------------------------------------------
# Wishlist
# ------------------------------------------------------------------
@app.route("/api/wishlist")
@login_required
def get_wishlist(user):
    with DBConnection() as db:
        items = db.fetchall(
            """SELECT p.* FROM wishlist w
               JOIN products p ON p.id = w.product_id
               WHERE w.user_id = ?
               ORDER BY w.id DESC""",
            (user["id"],),
        )
        _attach_ratings(db, items)
    return jsonify({"items": items, "ids": [p["id"] for p in items]})


@app.route("/api/wishlist/toggle", methods=["POST"])
@login_required
def toggle_wishlist(user):
    data = request.get_json(silent=True) or {}
    product_id = data.get("product_id")
    if not isinstance(product_id, int):
        return jsonify({"error": "Valid product_id required."}), 400
    with DBConnection() as db:
        existing = db.fetchone(
            "SELECT id FROM wishlist WHERE user_id = ? AND product_id = ?",
            (user["id"], product_id),
        )
        if existing:
            db.execute("DELETE FROM wishlist WHERE id = ?", (existing["id"],))
            saved = False
        else:
            product = db.fetchone("SELECT id FROM products WHERE id = ?", (product_id,))
            if not product:
                return jsonify({"error": "Product not found."}), 404
            db.execute(
                "INSERT INTO wishlist (user_id, product_id, created_at) VALUES (?, ?, ?)",
                (user["id"], product_id, _now_iso()),
            )
            saved = True
        ids = [r["product_id"] for r in db.fetchall("SELECT product_id FROM wishlist WHERE user_id = ?", (user["id"],))]
    return jsonify({"saved": saved, "ids": ids})


# ------------------------------------------------------------------
# Persistent Cart (for logged-in users)
# ------------------------------------------------------------------
def _fetch_cart(db: DBConnection, user_id: int) -> list[dict]:
    return db.fetchall(
        """SELECT c.product_id, c.quantity, p.name, p.price, p.stock, p.image_url, p.category
           FROM cart_items c
           JOIN products p ON p.id = c.product_id
           WHERE c.user_id = ?
           ORDER BY c.id ASC""",
        (user_id,),
    )


@app.route("/api/cart")
@login_required
def get_cart(user):
    with DBConnection() as db:
        items = _fetch_cart(db, user["id"])
    return jsonify({"items": items})


@app.route("/api/cart", methods=["POST"])
@login_required
def add_to_cart(user):
    data = request.get_json(silent=True) or {}
    product_id = data.get("product_id")
    qty = max(1, int(data.get("quantity") or 1))
    with DBConnection() as db:
        product = db.fetchone("SELECT id, stock FROM products WHERE id = ?", (product_id,))
        if not product:
            return jsonify({"error": "Product not found."}), 404
        existing = db.fetchone(
            "SELECT id, quantity FROM cart_items WHERE user_id = ? AND product_id = ?",
            (user["id"], product_id),
        )
        new_qty = min(product["stock"], (existing["quantity"] if existing else 0) + qty)
        if new_qty <= 0:
            return jsonify({"error": "This item is currently out of stock."}), 400
        if existing:
            db.execute("UPDATE cart_items SET quantity = ? WHERE id = ?", (new_qty, existing["id"]))
        else:
            db.execute(
                "INSERT INTO cart_items (user_id, product_id, quantity) VALUES (?, ?, ?)",
                (user["id"], product_id, new_qty),
            )
        items = _fetch_cart(db, user["id"])
    return jsonify({"items": items})


@app.route("/api/cart/<int:product_id>", methods=["PUT"])
@login_required
def update_cart_item(user, product_id: int):
    data = request.get_json(silent=True) or {}
    qty = int(data.get("quantity") or 0)
    with DBConnection() as db:
        if qty <= 0:
            db.execute("DELETE FROM cart_items WHERE user_id = ? AND product_id = ?", (user["id"], product_id))
        else:
            product = db.fetchone("SELECT stock FROM products WHERE id = ?", (product_id,))
            if not product:
                return jsonify({"error": "Product not found."}), 404
            db.execute(
                "UPDATE cart_items SET quantity = ? WHERE user_id = ? AND product_id = ?",
                (min(qty, product["stock"]), user["id"], product_id),
            )
        items = _fetch_cart(db, user["id"])
    return jsonify({"items": items})


@app.route("/api/cart/<int:product_id>", methods=["DELETE"])
@login_required
def remove_cart_item(user, product_id: int):
    with DBConnection() as db:
        db.execute("DELETE FROM cart_items WHERE user_id = ? AND product_id = ?", (user["id"], product_id))
        items = _fetch_cart(db, user["id"])
    return jsonify({"items": items})


@app.route("/api/cart/sync", methods=["POST"])
@login_required
def sync_cart(user):
    data = request.get_json(silent=True) or {}
    incoming = data.get("items") or []
    with DBConnection() as db:
        for entry in incoming:
            pid = entry.get("product_id")
            qty = max(1, int(entry.get("quantity") or 1))
            product = db.fetchone("SELECT id, stock FROM products WHERE id = ?", (pid,))
            if not product or product["stock"] <= 0:
                continue
            existing = db.fetchone(
                "SELECT id, quantity FROM cart_items WHERE user_id = ? AND product_id = ?",
                (user["id"], pid),
            )
            if existing:
                db.execute(
                    "UPDATE cart_items SET quantity = ? WHERE id = ?",
                    (min(product["stock"], max(existing["quantity"], qty)), existing["id"]),
                )
            else:
                db.execute(
                    "INSERT INTO cart_items (user_id, product_id, quantity) VALUES (?, ?, ?)",
                    (user["id"], pid, min(product["stock"], qty)),
                )
        items = _fetch_cart(db, user["id"])
    return jsonify({"items": items})


# ------------------------------------------------------------------
# Checkout & Orders (server-authoritative totals & stock validation)
# ------------------------------------------------------------------
@app.route("/api/checkout", methods=["POST"])
def checkout():
    user = _current_user()
    data = request.get_json(silent=True) or {}
    customer_name = (data.get("customer_name") or (user["name"] if user else "")).strip()
    customer_email = (data.get("customer_email") or (user["email"] if user else "")).strip().lower()
    shipping_address = (data.get("shipping_address") or "").strip()
    city = (data.get("city") or "").strip()
    postal_code = (data.get("postal_code") or "").strip()
    payment_method = (data.get("payment_method") or "Demo Card •••• 4242").strip()
    promo_code = (data.get("promo_code") or "").strip().upper()
    raw_items = data.get("items") or []

    if not customer_name or not _valid_email(customer_email) or not shipping_address or not city or not postal_code:
        return jsonify({"error": "Please fill in all shipping details with a valid email."}), 400
    if not raw_items:
        return jsonify({"error": "Your cart is empty."}), 400

    with DBConnection() as db:
        resolved = []
        subtotal = 0.0
        for entry in raw_items:
            pid = entry.get("product_id")
            qty = max(1, int(entry.get("quantity") or 1))
            product = db.fetchone("SELECT id, name, price, stock FROM products WHERE id = ?", (pid,))
            if not product:
                return jsonify({"error": "One of the items in your cart is no longer available."}), 400
            if product["stock"] < qty:
                return jsonify({"error": f"Only {product['stock']} left for {product['name']}."}), 400
            subtotal += float(product["price"]) * qty
            resolved.append((product, qty))

        discount = round(subtotal * 0.10, 2) if promo_code == "PAWS10" else 0.0
        applied_promo = "PAWS10" if promo_code == "PAWS10" else ""
        shipping = 0.0 if (subtotal - discount) >= 1500 else 99.0
        total = round(subtotal - discount + shipping, 2)
        order_number = f"PC-{datetime.now().strftime('%Y%m')}-{secrets.token_hex(2).upper()}"

        order_id = db.insert_returning_id(
            """INSERT INTO orders
               (order_number, user_id, customer_name, customer_email, shipping_address, city, postal_code,
                payment_method, promo_code, subtotal, discount, shipping, total, status, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?)""",
            (
                order_number,
                user["id"] if user else None,
                customer_name,
                customer_email,
                shipping_address,
                city,
                postal_code,
                payment_method,
                applied_promo,
                round(subtotal, 2),
                discount,
                shipping,
                total,
                _now_iso(),
            ),
        )

        for product, qty in resolved:
            db.execute(
                """INSERT INTO order_items (order_id, product_id, product_name, unit_price, quantity)
                   VALUES (?, ?, ?, ?, ?)""",
                (order_id, product["id"], product["name"], product["price"], qty),
            )
            db.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ?",
                (qty, product["id"]),
            )

        if user:
            db.execute("DELETE FROM cart_items WHERE user_id = ?", (user["id"],))

        order = db.fetchone("SELECT * FROM orders WHERE id = ?", (order_id,))
        order["items"] = db.fetchall("SELECT * FROM order_items WHERE order_id = ?", (order_id,))

    return jsonify({"order": order}), 201


@app.route("/api/orders")
@login_required
def list_my_orders(user):
    with DBConnection() as db:
        orders = db.fetchall(
            "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC",
            (user["id"],),
        )
        for o in orders:
            o["items"] = db.fetchall("SELECT * FROM order_items WHERE order_id = ?", (o["id"],))
    return jsonify({"orders": orders})


# ------------------------------------------------------------------
# Pet Profiles
# ------------------------------------------------------------------
@app.route("/api/pets")
@login_required
def list_pets(user):
    with DBConnection() as db:
        pets = db.fetchall("SELECT * FROM pets WHERE user_id = ? ORDER BY id DESC", (user["id"],))
    return jsonify({"pets": pets})


@app.route("/api/pets", methods=["POST"])
@login_required
def add_pet(user):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    species = (data.get("species") or "Dog").strip()
    breed = (data.get("breed") or "").strip()
    age = (data.get("age") or "").strip()
    notes = (data.get("notes") or "").strip()
    if not name:
        return jsonify({"error": "Pet name is required."}), 400
    with DBConnection() as db:
        pid = db.insert_returning_id(
            """INSERT INTO pets (user_id, name, species, breed, age, notes, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user["id"], name, species, breed, age, notes, _now_iso()),
        )
        pet = db.fetchone("SELECT * FROM pets WHERE id = ?", (pid,))
    return jsonify({"pet": pet}), 201


@app.route("/api/pets/<int:pet_id>", methods=["DELETE"])
@login_required
def delete_pet(user, pet_id: int):
    with DBConnection() as db:
        db.execute("DELETE FROM pets WHERE id = ? AND user_id = ?", (pet_id, user["id"]))
    return jsonify({"ok": True})


# ------------------------------------------------------------------
# Grooming & Vet Appointments
# ------------------------------------------------------------------
@app.route("/api/appointments")
@login_required
def list_appointments(user):
    with DBConnection() as db:
        appts = db.fetchall(
            "SELECT * FROM appointments WHERE user_id = ? ORDER BY appointment_date DESC, id DESC",
            (user["id"],),
        )
    return jsonify({"appointments": appts})


@app.route("/api/appointments", methods=["POST"])
@login_required
def create_appointment(user):
    data = request.get_json(silent=True) or {}
    pet_name = (data.get("pet_name") or "").strip()
    species = (data.get("species") or "Dog").strip()
    service_type = (data.get("service_type") or "").strip()
    appointment_date = (data.get("appointment_date") or "").strip()
    time_slot = (data.get("time_slot") or "").strip()
    notes = (data.get("notes") or "").strip()

    if not pet_name or not service_type or not appointment_date or not time_slot:
        return jsonify({"error": "Please fill in pet name, service, date, and time slot."}), 400

    with DBConnection() as db:
        aid = db.insert_returning_id(
            """INSERT INTO appointments
               (user_id, pet_name, species, service_type, appointment_date, time_slot, notes, status, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'Confirmed', ?)""",
            (user["id"], pet_name, species, service_type, appointment_date, time_slot, notes, _now_iso()),
        )
        appt = db.fetchone("SELECT * FROM appointments WHERE id = ?", (aid,))
    return jsonify({"appointment": appt}), 201


@app.route("/api/appointments/<int:appt_id>/cancel", methods=["PUT"])
@login_required
def cancel_appointment(user, appt_id: int):
    with DBConnection() as db:
        db.execute(
            "UPDATE appointments SET status = 'Cancelled' WHERE id = ? AND user_id = ?",
            (appt_id, user["id"]),
        )
    return jsonify({"ok": True})


# ------------------------------------------------------------------
# Newsletter
# ------------------------------------------------------------------
@app.route("/api/newsletter", methods=["POST"])
def subscribe_newsletter():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    if not _valid_email(email):
        return jsonify({"error": "Please enter a valid email address."}), 400
    with DBConnection() as db:
        existing = db.fetchone("SELECT id FROM newsletter WHERE email = ?", (email,))
        if not existing:
            db.execute("INSERT INTO newsletter (email, created_at) VALUES (?, ?)", (email, _now_iso()))
    return jsonify({"message": "You're subscribed! Use code PAWS10 at checkout for 10% off."})


# ------------------------------------------------------------------
# Admin Dashboard APIs
# ------------------------------------------------------------------
@app.route("/api/admin/overview")
@admin_required
def admin_overview(user):
    with DBConnection() as db:
        rev_row = db.fetchone("SELECT COALESCE(SUM(total), 0) AS revenue, COUNT(*) AS order_count FROM orders WHERE status != 'Cancelled'")
        prod_row = db.fetchone("SELECT COUNT(*) AS product_count FROM products")
        cust_row = db.fetchone("SELECT COUNT(*) AS customer_count FROM users WHERE role = 'customer'")
        appt_row = db.fetchone("SELECT COUNT(*) AS appt_count FROM appointments WHERE status != 'Cancelled'")
        low_stock = db.fetchall("SELECT id, name, stock, category FROM products WHERE stock <= 10 ORDER BY stock ASC")
    return jsonify({
        "revenue": round(float(rev_row["revenue"]), 2),
        "orders": int(rev_row["order_count"]),
        "products": int(prod_row["product_count"]),
        "customers": int(cust_row["customer_count"]),
        "appointments": int(appt_row["appt_count"]),
        "low_stock": low_stock,
        "database": get_dialect(),
    })


@app.route("/api/admin/products", methods=["POST"])
@admin_required
def admin_create_product(user):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    category = (data.get("category") or "Accessories").strip()
    pet_type = (data.get("pet_type") or "Dog").strip()
    price = float(data.get("price") or 0)
    compare_price = float(data["compare_price"]) if data.get("compare_price") else None
    stock = max(0, int(data.get("stock") or 0))
    image_url = (data.get("image_url") or "/static/images/prod-collar.jpg").strip()
    badge = (data.get("badge") or "").strip()
    description = (data.get("description") or "").strip()
    details = (data.get("details") or "").strip()

    if not name or price <= 0 or not description:
        return jsonify({"error": "Name, positive price, and description are required."}), 400

    slug = f"{_slugify(name)}-{secrets.token_hex(2)}"
    with DBConnection() as db:
        pid = db.insert_returning_id(
            """INSERT INTO products
               (slug, name, category, pet_type, price, compare_price, stock, image_url, badge, description, details, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (slug, name, category, pet_type, price, compare_price, stock, image_url, badge, description, details, _now_iso()),
        )
        product = db.fetchone("SELECT * FROM products WHERE id = ?", (pid,))
    return jsonify({"product": product}), 201


@app.route("/api/admin/products/<int:product_id>", methods=["PUT"])
@admin_required
def admin_update_product(user, product_id: int):
    data = request.get_json(silent=True) or {}
    with DBConnection() as db:
        existing = db.fetchone("SELECT * FROM products WHERE id = ?", (product_id,))
        if not existing:
            return jsonify({"error": "Product not found."}), 404
        db.execute(
            """UPDATE products SET
               name = ?, category = ?, pet_type = ?, price = ?, compare_price = ?,
               stock = ?, image_url = ?, badge = ?, description = ?, details = ?
               WHERE id = ?""",
            (
                (data.get("name") or existing["name"]).strip(),
                (data.get("category") or existing["category"]).strip(),
                (data.get("pet_type") or existing["pet_type"]).strip(),
                float(data.get("price") if data.get("price") is not None else existing["price"]),
                float(data["compare_price"]) if data.get("compare_price") not in (None, "") else existing["compare_price"],
                max(0, int(data.get("stock") if data.get("stock") is not None else existing["stock"])),
                (data.get("image_url") or existing["image_url"]).strip(),
                (data.get("badge") if data.get("badge") is not None else existing["badge"]).strip(),
                (data.get("description") or existing["description"]).strip(),
                (data.get("details") if data.get("details") is not None else existing["details"]).strip(),
                product_id,
            ),
        )
        product = db.fetchone("SELECT * FROM products WHERE id = ?", (product_id,))
    return jsonify({"product": product})


@app.route("/api/admin/products/<int:product_id>", methods=["DELETE"])
@admin_required
def admin_delete_product(user, product_id: int):
    with DBConnection() as db:
        db.execute("DELETE FROM products WHERE id = ?", (product_id,))
    return jsonify({"ok": True})


@app.route("/api/admin/orders")
@admin_required
def admin_list_orders(user):
    with DBConnection() as db:
        orders = db.fetchall("SELECT * FROM orders ORDER BY id DESC")
        for o in orders:
            o["items"] = db.fetchall("SELECT * FROM order_items WHERE order_id = ?", (o["id"],))
    return jsonify({"orders": orders})


@app.route("/api/admin/orders/<int:order_id>/status", methods=["PUT"])
@admin_required
def admin_update_order_status(user, order_id: int):
    data = request.get_json(silent=True) or {}
    status = (data.get("status") or "").strip()
    allowed = {"Pending", "Processing", "Shipped", "Delivered", "Cancelled"}
    if status not in allowed:
        return jsonify({"error": "Invalid order status."}), 400
    with DBConnection() as db:
        db.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
    return jsonify({"ok": True, "status": status})


@app.route("/api/admin/appointments")
@admin_required
def admin_list_appointments(user):
    with DBConnection() as db:
        appts = db.fetchall(
            """SELECT a.*, u.name AS owner_name, u.email AS owner_email
               FROM appointments a
               JOIN users u ON u.id = a.user_id
               ORDER BY a.appointment_date DESC, a.id DESC"""
        )
    return jsonify({"appointments": appts})


@app.route("/api/admin/appointments/<int:appt_id>/status", methods=["PUT"])
@admin_required
def admin_update_appointment_status(user, appt_id: int):
    data = request.get_json(silent=True) or {}
    status = (data.get("status") or "").strip()
    if status not in {"Confirmed", "Completed", "Cancelled"}:
        return jsonify({"error": "Invalid appointment status."}), 400
    with DBConnection() as db:
        db.execute("UPDATE appointments SET status = ? WHERE id = ?", (status, appt_id))
    return jsonify({"ok": True, "status": status})


if __name__ == "__main__":
    ensure_db()
    app.run(host="127.0.0.1", port=5000, debug=True)
