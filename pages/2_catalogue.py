"""
Aushdhalaya — Medicine Catalogue Page
Browse, search, and filter medicines with Hindi/English bilingual support.
"""

import streamlit as st
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from modules.medicine import get_all_medicines, get_medicine_by_id, get_categories
from modules.cart import add_to_cart, get_cart_count, init_cart
from config import MEDICINE_CATEGORIES

st.set_page_config(page_title="Catalogue — Aushdhalaya", page_icon="🏪", layout="wide")

init_cart()

# ─── Header ─────────────────────────────────────────────────────────
st.markdown("""
<div style="text-align:center; margin-bottom:1.5rem;">
    <h1 style="background: linear-gradient(135deg, #2ECC71, #27AE60); -webkit-background-clip: text; -webkit-text-fill-color: transparent; font-size: 2rem;">
        🏪 Medicine Catalogue — दवाई कैटलॉग
    </h1>
    <p style="color: #A0ADB8;">Browse our complete range of medicines with bilingual support</p>
</div>
""", unsafe_allow_html=True)

# ─── Filters (Sidebar) ──────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🔍 Search & Filter")

    search_query = st.text_input("🔍 Search", placeholder="Search by name, brand, category...",
                                  help="Search in English or Hindi")

    categories = get_categories()
    selected_category = st.selectbox("📂 Category", options=["All"] + categories, index=0)

    price_range = st.slider("💰 Price Range (₹)", min_value=0, max_value=2000,
                            value=(0, 2000), step=10)

    show_prescription = st.checkbox("💊 Show prescription-required only", value=False)

    cart_count = get_cart_count()
    if cart_count > 0:
        st.markdown("---")
        st.markdown(f"### 🛒 Cart: **{cart_count} items**")
        st.page_link("pages/3_cart.py", label="View Cart →", use_container_width=True)

# ─── Fetch Medicines ────────────────────────────────────────────────
category_filter = selected_category if selected_category != "All" else None
search_filter = search_query if search_query else None

medicines = get_all_medicines(
    category=category_filter,
    search=search_filter,
    min_price=price_range[0],
    max_price=price_range[1],
)

if show_prescription:
    medicines = [m for m in medicines if m["requires_prescription"]]

# ─── Results Count ──────────────────────────────────────────────────
st.markdown(f"**Showing {len(medicines)} medicines**")
st.markdown("---")

# ─── Medicine Grid ──────────────────────────────────────────────────
if not medicines:
    st.warning("No medicines found matching your criteria. Try adjusting the filters.")
else:
    # Display 3 medicines per row
    for i in range(0, len(medicines), 3):
        cols = st.columns(3)
        for j, col in enumerate(cols):
            idx = i + j
            if idx < len(medicines):
                med = medicines[idx]
                with col:
                    with st.container(border=True):
                        # Category badge
                        hindi_cat = MEDICINE_CATEGORIES.get(med["category"], "")
                        st.caption(f"📂 {med['category']} {f'| {hindi_cat}' if hindi_cat else ''}")

                        # Medicine name
                        st.markdown(f"#### {med['name_english']}")
                        if med.get("name_hindi"):
                            st.caption(f"🇮🇳 {med['name_hindi']}")

                        # Brand
                        if med.get("brand"):
                            st.caption(f"🏭 {med['brand']}")

                        # Price
                        st.markdown(f"### ₹{med['price']:.2f}")
                        st.caption(f"Per {med['unit']} | GST: {med['gst_rate']}%")

                        # Stock badge
                        if med["stock_qty"] == 0:
                            st.markdown('<span class="badge-out-of-stock">❌ Out of Stock</span>',
                                        unsafe_allow_html=True)
                        elif med["stock_qty"] <= 10:
                            st.markdown(f'<span class="badge-low-stock">⚠️ Low Stock ({med["stock_qty"]} left)</span>',
                                        unsafe_allow_html=True)
                        else:
                            st.markdown(f'<span class="badge-in-stock">✅ In Stock ({med["stock_qty"]})</span>',
                                        unsafe_allow_html=True)

                        # Prescription badge
                        if med.get("requires_prescription"):
                            st.markdown('<span class="badge-prescription">📋 Prescription Required</span>',
                                        unsafe_allow_html=True)

                        st.markdown("")

                        # Detail expander
                        with st.expander("📋 Details"):
                            if med.get("description"):
                                st.write(med["description"])

                            detail_cols = st.columns(2)
                            with detail_cols[0]:
                                st.caption(f"**Unit:** {med['unit']}")
                                st.caption(f"**GST Rate:** {med['gst_rate']}%")
                            with detail_cols[1]:
                                gst_amt = med["price"] * (med["gst_rate"] / 100)
                                total = med["price"] + gst_amt
                                st.caption(f"**CGST:** ₹{gst_amt/2:.2f}")
                                st.caption(f"**SGST:** ₹{gst_amt/2:.2f}")
                                st.caption(f"**Total (incl. GST):** ₹{total:.2f}")

                            if med.get("expiry_date"):
                                st.caption(f"**Expiry:** {med['expiry_date']}")

                        # Add to cart
                        if med["stock_qty"] > 0:
                            add_col1, add_col2 = st.columns([2, 1])
                            with add_col1:
                                qty = st.number_input(
                                    "Qty", min_value=1, max_value=med["stock_qty"],
                                    value=1, key=f"qty_{med['id']}",
                                    label_visibility="collapsed"
                                )
                            with add_col2:
                                if st.button("🛒 Add", key=f"add_{med['id']}", use_container_width=True):
                                    if "user_id" not in st.session_state or not st.session_state.user_id:
                                        st.warning("Please login first!")
                                    else:
                                        result = add_to_cart(med["id"], qty)
                                        if result["success"]:
                                            st.success(result["message"])
                                            st.rerun()
                                        else:
                                            st.error(result["message"])
