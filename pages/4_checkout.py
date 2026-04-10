"""
Aushdhalaya — Checkout Page
Address selection, payment mode, order confirmation, invoice download.
"""

import streamlit as st
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from modules.auth import require_login
from modules.cart import (
    init_cart, get_cart_items, calculate_totals,
    cart_has_prescription_items, clear_cart
)
from modules.order import place_order
from db import get_connection
from config import PAYMENT_MODES, INDIAN_STATES, PRESCRIPTIONS_DIR, ALLOWED_UPLOAD_EXTENSIONS, MAX_UPLOAD_SIZE_MB
import uuid

st.set_page_config(page_title="Checkout — Aushdhalaya", page_icon="✅", layout="wide")

require_login()
init_cart()

# ─── Header ─────────────────────────────────────────────────────────
st.markdown("""
<div style="text-align:center; margin-bottom:2.5rem; padding: 2rem; background: rgba(15, 23, 42, 0.4); border: 1px solid rgba(0, 229, 255, 0.1); border-radius: 20px; backdrop-filter: blur(12px); box-shadow: 0 10px 30px rgba(0,0,0,0.3);">
    <h1 style="background: linear-gradient(135deg, #00E5FF, #FFFFFF); -webkit-background-clip: text; -webkit-text-fill-color: transparent; font-size: 3rem; font-weight: 900; letter-spacing: -1px; text-shadow: 0 0 15px rgba(0, 229, 255, 0.2); margin-bottom: 0.5rem;">
        💳 Secure Checkout — सुरक्षित चेकआउट
    </h1>
    <p style="color: #94A3B8; font-size: 1.15rem; font-weight: 500;">Complete your order securely</p>
</div>
""", unsafe_allow_html=True)

# ─── Check cart ─────────────────────────────────────────────────────
items = get_cart_items()
totals = calculate_totals(items)

if not items:
    st.warning("🛒 Your cart is empty!")
    st.page_link("pages/2_catalogue.py", label="🏪 Browse Catalogue", use_container_width=True)
    st.stop()

# ─── Order placed state ────────────────────────────────────────────
if "order_placed" in st.session_state and st.session_state.order_placed:
    st.success(f"✅ Order #{st.session_state.last_order_id} placed successfully!")
    st.balloons()

    if st.session_state.get("invoice_path") and os.path.exists(st.session_state.invoice_path):
        with open(st.session_state.invoice_path, "rb") as f:
            st.download_button(
                "📄 Download Invoice PDF",
                data=f,
                file_name=os.path.basename(st.session_state.invoice_path),
                mime="application/pdf",
                use_container_width=True,
            )

    st.info(f"📱 SMS confirmation would be sent to {st.session_state.get('phone', 'your phone')}")

    col1, col2 = st.columns(2)
    with col1:
        st.page_link("pages/5_orders.py", label="📦 View My Orders", use_container_width=True)
    with col2:
        if st.button("🏪 Continue Shopping", use_container_width=True):
            st.session_state.order_placed = False
            st.rerun()

    st.stop()

# ─── Layout: Address + Payment | Order Summary ─────────────────────
left_col, right_col = st.columns([3, 2])

with right_col:
    # ─── Order Summary ──────────────────────────────────────────────
    st.markdown("### 📋 Order Summary")

    with st.container(border=True):
        for item in items:
            st.markdown(
                f"**{item['name_english']}** × {item['quantity']} "
                f"— ₹{item['subtotal']:.2f}"
            )

        st.markdown("---")
        st.markdown(f"**Subtotal:** ₹{totals['subtotal']:,.2f}")
        st.markdown(f"**GST:** ₹{totals['gst']:,.2f}")
        st.markdown(f"### 💎 Total: ₹{totals['grand_total']:,.2f}")

with left_col:
    # ─── Delivery Address ───────────────────────────────────────────
    st.markdown("### 📍 Delivery Address")

    # Fetch saved addresses
    conn = get_connection()
    saved_addresses = conn.execute(
        "SELECT * FROM addresses WHERE user_id = ? ORDER BY is_default DESC",
        (st.session_state.user_id,)
    ).fetchall()
    conn.close()

    selected_address_id = None

    if saved_addresses:
        address_options = []
        for addr in saved_addresses:
            addr_dict = dict(addr)
            label = (f"{addr_dict['label']} — {addr_dict.get('house_no', '')} "
                     f"{addr_dict.get('street', '')}, {addr_dict['village']}, "
                     f"{addr_dict['district']}, {addr_dict['state']} — {addr_dict['pin_code']}")
            address_options.append((addr_dict["id"], label))

        selected = st.radio(
            "Select delivery address",
            options=[a[0] for a in address_options],
            format_func=lambda x: next(a[1] for a in address_options if a[0] == x),
        )
        selected_address_id = selected

    # Add new address
    with st.expander("➕ Add New Address" if saved_addresses else "📍 Enter Delivery Address",
                      expanded=not bool(saved_addresses)):
        with st.form("address_form"):
            addr_col1, addr_col2 = st.columns(2)
            with addr_col1:
                label = st.selectbox("Label", ["Home", "Work", "Other"])
                house_no = st.text_input("House No.", placeholder="House/Flat number")
                street = st.text_input("Street", placeholder="Street / Mohalla name")
                village = st.text_input("Village *", value=st.session_state.get("village", ""),
                                        placeholder="Village/Town name")
            with addr_col2:
                district = st.text_input("District *", placeholder="District name")
                state = st.selectbox("State *", options=[""] + INDIAN_STATES)
                pin_code = st.text_input("PIN Code *",
                                          value=st.session_state.get("pin_code", ""),
                                          placeholder="6-digit PIN", max_chars=6)
                is_default = st.checkbox("Set as default address")

            save_addr = st.form_submit_button("💾 Save Address", use_container_width=True)

            if save_addr:
                if not village or not district or not state or not pin_code:
                    st.error("Please fill in all required fields.")
                else:
                    conn = get_connection()
                    if is_default:
                        conn.execute(
                            "UPDATE addresses SET is_default = 0 WHERE user_id = ?",
                            (st.session_state.user_id,)
                        )
                    cursor = conn.execute_returning("""
                        INSERT INTO addresses (user_id, label, house_no, street, village, district, state, pin_code, is_default)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (st.session_state.user_id, label, house_no, street,
                          village, district, state, pin_code, 1 if is_default else 0))
                    conn.commit()
                    selected_address_id = cursor.lastrowid
                    conn.close()
                    st.success("✅ Address saved!")
                    st.rerun()

    # ─── Payment Mode ───────────────────────────────────────────────
    st.markdown("### 💳 Payment Mode")
    payment_mode = st.selectbox("Select payment method", options=PAYMENT_MODES, index=0)

    if "UPI" in payment_mode:
        st.info("📱 UPI payment link will be sent to your registered phone number.")
    elif "Card" in payment_mode:
        st.info("💳 You will be redirected to the secure payment gateway.")

    # ─── Prescription Upload ────────────────────────────────────────
    prescription_path = None
    if cart_has_prescription_items():
        st.markdown("### 📋 Prescription Upload")
        st.warning("⚠️ Some medicines in your cart require a prescription. Please upload below.")

        uploaded_file = st.file_uploader(
            "Upload prescription",
            type=["jpg", "jpeg", "png", "pdf"],
            help=f"Max {MAX_UPLOAD_SIZE_MB}MB. Accepted: JPG, PNG, PDF"
        )

        if uploaded_file:
            os.makedirs(PRESCRIPTIONS_DIR, exist_ok=True)
            ext = os.path.splitext(uploaded_file.name)[1]
            filename = f"{uuid.uuid4().hex}{ext}"
            prescription_path = os.path.join(PRESCRIPTIONS_DIR, filename)
            with open(prescription_path, "wb") as f:
                f.write(uploaded_file.read())
            st.success("✅ Prescription uploaded!")

    # ─── Special Notes ──────────────────────────────────────────────
    notes = st.text_area("📝 Special Instructions (Optional)",
                          placeholder="Any special delivery instructions...")

    # ─── Confirm Order ──────────────────────────────────────────────
    st.markdown("---")

    can_order = True
    if not selected_address_id:
        st.warning("⚠️ Please select or add a delivery address.")
        can_order = False

    if cart_has_prescription_items() and not prescription_path:
        st.warning("⚠️ Please upload a prescription for prescription-required medicines.")
        can_order = False

    if can_order:
        if st.button("🎉 Place Order — ₹{:,.2f}".format(totals["grand_total"]),
                      use_container_width=True, type="primary"):
            with st.spinner("Placing your order..."):
                result = place_order(
                    user_id=st.session_state.user_id,
                    address_id=selected_address_id,
                    cart_items=items,
                    payment_mode=payment_mode,
                    prescription_path=prescription_path,
                    notes=notes,
                )

                if result["success"]:
                    st.session_state.order_placed = True
                    st.session_state.last_order_id = result["order_id"]
                    st.session_state.invoice_path = result.get("invoice_path")
                    clear_cart()
                    st.rerun()
                else:
                    st.error(f"❌ {result.get('message', 'Order placement failed.')}")
