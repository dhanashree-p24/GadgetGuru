"""GadgetGuru - a console shop system for a campus accessories shop."""

import csv
from pathlib import Path

CSV_FILE = Path(__file__).with_name("gadgets.csv")
CSV_HEADER = ["code", "name", "category", "price", "stock"]
CATEGORIES = ["Chargers", "Audio", "Storage", "Cables"]
STAFF_PASSWORD = "admin123"
GST_RATE = 0.18
MAX_PER_PRODUCT = 3
FIRST_ORDER_NUMBER = 1001
BILL_WIDTH = 46


class QuantityLimitError(Exception):
    """Raised when a quantity is more than the stock or the per-order limit."""


class Gadget:
    """One product: code, name, category, price and stock."""

    def __init__(self, code, name, category, price, stock):
        self.code = code
        self.name = name
        self.category = category
        self.price = price
        self.stock = stock

    # Take units out of stock after an order is placed.
    def reduce_stock(self, quantity):
        if quantity > self.stock:
            raise QuantityLimitError(f"Only {self.stock} of {self.name} left.")
        self.stock -= quantity

    # Describe the product as one line of text for lists and search results.
    def describe(self):
        stock_text = "Out of stock" if self.stock == 0 else f"{self.stock} in stock"
        return (f"{self.code:<5}{self.name:<24}{self.category:<10}"
                f"{self.price:>9.2f}  {stock_text}")


class Cart:
    """The items a customer has chosen, with quantities."""

    def __init__(self):
        self.items = {}  # code -> [Gadget, quantity]

    # Add a quantity of a gadget, checking stock and the per-order limit.
    def add(self, gadget, quantity):
        already = self.items[gadget.code][1] if gadget.code in self.items else 0
        total = already + quantity
        if total > MAX_PER_PRODUCT:
            message = (f"Sorry, you can buy at most {MAX_PER_PRODUCT} of one "
                       "product per order")
            if already:
                message += f" (you already have {already} in your cart)"
            raise QuantityLimitError(message + ".")
        if total > gadget.stock:
            raise QuantityLimitError(
                f"Sorry, only {gadget.stock} of {gadget.name} in stock.")
        if gadget.code in self.items:
            self.items[gadget.code][1] = total
        else:
            self.items[gadget.code] = [gadget, quantity]

    # Remove a line from the cart; return False if it was not there.
    def remove(self, code):
        return self.items.pop(code, None) is not None

    # Return (gadget, quantity, line total) for every line in the cart.
    def lines(self):
        return [(g, q, round(g.price * q, 2)) for g, q in self.items.values()]

    # Return the sum of all line totals.
    def subtotal(self):
        return round(sum(line_total for _, _, line_total in self.lines()), 2)

    # Return the 18% GST on the subtotal.
    def gst(self):
        return round(self.subtotal() * GST_RATE, 2)

    # Return subtotal plus GST.
    def grand_total(self):
        return round(self.subtotal() + self.gst(), 2)

    # Tell whether the cart has nothing in it.
    def is_empty(self):
        return not self.items


class GadgetShop:
    """The product list, with loading, saving and searching."""

    def __init__(self):
        self.products = {}  # code -> Gadget
        self.next_order_number = FIRST_ORDER_NUMBER

    # Load products from the CSV file; start empty if it is missing.
    def load(self):
        try:
            with open(CSV_FILE, newline="", encoding="utf-8") as file:
                for row in csv.DictReader(file):
                    try:
                        gadget = Gadget(row["code"].strip().upper(),
                                        row["name"].strip(),
                                        row["category"].strip(),
                                        float(row["price"]),
                                        int(row["stock"]))
                    except (ValueError, KeyError, AttributeError):
                        print(f"Skipped a bad row in {CSV_FILE.name}: {row}")
                        continue
                    self.products[gadget.code] = gadget
        except FileNotFoundError:
            print(f"{CSV_FILE.name} was not found. Starting with an empty product list.")

    # Write every product to the CSV file.
    def save(self):
        with open(CSV_FILE, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(CSV_HEADER)
            for g in self.products.values():
                price = int(g.price) if g.price == int(g.price) else g.price
                writer.writerow([g.code, g.name, g.category, price, g.stock])

    # Find a product by item code (case-insensitive); None if not found.
    def find(self, code):
        return self.products.get(code.strip().upper())

    # Return products whose name contains the text, ignoring case.
    def search(self, text):
        text = text.strip().lower()
        return [g for g in self.products.values() if text in g.name.lower()]

    # Add a new product and save.
    def add_product(self, gadget):
        self.products[gadget.code] = gadget
        self.save()

    # Hand out the next running order number.
    def take_order_number(self):
        number = self.next_order_number
        self.next_order_number += 1
        return number


# ---------- input helpers ----------

# Ask until the user types something that is not blank.
def read_text(prompt):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("This cannot be blank. Please try again.")


# Ask until the user types a whole number of at least `minimum`.
def read_int(prompt, minimum):
    while True:
        value = read_text(prompt)
        try:
            number = int(value)
        except ValueError:
            print("Please enter a whole number.")
            continue
        if number < minimum:
            print(f"The number must be {minimum} or more.")
            continue
        return number


# Ask until the user types a number above zero.
def read_price(prompt):
    while True:
        value = read_text(prompt)
        try:
            number = float(value)
        except ValueError:
            print("Please enter a number, for example 499 or 499.50.")
            continue
        if number <= 0:
            print("Price must be above zero.")
            continue
        return round(number, 2)


# Show a menu and return a valid choice number between 1 and `count`.
def read_choice(count):
    while True:
        value = input("Enter choice: ").strip()
        if value.isdigit() and 1 <= int(value) <= count:
            return int(value)
        print(f"Please choose a number from 1 to {count}.")


# Print the list of products, or a note if there are none.
def print_products(products):
    if not products:
        print("No products found.")
        return
    print(f"{'Code':<5}{'Name':<24}{'Category':<10}{'Price':>9}  Stock")
    for gadget in products:
        print(gadget.describe())


# Ask for a category until it matches one of the allowed ones.
def read_category():
    while True:
        value = read_text(f"Category ({', '.join(CATEGORIES)}): ")
        for category in CATEGORIES:
            if value.lower() == category.lower():
                return category
        print("Please pick one of the listed categories.")


# Ask for an item code that exists; return None if the user gives up.
def read_existing_gadget(shop):
    gadget = shop.find(read_text("Item code: "))
    if gadget is None:
        print("No product with that item code.")
    return gadget


# ---------- staff features ----------

# Add a new product after checking every field.
def add_product(shop):
    while True:
        code = read_text("Item code: ").upper()
        if shop.find(code) is None:
            break
        print("That item code is already used. Choose a different one.")
    name = read_text("Name: ")
    category = read_category()
    price = read_price("Price: ")
    stock = read_int("Stock: ", 0)
    shop.add_product(Gadget(code, name, category, price, stock))
    print(f"Added {name}.")


# Change the price or the stock of an existing product.
def update_product(shop):
    gadget = read_existing_gadget(shop)
    if gadget is None:
        return
    print(f"{gadget.name}: price {gadget.price:.2f}, stock {gadget.stock}")
    print("1. Change price   2. Change stock")
    if read_choice(2) == 1:
        gadget.price = read_price("New price: ")
    else:
        gadget.stock = read_int("New stock: ", 0)
    shop.save()
    print("Updated.")


# Show every product.
def view_all_products(shop):
    print_products(list(shop.products.values()))


# Ask for the staff password and run the staff menu if it is right.
def staff_menu(shop):
    if input("Password: ") != STAFF_PASSWORD:
        print("Wrong password.")
        return
    actions = {1: add_product, 2: update_product, 3: view_all_products}
    while True:
        print("\n--- Staff Menu ---")
        print("1. Add product   2. Update product")
        print("3. View products 4. Back")
        choice = read_choice(4)
        if choice == 4:
            return
        actions[choice](shop)


# ---------- customer features ----------

# Search by part of a name and print the matches.
def search_products(shop):
    text = read_text("Search for: ")
    print_products(shop.search(text))


# Add an item to the cart, handling bad quantities.
def add_to_cart(shop, cart):
    gadget = read_existing_gadget(shop)
    if gadget is None:
        return
    quantity = read_int("Quantity: ", 1)
    try:
        cart.add(gadget, quantity)
    except QuantityLimitError as error:
        print(error)
        return
    print(f"Added {quantity} x {gadget.name} to your cart.")


# Show the cart lines and subtotal.
def view_cart(shop, cart):
    if cart.is_empty():
        print("Your cart is empty.")
        return
    for gadget, quantity, line_total in cart.lines():
        print(f"{gadget.code:<5}{gadget.name:<24}{quantity} x {gadget.price:>8.2f}{line_total:>10.2f}")
    print(f"Subtotal: {cart.subtotal():.2f}")


# Remove one item from the cart by its code.
def remove_from_cart(shop, cart):
    if cart.is_empty():
        print("Your cart is empty.")
        return
    view_cart(shop, cart)
    code = read_text("Item code to remove: ").upper()
    print("Removed." if cart.remove(code) else "That item is not in your cart.")


# Print the bill for a placed order.
def print_bill(order_number, cart):
    line = "-" * BILL_WIDTH
    print("\n------ GadgetGuru Bill ------")
    print(f"Order No: {order_number}")
    for gadget, quantity, line_total in cart.lines():
        print(f"{gadget.name:<22}{quantity} x {gadget.price:>7.2f}{line_total:>12.2f}")
    print(line)
    print(f"{'Subtotal':<30}{cart.subtotal():>16.2f}")
    print(f"{'GST (18%)':<30}{cart.gst():>16.2f}")
    print(line)
    print(f"{'Grand Total':<30}{cart.grand_total():>16.2f}")
    print(line)
    print("Thank you! Collect at counter.")


# Place the order: reduce stock, save, print the bill and empty the cart.
def place_order(shop, cart):
    if cart.is_empty():
        print("Your cart is empty. Add something first.")
        return
    try:
        for gadget, quantity, _ in cart.lines():
            if quantity > gadget.stock:  # stock may have changed since adding
                raise QuantityLimitError(
                    f"Sorry, only {gadget.stock} of {gadget.name} left now. "
                    "Please remove it or add it again.")
    except QuantityLimitError as error:
        print(error)
        return
    for gadget, quantity, _ in cart.lines():
        gadget.reduce_stock(quantity)
    shop.save()
    print_bill(shop.take_order_number(), cart)
    cart.items.clear()


# Run the customer menu with a fresh cart.
def customer_menu(shop):
    cart = Cart()
    actions = {
        1: lambda: view_all_products(shop),
        2: lambda: search_products(shop),
        3: lambda: add_to_cart(shop, cart),
        4: lambda: view_cart(shop, cart),
        5: lambda: place_order(shop, cart),
        6: lambda: remove_from_cart(shop, cart),
    }
    while True:
        print("\n--- Customer Menu ---")
        print("1. View menu   2. Search   3. Add to cart")
        print("4. View cart   5. Place order   6. Remove from cart")
        print("7. Back")
        choice = read_choice(7)
        if choice == 7:
            return
        actions[choice]()


# ---------- main ----------

# Show the main menu until the user picks Exit.
def main():
    shop = GadgetShop()
    shop.load()
    while True:
        print("\n===== GadgetGuru =====")
        print("1. Staff")
        print("2. Customer")
        print("3. Exit")
        choice = read_choice(3)
        if choice == 1:
            staff_menu(shop)
        elif choice == 2:
            customer_menu(shop)
        else:
            print("Goodbye!")
            return


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\nGoodbye!")
