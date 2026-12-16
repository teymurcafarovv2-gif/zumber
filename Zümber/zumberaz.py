import base64
import hashlib
import json
import os
import secrets
import socket
from datetime import datetime


class AdminSystem:
    def __init__(self, auth, store):
        self.auth = auth
        self.store = store
        self.admins = [
            ("Anar", "Anar123!@#"),
            ("Riyad", "Riyad123!@#"),
            ("Yusif", "Yusif123!@#"),
        ]

    def login(self):
        print("\n--- ADMIN LOGIN ---")
        username = input("Admin username: ").strip()
        password = input("Admin password: ")
        for admin_user, admin_pass in self.admins:
            if username == admin_user and password == admin_pass:
                print("Admin login successful! Welcome,", admin_user)
                return True
        print("Invalid admin credentials!")
        return False

    def show_all_users(self):
        print("\n--- ALL ACCOUNTS ---")
        users = self.auth.get_all_users()
        if not users:
            print("No accounts found.")
            return
        number = 1
        for user in users:
            print(str(number) + ". " + user.username)
            number += 1

    def delete_user(self):
        username = input("Enter username to delete: ").strip()
        if not self.auth._username_exists(username):
            print("User not found!")
            return
        self.auth.delete_user_by_name(username)
        print("User deleted:", username)

    def show_all_products(self):
        self.store.show_all_products()

    def delete_product(self):
        print("\n--- DELETE PRODUCT ---")
        products = self.store.get_all_products()
        if not products:
            print("No products found.")
            return

        self.store.show_all_products()
        choice = input("Enter product number to delete: ").strip()

        if not choice.isdigit():
            print("Invalid number!")
            return

        index = int(choice) - 1
        if index < 0 or index >= len(products):
            print("Product not found!")
            return

        removed_item = products[index]
        self.store.delete_product_by_index(index)
        print("Product deleted:", removed_item.name)

    def menu(self):
        while True:
            print("\n--- ADMIN PANEL ---")
            print("1. View all accounts")
            print("2. Delete account")
            print("3. View all products")
            print("4. Delete product")
            print("5. Back")
            choice = input("Choose: ").strip()
            if choice == "1":
                self.show_all_users()
            elif choice == "2":
                self.delete_user()
            elif choice == "3":
                self.show_all_products()
            elif choice == "4":
                self.delete_product()
            elif choice == "5":
                break
            else:
                print("Invalid choice!")


class User:
    def __init__(self, username, salt, password_hash):
        self.username = username
        self.salt = salt
        self.password_hash = password_hash

    def to_dict(self):
        return {
            "username": self.username,
            "salt": self.salt,
            "password_hash": self.password_hash,
        }


class PasswordValidator:
    def __init__(self, password):
        self.password = password

    def check_length(self):
        return len(self.password) >= 8

    def check_uppercase(self):
        for char in self.password:
            if char.isupper():
                return True
        return False

    def check_lowercase(self):
        for char in self.password:
            if char.islower():
                return True
        return False

    def check_digit(self):
        for char in self.password:
            if char.isdigit():
                return True
        return False

    def check_special(self):
        special = "!@#$%^&*()-_+=<>?/"
        for char in self.password:
            if char in special:
                return True
        return False

    def validate(self):
        return (
            self.check_length()
            and self.check_uppercase()
            and self.check_lowercase()
            and self.check_digit()
            and self.check_special()
        )


class AuthSystem:
    def __init__(self, file_path="users.json"):
        self.file_path = file_path
        if not os.path.exists(self.file_path):
            self._save_users([])

    def _load_users(self):
        if not os.path.exists(self.file_path):
            return []
        with open(self.file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        users = []
        for item in data:
            user = User(item["username"], item["salt"], item["password_hash"])
            users.append(user)
        return users

    def _save_users(self, users):
        user_dicts = []
        for u in users:
            user_dicts.append(u.to_dict())
        with open(self.file_path, "w", encoding="utf-8") as f:
            json.dump(user_dicts, f, indent=2)

    def get_all_users(self):
        return self._load_users()

    def _hash_password(self, password, salt_hex):
        dk = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            100000,
        )
        return dk.hex()

    def _username_exists(self, username):
        for user in self._load_users():
            if user.username == username:
                return True
        return False

    def delete_user_by_name(self, username):
        users = []
        for u in self._load_users():
            if u.username != username:
                users.append(u)
        self._save_users(users)

    def register(self):
        print("\n--- REGISTER ---")
        username = input("Username: ").strip()

        has_space = False
        for ch in username:
            if ch == " " or ch == "\t" or ch == "\n":
                has_space = True
                break

        if len(username) < 3 or has_space:
            print("Username must be at least 3 characters and contain no spaces!")
            return
        if self._username_exists(username):
            print("Username already exists!")
            return

        print("\n--- PASSWORD REQUIREMENTS ---")
        print("1. Minimum 8 characters")
        print("2. At least one uppercase letter (A-Z)")
        print("3. At least one lowercase letter (a-z)")
        print("4. At least one number (0-9)")
        print("5. At least one special character (!@#$)")

        password = input("\nPassword: ")
        validator = PasswordValidator(password)
        if not validator.validate():
            print("Registration failed! Use a strong password.")
            return

        salt_hex = secrets.token_hex(16)
        pw_hash = self._hash_password(password, salt_hex)
        users = self._load_users()
        users.append(User(username, salt_hex, pw_hash))
        self._save_users(users)
        print("Registration successful!")

    def login(self):
        print("\n--- LOGIN ---")
        username = input("Username: ").strip()
        password = input("Password: ")
        for user in self._load_users():
            if user.username == username:
                candidate_hash = self._hash_password(password, user.salt)
                if candidate_hash == user.password_hash:
                    print("Login successful!")
                    print("Welcome", username)
                    return username
        print("Wrong username or password!")
        return None


class Product:
    def __init__(self, name, price, phone, owner, quantity=1):
        self.name = name
        self.price = float(price)
        self.phone = phone
        self.owner = owner
        self.quantity = int(quantity)

    def to_dict(self):
        return {
            "name": self.name,
            "price": self.price,
            "phone": self.phone,
            "owner": self.owner,
            "quantity": self.quantity,
        }


class ProductSystem:
    def __init__(self, file_path="products.json"):
        self.file_path = file_path
        if not os.path.exists(self.file_path):
            self._save_products([])

    def _load_products(self):
        if not os.path.exists(self.file_path):
            return []
        with open(self.file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        products = []
        for item in data:
            qty = int(item.get("quantity", 1))
            if qty > 0:
                prod = Product(
                    item["name"],
                    float(item["price"]),
                    item["phone"],
                    item["owner"],
                    qty,
                )
                products.append(prod)
        return products

    def _save_products(self, products):
        product_dicts = []
        for p in products:
            product_dicts.append(p.to_dict())
        with open(self.file_path, "w", encoding="utf-8") as f:
            json.dump(product_dicts, f, indent=2)

    def get_all_products(self):
        return self._load_products()

    def get_product_by_name(self, name):
        for item in self._load_products():
            if item.name == name:
                return item
        return None

    def delete_product_by_index(self, index):
        products = self._load_products()
        if 0 <= index < len(products):
            del products[index]
            self._save_products(products)

    def deduct_purchased_quantities(self, purchased_map):
        if not purchased_map:
            return
        updated = []
        for item in self._load_products():
            bought_qty = int(purchased_map.get(item.name, 0))
            remaining_qty = item.quantity - bought_qty
            if remaining_qty > 0:
                item.quantity = remaining_qty
                updated.append(item)
        self._save_products(updated)

    def add_product(self, owner):
        print("\n--- ADD PRODUCT ---")
        name = input("Item name: ").strip()
        price_text = input("Price: ").strip()
        qty_text = input("Quantity: ").strip()
        phone = input("Contact phone: ").strip()

        if name == "" or price_text == "" or qty_text == "" or phone == "":
            print("All fields are required!")
            return

        try:
            price = float(price_text)
        except ValueError:
            print("Price must be a valid number!")
            return

        if price <= 0:
            print("Price must be greater than 0!")
            return

        if not qty_text.isdigit():
            print("Quantity must be a whole number!")
            return

        quantity = int(qty_text)
        if quantity <= 0:
            print("Quantity must be greater than 0!")
            return

        products = self._load_products()
        products.append(Product(name, price, phone, owner, quantity))
        self._save_products(products)
        print(f"Product added! ({name} x{quantity})")

    def show_all_products(self):
        print("\n--- ALL PRODUCTS ---")
        products = self._load_products()
        if not products:
            print("No products found.")
            return

        number = 1
        for item in products:
            print(
                str(number)
                + ". "
                + item.name
                + " | Price: "
                + str(item.price)
                + " | Stock: "
                + str(item.quantity)
                + " | Phone: "
                + item.phone
                + " | Seller: "
                + item.owner
            )
            number += 1


class CartSystem:
    def __init__(self):
        self.items = {}

    def add_to_cart(self, product_system):
        print("\n--- ADD TO CART ---")
        products = product_system.get_all_products()
        if not products:
            print("No products available to add.")
            return

        product_system.show_all_products()
        choice = input("Enter product number: ").strip()
        if not choice.isdigit():
            print("Invalid product number!")
            return

        index = int(choice) - 1
        if index < 0 or index >= len(products):
            print("Product not found!")
            return

        qty_text = input("Quantity: ").strip()
        if not qty_text.isdigit():
            print("Quantity must be a whole number!")
            return

        qty = int(qty_text)
        if qty <= 0:
            print("Quantity must be greater than 0!")
            return

        selected_product = products[index]
        current_in_cart = self.items.get(selected_product.name, 0)
        requested_total = current_in_cart + qty

        if requested_total > selected_product.quantity:
            available_more = selected_product.quantity - current_in_cart
            max_add = available_more if available_more > 0 else 0
            print(
                f"Not enough stock! Available: {selected_product.quantity}, "
                f"in cart: {current_in_cart}, can add max: {max_add}."
            )
            return

        self.items[selected_product.name] = requested_total
        print("Added to cart:", selected_product.name, "x" + str(qty))

    def show_cart(self, product_system):
        print("\n--- YOUR CART ---")
        if not self.items:
            print("Your cart is empty.")
            return

        products = product_system.get_all_products()
        stock_map = {}
        for item in products:
            stock_map[item.name] = item

        total = 0.0
        number = 1

        cart_keys = []
        for key in self.items:
            cart_keys.append(key)

        for product_name in cart_keys:
            qty = self.items[product_name]
            prod = stock_map.get(product_name)
            if prod is None:
                del self.items[product_name]
                continue

            if qty > prod.quantity:
                qty = prod.quantity
                self.items[product_name] = qty

            unit_price = prod.price
            line_total = unit_price * qty
            total = total + line_total
            print(
                str(number)
                + ". "
                + product_name
                + " | Qty: "
                + str(qty)
                + " / "
                + str(prod.quantity)
                + " | Unit Price: "
                + str(unit_price)
                + " | Subtotal: "
                + str(line_total)
            )
            number += 1

        if not self.items:
            print("Your cart is empty.")
            return

        print("Total:", total)


class OrderSystem:
    def __init__(self, orders_file="orders.enc", key="ShopSecretKey2026"):
        self.orders_file = orders_file
        self.key = key.encode("utf-8")

    def _xor(self, data):
        result = bytearray()
        for i in range(len(data)):
            key_byte = self.key[i % len(self.key)]
            result.append(data[i] ^ key_byte)
        return bytes(result)

    def _send_receipt(self, receipt, host="127.0.0.1", port=5050):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client:
                client.settimeout(2.0)
                client.connect((host, port))
                client.sendall(receipt.encode("utf-8"))
            print("Receipt sent to socket server.")
        except OSError:
            print("Socket server not running; receipt printed here:")
            print(receipt)

    def checkout(self, product_system, cart_system, current_user):
        if not cart_system.items:
            print("Your cart is empty.")
            return

        products = product_system.get_all_products()
        stock_map = {}
        for p in products:
            stock_map[p.name] = p

        items = []
        total = 0.0

        for name in cart_system.items:
            qty = cart_system.items[name]
            prod = stock_map.get(name)
            if prod is None or qty > prod.quantity:
                avail = prod.quantity if prod is not None else 0
                print(f"Cannot checkout: '{name}' has only {avail} in stock (requested {qty}).")
                return
            subtotal = prod.price * qty
            total += subtotal
            items.append({"name": name, "qty": qty, "subtotal": subtotal})

        order = {
            "buyer": current_user,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "items": items,
            "total": total,
        }

        raw_bytes = json.dumps(order, ensure_ascii=False).encode("utf-8")
        encrypted_text = base64.b64encode(self._xor(raw_bytes)).decode("ascii")

        with open(self.orders_file, "a", encoding="utf-8") as f:
            f.write(encrypted_text + "\n")

        receipt = (
            f"=== RECEIPT ===\n"
            f"User: {order['buyer']}\n"
            f"Date: {order['date']}\n"
            f"Total: {order['total']}\n"
            f"==============="
        )
        self._send_receipt(receipt)

        product_system.deduct_purchased_quantities(cart_system.items)
        cart_system.items.clear()
        print("Order saved! Total:", total)


def shop_menu(product_system, cart_system, order_system, current_user):
    while True:
        print("\n--- SHOP MENU (" + current_user + ") ---")
        print("1. View all products")
        print("2. Add product")
        print("3. Add item to cart")
        print("4. View cart")
        print("5. Checkout")
        print("6. Logout")
        choice = input("Choose: ").strip()

        if choice == "1":
            product_system.show_all_products()
        elif choice == "2":
            product_system.add_product(current_user)
        elif choice == "3":
            cart_system.add_to_cart(product_system)
        elif choice == "4":
            cart_system.show_cart(product_system)
        elif choice == "5":
            order_system.checkout(product_system, cart_system, current_user)
        elif choice == "6":
            print("Logged out.")
            break
        else:
            print("Invalid choice!")


def main():
    auth = AuthSystem("users.json")
    store = ProductSystem("products.json")
    cart = CartSystem()
    orders = OrderSystem("orders.enc")
    admin = AdminSystem(auth, store)

    while True:
        print("\n--- ONLINE SHOP ---")
        print("1. Register")
        print("2. Login")
        print("3. Exit")
        print("4. Admin Login")
        choice = input("Choose: ").strip()

        if choice == "1":
            auth.register()
        elif choice == "2":
            logged_in_user = auth.login()
            if logged_in_user is not None:
                shop_menu(store, cart, orders, logged_in_user)
        elif choice == "3":
            print("Goodbye!")
            break
        elif choice == "4":
            if admin.login():
                admin.menu()
        else:
            print("Invalid choice!")


if __name__ == "__main__":
    main()