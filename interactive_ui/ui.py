import os
from core.inventory import get_inventory


# ------------------ Screen Utilities ------------------

def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def show_header(state):
    print("============== SHOPPING CONSOLE ==============")
    print(f"Customer: {state.get('name')} | Age: {state.get('age')} | Gender: {state.get('gender')}")
    print("=" * 46)


# ------------------ Inventory Grid ------------------

def _format_cell(code, item):
    return [
        f" {code}",
        f" {item['name'][:14]}",
        f" Qty: {item['stock']}"
    ]


def show_inventory(inventory):
    print("\n================ AVAILABLE ITEMS ================\n")

    codes = list(inventory.keys())
    cells = [_format_cell(code, inventory[code]) for code in codes]

    cols = 3
    width = 22
    row_line = ("-" * width + "+") * cols

    for i in range(0, len(cells), cols):
        row_cells = cells[i:i + cols]
        print(row_line)

        for line_idx in range(3):
            row = ""
            for cell in row_cells:
                row += cell[line_idx].ljust(width) + "|"
            print(row)

    print(row_line)

    print("\nOptions:")
    print("  [ITEM CODE] - Add item to cart")
    print("  V - View Cart")
    print("  C - Checkout")


# ------------------ Cart ------------------

def show_cart(cart, inventory):
    print("\n================ YOUR CART ================\n")

    if not cart:
        print("Your cart is empty.\n")
    else:
        total = 0
        for code, qty in cart.items():
            item = inventory[code]
            subtotal = item["price"] * qty
            total += subtotal
            print(f"{item['name']} x{qty} = ${subtotal:.2f}")

        print(f"\nTOTAL: ${total:.2f}")

    print("\nOptions:")
    print("  B - Back to shopping")
    print("  P - Proceed to Payment")


# ------------------ Checkout ------------------

def show_final_bill(cart, inventory):
    print("\n================ FINAL BILL ================\n")

    if not cart:
        print("Your cart is empty.\n")
        total = 0
    else:
        total = 0
        for code, qty in cart.items():
            item = inventory[code]
            subtotal = item["price"] * qty
            total += subtotal
            print(f"{item['name']} x{qty} = ${subtotal:.2f}")

    print(f"\nGRAND TOTAL: ${total:.2f}")

    print("\nOptions:")
    print("  Y - Confirm Purchase")
    print("  N - Cancel")


# ------------------ Render Wrappers ------------------

def render_inventory_screen(state):
    clear_screen()
    show_header(state)
    show_inventory(get_inventory())


def render_cart_screen(state):
    clear_screen()
    show_header(state)
    show_cart(state["cart"], get_inventory())


def render_checkout_screen(state):
    clear_screen()
    show_header(state)
    show_final_bill(state["cart"], get_inventory())
