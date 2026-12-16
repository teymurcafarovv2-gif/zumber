import os
import secrets
from flask import Flask, jsonify, render_template, request
from zumberaz import (
    AuthSystem,
    CartSystem,
    OrderSystem,
    PasswordValidator,
    Product,
    ProductSystem,
    User,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__, template_folder="templates")

auth = AuthSystem(os.path.join(BASE_DIR, "users.json"))
store = ProductSystem(os.path.join(BASE_DIR, "products.json"))
cart = CartSystem()
orders = OrderSystem(os.path.join(BASE_DIR, "orders.enc"))
current_user = {"username": None}


@app.route("/")
def home():
    return render_template("website.html")


@app.route("/api/status")
def status():
    return jsonify({
        "user": current_user["username"],
        "products": [p.to_dict() for p in store.get_all_products()],
        "cart": cart.items,
    })


@app.route("/api/register", methods=["POST"])
def api_register():
    data = request.get_json(force=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))

    if len(username) < 3 or any(ch.isspace() for ch in username):
        return jsonify({"ok": False, "message": "Username must be 3+ chars with no spaces."}), 400
    if auth._username_exists(username):
        return jsonify({"ok": False, "message": "Username already exists."}), 400
    if not PasswordValidator(password).validate():
        return jsonify({"ok": False, "message": "Weak password (8+ chars, upper, lower, digit, special)."}), 400

    salt_hex = secrets.token_hex(16)
    pw_hash = auth._hash_password(password, salt_hex)
    users = auth._load_users()
    users.append(User(username, salt_hex, pw_hash))
    auth._save_users(users)
    return jsonify({"ok": True, "message": "Registered successfully."})


@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json(force=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))

    for user in auth._load_users():
        if user.username == username and auth._hash_password(password, user.salt) == user.password_hash:
            current_user["username"] = username
            return jsonify({"ok": True, "user": username})

    return jsonify({"ok": False, "message": "Wrong username or password."}), 401


@app.route("/api/products", methods=["POST"])
def api_add_product():
    if not current_user["username"]:
        return jsonify({"ok": False, "message": "Login required."}), 401

    data = request.get_json(force=True) or {}
    name = str(data.get("name", "")).strip()
    phone = str(data.get("phone", "")).strip()
    try:
        price = float(data.get("price", 0))
        quantity = int(data.get("quantity", 1))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "message": "Invalid price or quantity."}), 400

    if not name or not phone or price <= 0 or quantity <= 0:
        return jsonify({"ok": False, "message": "All fields required, price > 0, quantity > 0."}), 400

    products = store._load_products()
    products.append(Product(name, price, phone, current_user["username"], quantity))
    store._save_products(products)
    return jsonify({"ok": True, "message": "Product added."})


@app.route("/api/cart/add", methods=["POST"])
def api_add_cart():
    data = request.get_json(force=True) or {}
    name = str(data.get("name", "")).strip()
    try:
        qty = int(data.get("qty", 1))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "message": "Invalid quantity."}), 400

    if not name or qty <= 0:
        return jsonify({"ok": False, "message": "Invalid item or quantity."}), 400

    prod = store.get_product_by_name(name)
    if prod is None or prod.quantity <= 0:
        return jsonify({"ok": False, "message": "Product out of stock."}), 400

    current_in_cart = cart.items.get(name, 0)
    if current_in_cart + qty > prod.quantity:
        return jsonify({"ok": False, "message": f"Stokda yalnız {prod.quantity} ədəd var."}), 400

    cart.items[name] = current_in_cart + qty
    return jsonify({"ok": True, "cart": cart.items})


@app.route("/api/checkout", methods=["POST"])
def api_checkout():
    if not current_user["username"]:
        return jsonify({"ok": False, "message": "Login required."}), 401
    if not cart.items:
        return jsonify({"ok": False, "message": "Cart is empty."}), 400

    stock_map = {p.name: p for p in store.get_all_products()}
    for name, qty in list(cart.items.items()):
        prod = stock_map.get(name)
        if prod is None or qty <= 0 or qty > prod.quantity:
            return jsonify({"ok": False, "message": f"'{name}' üçün kifayət qədər stok yoxdur."}), 400

    orders.checkout(store, cart, current_user["username"])
    return jsonify({"ok": True, "message": "Sifariş tamamlandı, stok azaldıldı və qəbz göndərildi."})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)