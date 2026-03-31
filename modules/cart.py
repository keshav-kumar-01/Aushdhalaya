"""
Aushdhalaya — Shopping Cart Module
Session-based cart operations with GST calculation.
"""

import streamlit as st
from modules.medicine import get_medicine_by_id


def init_cart():
    """Initialise cart in session state if not present."""
    if "cart" not in st.session_state:
        st.session_state.cart = {}


def add_to_cart(medicine_id: int, quantity: int = 1) -> dict:
    """Add or increment item in cart. Returns status dict."""
    init_cart()
    medicine = get_medicine_by_id(medicine_id)
    if not medicine:
        return {"success": False, "message": "Medicine not found."}

    current_qty = st.session_state.cart.get(medicine_id, 0)
    new_qty = current_qty + quantity

    if new_qty > medicine["stock_qty"]:
        return {
            "success": False,
            "message": f"Only {medicine['stock_qty']} units available. You have {current_qty} in cart."
        }

    st.session_state.cart[medicine_id] = new_qty
    return {"success": True, "message": f"Added {medicine['name_english']} to cart."}


def update_cart_quantity(medicine_id: int, quantity: int) -> dict:
    """Set exact quantity for item in cart."""
    init_cart()
    if quantity <= 0:
        return remove_from_cart(medicine_id)

    medicine = get_medicine_by_id(medicine_id)
    if not medicine:
        return {"success": False, "message": "Medicine not found."}

    if quantity > medicine["stock_qty"]:
        return {"success": False, "message": f"Only {medicine['stock_qty']} units available."}

    st.session_state.cart[medicine_id] = quantity
    return {"success": True, "message": "Cart updated."}


def remove_from_cart(medicine_id: int) -> dict:
    """Remove item from cart."""
    init_cart()
    if medicine_id in st.session_state.cart:
        del st.session_state.cart[medicine_id]
        return {"success": True, "message": "Item removed from cart."}
    return {"success": False, "message": "Item not in cart."}


def get_cart_items() -> list:
    """Join cart items with medicine details. Returns enriched list."""
    init_cart()
    items = []
    for medicine_id, quantity in st.session_state.cart.items():
        medicine = get_medicine_by_id(medicine_id)
        if medicine:
            item_subtotal = medicine["price"] * quantity
            gst_amount = item_subtotal * (medicine["gst_rate"] / 100)
            items.append({
                "medicine_id": medicine_id,
                "name_english": medicine["name_english"],
                "name_hindi": medicine.get("name_hindi", ""),
                "brand": medicine.get("brand", ""),
                "category": medicine["category"],
                "price": medicine["price"],
                "gst_rate": medicine["gst_rate"],
                "stock_qty": medicine["stock_qty"],
                "unit": medicine["unit"],
                "requires_prescription": medicine["requires_prescription"],
                "quantity": quantity,
                "subtotal": item_subtotal,
                "gst_amount": gst_amount,
                "total": item_subtotal + gst_amount,
            })
    return items


def calculate_totals(items: list = None) -> dict:
    """Calculate cart totals: subtotal, GST, grand total."""
    if items is None:
        items = get_cart_items()

    subtotal = sum(item["subtotal"] for item in items)
    gst = sum(item["gst_amount"] for item in items)
    grand_total = subtotal + gst

    return {
        "subtotal": round(subtotal, 2),
        "gst": round(gst, 2),
        "grand_total": round(grand_total, 2),
        "item_count": sum(item["quantity"] for item in items),
        "unique_items": len(items),
    }


def clear_cart():
    """Reset cart to empty."""
    st.session_state.cart = {}


def cart_has_prescription_items() -> bool:
    """Check if any cart item requires prescription."""
    items = get_cart_items()
    return any(item["requires_prescription"] for item in items)


def get_cart_count() -> int:
    """Get total items in cart."""
    init_cart()
    return sum(st.session_state.cart.values())
