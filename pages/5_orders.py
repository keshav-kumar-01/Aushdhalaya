"""
Aushdhalaya — Order History & Tracking Page
View past orders, track status, download invoices.
"""

import streamlit as st
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from modules.auth import require_login
from modules.order import get_user_orders, cancel_order
from modules.cart import init_cart

st.set_page_config(page_title="Orders — Aushdhalaya", page_icon="📦", layout="wide")

require_login()
init_cart()

# ─── Header ─────────────────────────────────────────────────────────
st.markdown("""
<div style="text-align:center; margin-bottom:1.5rem;">
    <h1 style="background: linear-gradient(135deg, #2ECC71, #27AE60); -webkit-background-clip: text; -webkit-text-fill-color: transparent; font-size: 2rem;">
        📦 My Orders — मेरे ऑर्डर
    </h1>
</div>
""", unsafe_allow_html=True)

# ─── Fetch Orders ──────────────────────────────────────────────────
orders = get_user_orders(st.session_state.user_id)

if not orders:
    st.info("📭 You haven't placed any orders yet.")
    st.page_link("pages/2_catalogue.py", label="🏪 Browse Catalogue", use_container_width=True)
    st.stop()

# ─── Summary Metrics ───────────────────────────────────────────────
m1, m2, m3, m4 = st.columns(4)
with m1:
    st.metric("📦 Total Orders", len(orders))
with m2:
    active = [o for o in orders if o["order_status"] not in ("delivered", "cancelled")]
    st.metric("🚚 Active", len(active))
with m3:
    delivered = [o for o in orders if o["order_status"] == "delivered"]
    st.metric("✅ Delivered", len(delivered))
with m4:
    total_amount = sum(o["total_amount"] for o in orders if o["order_status"] != "cancelled")
    st.metric("💰 Total Spent", f"₹{total_amount:,.0f}")

st.markdown("---")

# ─── Status Filter ─────────────────────────────────────────────────
status_filter = st.selectbox(
    "Filter by status",
    options=["All", "placed", "packed", "assigned", "in_transit", "delivered", "cancelled"],
    index=0,
)

if status_filter != "All":
    orders = [o for o in orders if o["order_status"] == status_filter]

# ─── Order List ─────────────────────────────────────────────────────
for order in orders:
    status = order["order_status"]
    status_emoji = {
        "placed": "📋", "packed": "📦", "assigned": "🚛",
        "in_transit": "🚚", "delivered": "✅", "cancelled": "❌"
    }

    with st.container(border=True):
        # Header row
        hdr1, hdr2, hdr3, hdr4 = st.columns([1.5, 2, 1.5, 1.5])

        with hdr1:
            st.markdown(f"### Order #{order['id']}")
            st.caption(f"📅 {order['created_at']}")

        with hdr2:
            emoji = status_emoji.get(status, "📋")
            st.markdown(f"**Status:** {emoji} `{status.upper()}`")
            st.caption(f"💳 {order['payment_mode']} | {order['payment_status'].title()}")

        with hdr3:
            st.markdown(f"### ₹{order['total_amount']:,.2f}")
            st.caption(f"Subtotal: ₹{order['subtotal']:,.2f} + GST: ₹{order['gst_amount']:,.2f}")

        with hdr4:
            # Invoice download
            if order.get("invoice_path") and os.path.exists(order["invoice_path"]):
                with open(order["invoice_path"], "rb") as f:
                    st.download_button(
                        "📄 Invoice",
                        data=f,
                        file_name=f"invoice_{order['id']}.pdf",
                        mime="application/pdf",
                        key=f"dl_{order['id']}",
                        use_container_width=True,
                    )

            # Cancel button
            if status in ("placed", "packed"):
                if st.button(f"❌ Cancel", key=f"cancel_{order['id']}", use_container_width=True):
                    if cancel_order(order["id"]):
                        st.success(f"Order #{order['id']} cancelled. Stock restored.")
                        st.rerun()
                    else:
                        st.error("Failed to cancel order.")

        # ─── Order Tracking Timeline ────────────────────────────────
        with st.expander("📍 Track Order & View Items"):
            # Timeline
            st.markdown("#### 📍 Order Timeline")
            timeline_statuses = ["placed", "packed", "assigned", "in_transit", "delivered"]

            if status == "cancelled":
                st.error("This order has been cancelled.")
            else:
                timeline_cols = st.columns(len(timeline_statuses))
                current_idx = timeline_statuses.index(status) if status in timeline_statuses else 0

                for idx, (col, ts) in enumerate(zip(timeline_cols, timeline_statuses)):
                    with col:
                        if idx <= current_idx:
                            st.markdown(f"✅ **{ts.replace('_', ' ').title()}**")
                        else:
                            st.markdown(f"⬜ {ts.replace('_', ' ').title()}")

            # Items
            st.markdown("---")
            st.markdown("#### 🛒 Items Ordered")
            for item in order.get("items", []):
                gst_amt = item["subtotal"] * (item["gst_rate"] / 100)
                total = item["subtotal"] + gst_amt
                st.markdown(
                    f"- **{item['name_english']}** "
                    f"({item.get('brand', '')}) × {item['quantity']} "
                    f"— ₹{item['unit_price']:.2f}/{item.get('unit', 'unit')} "
                    f"→ ₹{total:.2f}"
                )

            if order.get("notes"):
                st.markdown(f"📝 **Notes:** {order['notes']}")
