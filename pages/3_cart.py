"""
Aushdhalaya — Shopping Cart Page
Cart view with GST summary, quantity adjustment, prescription check.
"""

import streamlit as st
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from modules.auth import require_login
from modules.cart import (
    init_cart, get_cart_items, calculate_totals,
    update_cart_quantity, remove_from_cart, clear_cart,
    cart_has_prescription_items
)

st.set_page_config(page_title="Cart — Aushdhalaya", page_icon="🛒", layout="wide")

require_login()
init_cart()

# ─── Header ─────────────────────────────────────────────────────────
st.markdown("""
<div style="text-align:center; margin-bottom:2.5rem; padding: 2rem; background: rgba(15, 23, 42, 0.4); border: 1px solid rgba(0, 229, 255, 0.1); border-radius: 20px; backdrop-filter: blur(12px); box-shadow: 0 10px 30px rgba(0,0,0,0.3);">
    <h1 style="background: linear-gradient(135deg, #00E5FF, #FFFFFF); -webkit-background-clip: text; -webkit-text-fill-color: transparent; font-size: 3rem; font-weight: 900; letter-spacing: -1px; text-shadow: 0 0 15px rgba(0, 229, 255, 0.2); margin-bottom: 0.5rem;">
        🛒 Your Cart — आपकी कार्ट
    </h1>
    <p style="color: #94A3B8; font-size: 1.15rem; font-weight: 500;">Review your selected medicines</p>
</div>
""", unsafe_allow_html=True)

# ─── Get Cart Items ─────────────────────────────────────────────────
items = get_cart_items()
totals = calculate_totals(items)

if not items:
    st.info("🛒 Your cart is empty. Browse our catalogue to add medicines!")
    st.page_link("pages/2_catalogue.py", label="🏪 Browse Catalogue", use_container_width=True)
    st.stop()

# ─── Cart Summary Metrics ───────────────────────────────────────────
sum_col1, sum_col2, sum_col3, sum_col4 = st.columns(4)
with sum_col1:
    st.metric("🛒 Items", totals["unique_items"])
with sum_col2:
    st.metric("📦 Total Quantity", totals["item_count"])
with sum_col3:
    st.metric("💰 Subtotal", f"₹{totals['subtotal']:,.2f}")
with sum_col4:
    st.metric("💎 Grand Total (incl. GST)", f"₹{totals['grand_total']:,.2f}")

st.markdown("---")

# ─── Cart Items ─────────────────────────────────────────────────────
for item in items:
    with st.container(border=True):
        col1, col2, col3, col4, col5 = st.columns([3, 1.5, 1.5, 1.5, 1])

        with col1:
            st.markdown(f"**{item['name_english']}**")
            if item.get("name_hindi"):
                st.caption(f"🇮🇳 {item['name_hindi']}")
            st.caption(f"🏭 {item.get('brand', '')} | 📂 {item['category']}")
            if item.get("requires_prescription"):
                st.markdown('<span class="badge-prescription">📋 Prescription Required</span>',
                            unsafe_allow_html=True)

        with col2:
            st.markdown(f"**₹{item['price']:.2f}** / {item['unit']}")
            st.caption(f"GST: {item['gst_rate']}%")

        with col3:
            new_qty = st.number_input(
                "Qty", min_value=1, max_value=item["stock_qty"],
                value=item["quantity"],
                key=f"cart_qty_{item['medicine_id']}",
                label_visibility="collapsed"
            )
            if new_qty != item["quantity"]:
                update_cart_quantity(item["medicine_id"], new_qty)
                st.rerun()

        with col4:
            st.markdown(f"**₹{item['subtotal']:.2f}**")
            st.caption(f"+ GST: ₹{item['gst_amount']:.2f}")
            st.caption(f"= ₹{item['total']:.2f}")

        with col5:
            if st.button("🗑️", key=f"remove_{item['medicine_id']}", help="Remove from cart"):
                remove_from_cart(item["medicine_id"])
                st.rerun()

# ─── GST Breakdown ──────────────────────────────────────────────────
st.markdown("---")
st.markdown("### 📊 GST Breakdown")

with st.expander("View detailed GST calculation", expanded=False):
    for item in items:
        cgst = item["gst_amount"] / 2
        sgst = item["gst_amount"] / 2
        st.markdown(
            f"**{item['name_english']}** × {item['quantity']} → "
            f"Subtotal: ₹{item['subtotal']:.2f} | "
            f"CGST ({item['gst_rate']/2}%): ₹{cgst:.2f} | "
            f"SGST ({item['gst_rate']/2}%): ₹{sgst:.2f} | "
            f"**Total: ₹{item['total']:.2f}**"
        )

    st.markdown("---")
    fin_col1, fin_col2, fin_col3 = st.columns(3)
    with fin_col1:
        st.metric("Subtotal", f"₹{totals['subtotal']:,.2f}")
    with fin_col2:
        st.metric("Total GST", f"₹{totals['gst']:,.2f}")
    with fin_col3:
        st.metric("Grand Total", f"₹{totals['grand_total']:,.2f}")

# ─── Prescription Warning ───────────────────────────────────────────
if cart_has_prescription_items():
    st.warning("⚠️ Your cart contains medicines that require a prescription. "
               "You will need to upload a prescription during checkout.")

# ─── Actions ────────────────────────────────────────────────────────
st.markdown("---")
act_col1, act_col2, act_col3 = st.columns(3)

with act_col1:
    st.page_link("pages/2_catalogue.py", label="🏪 Continue Shopping",
                 use_container_width=True)

with act_col2:
    if st.button("🗑️ Clear Cart", use_container_width=True):
        clear_cart()
        st.rerun()

with act_col3:
    st.page_link("pages/4_checkout.py", label="✅ Proceed to Checkout →",
                 use_container_width=True)
