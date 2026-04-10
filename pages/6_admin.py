"""
Aushdhalaya — Admin Dashboard
Inventory CRUD, order queue, EV fleet, analytics, zone management.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from modules.auth import require_admin, get_all_users
from modules.medicine import (
    get_all_medicines, add_medicine, update_medicine,
    get_low_stock, get_expiring_soon, get_categories
)
from modules.order import get_all_orders, update_order_status, cancel_order, get_order_by_id
from modules.delivery import (
    get_all_zones, get_all_evs, assign_ev, create_delivery,
    batch_orders, get_deliveries, update_delivery_status,
    update_ev_battery
)
from modules.cart import init_cart
from db import get_connection
from config import MEDICINE_CATEGORIES, MEDICINE_UNITS, GST_RATES, ORDER_STATUSES, EV_STATUSES

st.set_page_config(page_title="Admin — Aushdhalaya", page_icon="⚙️", layout="wide")

require_admin()
init_cart()

# ─── Header ─────────────────────────────────────────────────────────
st.markdown("""
<div style="text-align:center; margin-bottom:2.5rem; padding: 2rem; background: rgba(15, 23, 42, 0.4); border: 1px solid rgba(0, 229, 255, 0.1); border-radius: 20px; backdrop-filter: blur(12px); box-shadow: 0 10px 30px rgba(0,0,0,0.3);">
    <h1 style="background: linear-gradient(135deg, #00E5FF, #FFFFFF); -webkit-background-clip: text; -webkit-text-fill-color: transparent; font-size: 3rem; font-weight: 900; letter-spacing: -1px; text-shadow: 0 0 15px rgba(0, 229, 255, 0.2); margin-bottom: 0.5rem;">
        ⚙️ Admin Dashboard — व्यवस्थापक
    </h1>
    <p style="color: #94A3B8; font-size: 1.15rem; font-weight: 500;">Manage inventory, orders, EV fleet, and analytics</p>
</div>
""", unsafe_allow_html=True)

# ─── Overview Metrics ───────────────────────────────────────────────
all_orders = get_all_orders()
all_medicines = get_all_medicines()
low_stock = get_low_stock()
expiring = get_expiring_soon()
all_evs = get_all_evs()

m1, m2, m3, m4, m5, m6 = st.columns(6)
with m1:
    st.metric("📦 Total Orders", len(all_orders))
with m2:
    pending = [o for o in all_orders if o["order_status"] == "placed"]
    st.metric("🆕 Pending", len(pending))
with m3:
    revenue = sum(o["total_amount"] for o in all_orders if o["order_status"] != "cancelled")
    st.metric("💰 Revenue", f"₹{revenue:,.0f}")
with m4:
    st.metric("💊 Medicines", len(all_medicines))
with m5:
    st.metric("⚠️ Low Stock", len(low_stock))
with m6:
    available_evs = [e for e in all_evs if e["status"] == "available"]
    st.metric("🔋 EVs Available", f"{len(available_evs)}/{len(all_evs)}")

# Low stock alert banner
if low_stock:
    names = ", ".join([m["name_english"] for m in low_stock[:5]])
    st.warning(f"⚠️ **Low Stock Alert:** {names}{' and more...' if len(low_stock) > 5 else ''}")

if expiring:
    names = ", ".join([m["name_english"] for m in expiring[:5]])
    st.warning(f"⏰ **Expiring Soon:** {names}{' and more...' if len(expiring) > 5 else ''}")

st.markdown("---")

# ─── Tabs ────────────────────────────────────────────────────────────
tab_orders, tab_inventory, tab_ev, tab_dispatch, tab_analytics, tab_export = st.tabs([
    "📦 Orders", "💊 Inventory", "🔋 EV Fleet", "🚚 Dispatch", "📊 Analytics", "📥 Export"
])

# ═══════════════════════════════════════════════════════════════════
# TAB 1: ORDERS
# ═══════════════════════════════════════════════════════════════════
with tab_orders:
    st.markdown("### 📦 Order Queue")

    order_tabs = st.tabs(["🆕 New", "📦 Packed", "🚚 In Transit", "✅ Delivered", "❌ Cancelled", "📋 All"])

    tab_statuses = ["placed", "packed", "in_transit", "delivered", "cancelled", None]

    for tab, status in zip(order_tabs, tab_statuses):
        tab_key = status if status else "all"
        with tab:
            filtered = get_all_orders(status) if status else all_orders

            if not filtered:
                st.info("No orders in this category.")
                continue

            for order in filtered:
                with st.container(border=True):
                    c1, c2, c3, c4 = st.columns([1.5, 2, 1.5, 2])

                    with c1:
                        st.markdown(f"**Order #{order['id']}**")
                        st.caption(f"📅 {order['created_at']}")

                    with c2:
                        st.markdown(f"👤 **{order.get('full_name', 'N/A')}**")
                        st.caption(f"📱 {order.get('phone', '')} | 🏘️ {order.get('village_name', '')}")

                    with c3:
                        st.markdown(f"**₹{order['total_amount']:,.2f}**")
                        st.caption(f"💳 {order['payment_mode']}")

                    with c4:
                        current_status = order["order_status"]
                        # Status transition buttons
                        if current_status == "placed":
                            if st.button("📦 Mark Packed", key=f"pack_{tab_key}_{order['id']}"):
                                update_order_status(order["id"], "packed")
                                st.rerun()
                        elif current_status == "packed":
                            if st.button("🚚 Mark Ready for Dispatch", key=f"dispatch_{tab_key}_{order['id']}"):
                                update_order_status(order["id"], "assigned")
                                st.rerun()
                        elif current_status == "assigned":
                            if st.button("🛵 Mark In Transit", key=f"transit_{tab_key}_{order['id']}"):
                                update_order_status(order["id"], "in_transit")
                                st.rerun()
                        elif current_status == "in_transit":
                            if st.button("✅ Mark Delivered", key=f"deliver_{tab_key}_{order['id']}"):
                                update_order_status(order["id"], "delivered")
                                st.rerun()

                        if current_status in ("placed", "packed"):
                            if st.button(f"❌ Cancel", key=f"admin_cancel_{tab_key}_{order['id']}"):
                                cancel_order(order["id"])
                                st.rerun()

# ═══════════════════════════════════════════════════════════════════
# TAB 2: INVENTORY
# ═══════════════════════════════════════════════════════════════════
with tab_inventory:
    st.markdown("### 💊 Medicine Inventory")

    inv_tab1, inv_tab2, inv_tab3 = st.tabs(["📋 All Medicines", "➕ Add Medicine", "⚠️ Alerts"])

    with inv_tab1:
        if all_medicines:
            df = pd.DataFrame(all_medicines)
            display_cols = ["id", "name_english", "name_hindi", "brand", "category",
                           "price", "gst_rate", "stock_qty", "unit", "requires_prescription",
                           "expiry_date", "reorder_level"]
            available_cols = [c for c in display_cols if c in df.columns]
            df_display = df[available_cols]

            # Highlight low stock
            st.dataframe(
                df_display,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "id": st.column_config.NumberColumn("ID", width="small"),
                    "name_english": st.column_config.TextColumn("Name (EN)", width="medium"),
                    "name_hindi": st.column_config.TextColumn("Name (HI)", width="medium"),
                    "price": st.column_config.NumberColumn("Price (₹)", format="₹%.2f"),
                    "stock_qty": st.column_config.ProgressColumn("Stock", min_value=0, max_value=300),
                    "gst_rate": st.column_config.NumberColumn("GST %", format="%.1f%%"),
                    "requires_prescription": st.column_config.CheckboxColumn("Rx?"),
                },
            )

            # Inline edit
            st.markdown("#### ✏️ Quick Edit")
            med_id = st.number_input("Medicine ID to edit", min_value=1, step=1)
            edit_col1, edit_col2 = st.columns(2)
            with edit_col1:
                new_stock = st.number_input("New Stock Qty", min_value=0, value=0)
            with edit_col2:
                new_price = st.number_input("New Price (₹)", min_value=0.0, value=0.0, step=0.5)

            if st.button("💾 Update", key="update_med"):
                updates = {}
                if new_stock > 0:
                    updates["stock_qty"] = new_stock
                if new_price > 0:
                    updates["price"] = new_price
                if updates:
                    if update_medicine(med_id, updates):
                        st.success(f"✅ Medicine #{med_id} updated!")
                        st.rerun()
                    else:
                        st.error("Update failed.")

    with inv_tab2:
        with st.form("add_medicine_form"):
            st.markdown("#### ➕ Add New Medicine")

            am_col1, am_col2 = st.columns(2)
            with am_col1:
                name_en = st.text_input("Name (English) *")
                name_hi = st.text_input("Name (Hindi)")
                brand = st.text_input("Brand")
                category = st.selectbox("Category *", list(MEDICINE_CATEGORIES.keys()))
                price = st.number_input("Price (₹) *", min_value=0.01, step=0.5)
            with am_col2:
                gst_rate = st.selectbox("GST Rate", [0.0, 5.0, 12.0, 18.0], index=2)
                stock_qty = st.number_input("Stock Qty", min_value=0, value=50)
                unit = st.selectbox("Unit", MEDICINE_UNITS)
                requires_rx = st.checkbox("Requires Prescription")
                reorder_level = st.number_input("Reorder Level", min_value=1, value=10)

            description = st.text_area("Description", placeholder="Usage, dosage, composition...")
            expiry_date = st.date_input("Expiry Date")

            if st.form_submit_button("➕ Add Medicine", use_container_width=True, type="primary"):
                if not name_en:
                    st.error("Name is required.")
                else:
                    med_data = {
                        "name_english": name_en, "name_hindi": name_hi,
                        "brand": brand, "category": category,
                        "description": description, "price": price,
                        "gst_rate": gst_rate, "stock_qty": stock_qty,
                        "unit": unit, "requires_prescription": 1 if requires_rx else 0,
                        "expiry_date": expiry_date.strftime("%Y-%m-%d"),
                        "reorder_level": reorder_level,
                    }
                    new_id = add_medicine(med_data)
                    if new_id:
                        st.success(f"✅ Medicine added with ID #{new_id}")
                        st.rerun()

    with inv_tab3:
        st.markdown("#### ⚠️ Low Stock Items")
        if low_stock:
            for med in low_stock:
                with st.container(border=True):
                    lc1, lc2, lc3 = st.columns([3, 1, 1])
                    with lc1:
                        st.markdown(f"**{med['name_english']}** ({med.get('brand', '')})")
                    with lc2:
                        st.metric("Stock", med["stock_qty"])
                    with lc3:
                        st.metric("Reorder at", med["reorder_level"])
        else:
            st.success("✅ All medicines have sufficient stock!")

        st.markdown("#### ⏰ Expiring Soon (30 days)")
        if expiring:
            for med in expiring:
                st.warning(f"**{med['name_english']}** — Expires: {med['expiry_date']}")
        else:
            st.success("✅ No medicines expiring soon!")

# ═══════════════════════════════════════════════════════════════════
# TAB 3: EV FLEET
# ═══════════════════════════════════════════════════════════════════
with tab_ev:
    st.markdown("### 🔋 EV Fleet Management")

    if all_evs:
        for ev in all_evs:
            with st.container(border=True):
                ev_col1, ev_col2, ev_col3, ev_col4 = st.columns([2, 1.5, 1.5, 2])

                with ev_col1:
                    st.markdown(f"### 🛵 {ev['vehicle_name']}")
                    st.caption(f"📋 {ev['vehicle_number']}")

                with ev_col2:
                    battery_color = "normal" if ev["current_battery_pct"] > 20 else "inverse"
                    st.metric("🔋 Battery", f"{ev['current_battery_pct']}%")

                with ev_col3:
                    status_emoji = {
                        "available": "✅", "on_route": "🚚",
                        "charging": "🔌", "maintenance": "🔧"
                    }
                    st.markdown(f"**Status:** {status_emoji.get(ev['status'], '❓')} {ev['status'].title()}")
                    st.caption(f"Range: {ev['battery_capacity_km']} km")

                with ev_col4:
                    new_battery = st.number_input(
                        f"Battery %", min_value=0, max_value=100,
                        value=ev["current_battery_pct"],
                        key=f"batt_{ev['id']}"
                    )
                    if st.button("🔋 Update", key=f"upd_batt_{ev['id']}"):
                        update_ev_battery(ev["id"], new_battery)
                        st.success(f"Battery updated for {ev['vehicle_name']}")
                        st.rerun()

                    if ev["current_battery_pct"] < 20:
                        st.error("⚠️ Low battery! Charge needed.")

    # Zone overview
    st.markdown("---")
    st.markdown("### 🗺️ Village Zones")

    zones = get_all_zones()
    if zones:
        zone_df = pd.DataFrame(zones)
        st.dataframe(zone_df, use_container_width=True, hide_index=True)

# ═══════════════════════════════════════════════════════════════════
# TAB 4: DISPATCH
# ═══════════════════════════════════════════════════════════════════
with tab_dispatch:
    st.markdown("### 🚚 EV Dispatch Center")

    zones = get_all_zones()
    drivers = get_all_users(role="driver")

    if not zones:
        st.warning("No zones configured.")
    else:
        selected_zone = st.selectbox(
            "Select Zone",
            options=zones,
            format_func=lambda z: f"{z['zone_name']} (Dispatch: {z['delivery_days']}, {z['distance_km']} km)",
        )

        if selected_zone:
            st.markdown(f"**Zone:** {selected_zone['zone_name']}")
            st.caption(f"PIN codes: {selected_zone['pin_codes']} | Distance: {selected_zone['distance_km']} km")

            # Find eligible EV
            eligible_ev = assign_ev(selected_zone["id"])
            if eligible_ev:
                st.success(f"🛵 Eligible EV: **{eligible_ev['vehicle_name']}** ({eligible_ev['vehicle_number']}) — Battery: {eligible_ev['current_battery_pct']}%")
            else:
                st.error("❌ No EV with sufficient battery for this zone. Please charge a vehicle first.")

            # Get batchable orders
            batchable = batch_orders(selected_zone["id"])

            if batchable:
                st.markdown(f"#### 📦 Orders Ready for Dispatch ({len(batchable)})")
                for order in batchable:
                    st.markdown(
                        f"- Order #{order['order_id']} — {order.get('full_name', 'N/A')} "
                        f"({order.get('village_name', '')}) — ₹{order.get('total_amount', 0):,.2f}"
                    )

                # Dispatch form
                if eligible_ev and drivers:
                    selected_driver = st.selectbox(
                        "Assign Driver",
                        options=drivers,
                        format_func=lambda d: f"{d['full_name']} ({d['phone']})",
                    )

                    if st.button("🚀 Dispatch Now", type="primary", use_container_width=True):
                        for order in batchable:
                            result = create_delivery(
                                order_id=order["order_id"],
                                ev_id=eligible_ev["id"],
                                driver_id=selected_driver["id"],
                                zone_id=selected_zone["id"],
                            )
                            if result["success"]:
                                st.success(
                                    f"✅ Order #{order['order_id']} dispatched! "
                                    f"OTP: **{result['otp']}** | ETA: {result['estimated_eta']}"
                                )
                            else:
                                st.error(f"❌ Order #{order['order_id']}: {result.get('message', 'Failed')}")
                        st.rerun()

                elif not drivers:
                    st.warning("No drivers available. Please add users with 'driver' role.")

            else:
                st.info("No orders pending for this zone.")

    # Active deliveries
    st.markdown("---")
    st.markdown("### 📍 Active Deliveries")
    active_deliveries = get_deliveries()
    if active_deliveries:
        for d in active_deliveries:
            with st.container(border=True):
                dc1, dc2, dc3 = st.columns([2, 2, 1.5])
                with dc1:
                    st.markdown(f"**Order #{d['order_id']}** → {d.get('customer_name', 'N/A')}")
                    st.caption(f"📱 {d.get('customer_phone', '')} | 🏘️ {d.get('village_name', '')}")
                with dc2:
                    st.markdown(f"🛵 {d.get('vehicle_name', '')} ({d.get('vehicle_number', '')})")
                    st.caption(f"👤 Driver: {d.get('driver_name', 'N/A')} | 🗺️ {d.get('zone_name', '')}")
                with dc3:
                    st.markdown(f"**Status:** {d['status'].title()}")
                    if d.get("estimated_eta"):
                        st.caption(f"ETA: {d['estimated_eta']}")
    else:
        st.info("No active deliveries.")

# ═══════════════════════════════════════════════════════════════════
# TAB 5: ANALYTICS
# ═══════════════════════════════════════════════════════════════════
with tab_analytics:
    st.markdown("### 📊 Analytics Dashboard")

    if all_orders:
        df_orders = pd.DataFrame(all_orders)
        df_orders["created_at"] = pd.to_datetime(df_orders["created_at"])

        # Filter cancelled
        df_active = df_orders[df_orders["order_status"] != "cancelled"]

        chart_col1, chart_col2 = st.columns(2)

        # Daily revenue
        with chart_col1:
            st.markdown("#### 📈 Daily Revenue")
            if not df_active.empty:
                daily = df_active.groupby(df_active["created_at"].dt.date)["total_amount"].sum().reset_index()
                daily.columns = ["Date", "Revenue"]
                fig = px.line(daily, x="Date", y="Revenue", markers=True,
                              color_discrete_sequence=["#26A69A"])
                fig.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_color="#FAFAFA",
                    xaxis=dict(gridcolor="rgba(255,255,255,0.06)"),
                    yaxis=dict(gridcolor="rgba(255,255,255,0.06)"),
                )
                st.plotly_chart(fig, use_container_width=True)

        # Payment mode breakdown
        with chart_col2:
            st.markdown("#### 💳 Payment Mode Breakdown")
            if not df_active.empty:
                payment_counts = df_active["payment_mode"].value_counts().reset_index()
                payment_counts.columns = ["Payment Mode", "Count"]
                fig2 = px.pie(payment_counts, names="Payment Mode", values="Count",
                              color_discrete_sequence=px.colors.qualitative.Set2)
                fig2.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_color="#FAFAFA",
                )
                st.plotly_chart(fig2, use_container_width=True)

        chart_col3, chart_col4 = st.columns(2)

        # Orders by village
        with chart_col3:
            st.markdown("#### 🏘️ Orders by Village")
            if "village_name" in df_active.columns:
                village_counts = df_active["village_name"].value_counts().reset_index()
                village_counts.columns = ["Village", "Orders"]
                fig3 = px.bar(village_counts, x="Village", y="Orders",
                              color_discrete_sequence=["#27AE60"])
                fig3.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_color="#FAFAFA",
                    xaxis=dict(gridcolor="rgba(255,255,255,0.06)"),
                    yaxis=dict(gridcolor="rgba(255,255,255,0.06)"),
                )
                st.plotly_chart(fig3, use_container_width=True)

        # Order status breakdown
        with chart_col4:
            st.markdown("#### 📦 Order Status Distribution")
            status_counts = df_orders["order_status"].value_counts().reset_index()
            status_counts.columns = ["Status", "Count"]
            fig4 = px.bar(status_counts, x="Status", y="Count",
                          color="Status",
                          color_discrete_map={
                              "placed": "#3498DB", "packed": "#F39C12",
                              "assigned": "#9B59B6", "in_transit": "#E67E22",
                              "delivered": "#27AE60", "cancelled": "#E74C3C",
                          })
            fig4.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font_color="#FAFAFA",
                showlegend=False,
                xaxis=dict(gridcolor="rgba(255,255,255,0.06)"),
                yaxis=dict(gridcolor="rgba(255,255,255,0.06)"),
            )
            st.plotly_chart(fig4, use_container_width=True)

        # Category distribution
        st.markdown("#### 💊 Medicine Category Distribution")
        if all_medicines:
            med_df = pd.DataFrame(all_medicines)
            cat_counts = med_df["category"].value_counts().reset_index()
            cat_counts.columns = ["Category", "Count"]
            fig5 = px.bar(cat_counts, x="Category", y="Count",
                              color_discrete_sequence=["#26A69A"])
            fig5.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font_color="#FAFAFA",
                xaxis=dict(gridcolor="rgba(255,255,255,0.06)"),
                yaxis=dict(gridcolor="rgba(255,255,255,0.06)"),
            )
            st.plotly_chart(fig5, use_container_width=True)

    else:
        st.info("No orders yet. Analytics will appear once orders are placed.")

# ═══════════════════════════════════════════════════════════════════
# TAB 6: EXPORT
# ═══════════════════════════════════════════════════════════════════
with tab_export:
    st.markdown("### 📥 Export Data")

    export_col1, export_col2 = st.columns(2)

    with export_col1:
        st.markdown("#### 📦 Export Orders")
        if all_orders:
            df_export = pd.DataFrame(all_orders)
            csv_orders = df_export.to_csv(index=False).encode("utf-8")
            st.download_button(
                "📥 Download Orders CSV",
                data=csv_orders,
                file_name="aushdhalaya_orders.csv",
                mime="text/csv",
                use_container_width=True,
            )
        else:
            st.info("No orders to export.")

    with export_col2:
        st.markdown("#### 💊 Export Inventory")
        if all_medicines:
            df_med_export = pd.DataFrame(all_medicines)
            csv_meds = df_med_export.to_csv(index=False).encode("utf-8")
            st.download_button(
                "📥 Download Inventory CSV",
                data=csv_meds,
                file_name="aushdhalaya_inventory.csv",
                mime="text/csv",
                use_container_width=True,
            )
        else:
            st.info("No medicines to export.")

    st.markdown("---")
    st.markdown("#### 🔋 Export EV Fleet Data")
    if all_evs:
        df_ev = pd.DataFrame(all_evs)
        csv_evs = df_ev.to_csv(index=False).encode("utf-8")
        st.download_button(
            "📥 Download EV Fleet CSV",
            data=csv_evs,
            file_name="aushdhalaya_ev_fleet.csv",
            mime="text/csv",
            use_container_width=True,
        )
