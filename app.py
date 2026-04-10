"""
Aushdhalaya — औषधालय
Online Village Pharmacy Platform
Entry Point & Page Router
"""

import streamlit as st
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(__file__))

from db import init_db, seed_data
from modules.cart import init_cart, get_cart_count

# ─── Page Config ─────────────────────────────────────────────────────
st.set_page_config(
    page_title="Aushdhalaya — औषधालय",
    page_icon="💊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Initialise DB on first run ──────────────────────────────────────
if "db_initialised" not in st.session_state:
    init_db()
    seed_data()
    st.session_state.db_initialised = True

# ─── Initialise Cart ────────────────────────────────────────────────
init_cart()

# ─── Custom CSS ──────────────────────────────────────────────────────
st.markdown("""
<style>
    /* ─── Root Theme ─────────────────────────────────────────────── */
    :root {
        --primary: #00E5FF; /* Electric Cyan */
        --primary-light: #84FFFF;
        --primary-dark: #00838F;
        --accent: #18FFFF;
        --bg-dark: #070B14; /* Deep Abyss */
        --card-bg: rgba(15, 23, 42, 0.55);
        --text-primary: #FFFFFF;
        --text-secondary: #94A3B8;
        --glass-border: rgba(255, 255, 255, 0.08); /* Frosted Border */
        --success: #00E676;
        --warning: #FFD600;
        --danger: #FF1744;
    }

    /* ─── Global ─────────────────────────────────────────────────── */
    .stApp {
        background: radial-gradient(circle at 10% 20%, rgba(0, 229, 255, 0.05), transparent 40%),
                    radial-gradient(circle at 90% 80%, rgba(24, 255, 255, 0.03), transparent 40%),
                    #070B14;
    }

    /* ─── Sidebar ────────────────────────────────────────────────── */
    section[data-testid="stSidebar"] {
        background: rgba(7, 11, 20, 0.6) !important;
        backdrop-filter: blur(20px) !important;
        -webkit-backdrop-filter: blur(20px) !important;
        border-right: 1px solid var(--glass-border) !important;
    }

    section[data-testid="stSidebar"] .stMarkdown h1,
    section[data-testid="stSidebar"] .stMarkdown h2,
    section[data-testid="stSidebar"] .stMarkdown h3 {
        background: linear-gradient(135deg, #00E5FF, #00838F);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 800;
    }

    /* ─── Containers & Cards (Glassmorphism) ─────────────── */
    [data-testid="stVerticalBlockBorderWrapper"], div[data-testid="stExpander"], div[data-testid="stMetric"] {
        background: var(--card-bg) !important;
        backdrop-filter: blur(16px) !important;
        -webkit-backdrop-filter: blur(16px) !important;
        border: 1px solid var(--glass-border) !important;
        border-radius: 16px !important;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.25) !important;
        transition: transform 0.3s ease, border-color 0.3s ease, box-shadow 0.3s ease !important;
    }

    [data-testid="stVerticalBlockBorderWrapper"]:hover {
        transform: translateY(-4px) !important;
        border-color: rgba(0, 229, 255, 0.3) !important;
        box-shadow: 0 12px 40px 0 rgba(0, 229, 255, 0.1) !important;
    }

    /* ─── Buttons ────────────────────────────────────────────────── */
    .stButton > button {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid var(--glass-border);
        border-radius: 12px;
        backdrop-filter: blur(8px);
        font-weight: 700;
        letter-spacing: 0.5px;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        text-transform: uppercase;
    }

    .stButton > button:hover {
        border-color: var(--primary);
        box-shadow: 0 0 15px rgba(0, 229, 255, 0.25);
        transform: translateY(-2px);
    }

    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #00B4DB, #0083B0);
        color: white;
        border: none;
        box-shadow: 0 4px 15px rgba(0, 180, 219, 0.4);
    }

    div[data-testid="stMetric"] label {
        color: var(--text-secondary) !important;
        font-size: 0.9rem !important;
        font-weight: 500 !important;
    }

    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        color: #FFFFFF !important;
        font-weight: 800 !important;
        text-shadow: 0 0 10px rgba(0, 229, 255, 0.3) !important;
    }

    /* ─── Form inputs ────────────────────────────────────────────── */
    .stTextInput > div > div > input,
    .stNumberInput > div > div > input,
    .stSelectbox > div > div,
    .stTextArea textarea {
        border-radius: 10px !important;
        border: 1px solid var(--glass-border) !important;
        background: rgba(10, 15, 25, 0.6) !important;
        color: white !important;
    }
    
    .stTextInput > div > div > input:focus {
        border-color: var(--primary) !important;
        box-shadow: 0 0 0 1px var(--primary) !important;
    }

    /* ─── Tabs ───────────────────────────────────────────────────── */
    .stTabs [data-baseweb="tab-list"] {
        gap: 12px;
        background: transparent;
    }

    .stTabs [data-baseweb="tab"] {
        border-radius: 10px 10px 0 0;
        padding: 10px 24px;
        background: rgba(255,255,255,0.02);
        border: 1px solid var(--glass-border);
        border-bottom: none;
        font-weight: 600;
    }

    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, rgba(0, 229, 255, 0.15), rgba(0, 131, 143, 0.15)) !important;
        border-bottom: 2px solid var(--primary) !important;
        color: var(--primary) !important;
    }

    /* ─── Data frames ────────────────────────────────────────────── */
    .stDataFrame {
        border-radius: 12px;
        overflow: hidden;
        border: 1px solid var(--glass-border);
    }

    /* ─── Badge styles ───────────────────────────────────────────── */
    .badge-in-stock {
        background: linear-gradient(135deg, #10B981, #34D399); /* Accessible Green */
        color: #064E3B; /* High contrast text */
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 700;
    }
    .badge-low-stock {
        background: linear-gradient(135deg, #F59E0B, #FBBF24);
        color: #78350F;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 700;
    }
    .badge-out-of-stock {
        background: linear-gradient(135deg, #EF4444, #F87171);
        color: #450A0A;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 700;
    }
    .badge-prescription {
        background: linear-gradient(135deg, #8B5CF6, #A78BFA);
        color: #2E1065;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 700;
    }

    /* ─── Hero section ───────────────────────────────────────────── */
    .hero-container {
        background: rgba(15, 23, 42, 0.55);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        border: 1px solid rgba(0, 229, 255, 0.15);
        border-radius: 20px;
        padding: 3rem 2rem;
        text-align: center;
        margin-bottom: 2.5rem;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3), inset 0 0 32px rgba(0, 229, 255, 0.05);
        position: relative;
        overflow: hidden;
    }
    .hero-container::before {
        content: '';
        position: absolute;
        top: -50%; left: -50%; width: 200%; height: 200%;
        background: radial-gradient(circle at center, rgba(0, 229, 255, 0.05) 0%, transparent 50%);
        pointer-events: none;
    }
    .hero-title {
        font-size: 3.2rem;
        font-weight: 900;
        background: linear-gradient(135deg, #00E5FF, #FFFFFF);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
        letter-spacing: -1px;
        text-shadow: 0 0 20px rgba(0, 229, 255, 0.15);
    }
    .hero-subtitle {
        color: var(--text-primary);
        font-size: 1.2rem;
        font-weight: 500;
    }
    .hero-tagline {
        color: var(--accent);
        font-size: 1.1rem;
        font-style: italic;
        margin-top: 0.5rem;
    }

    /* ─── Medicine card ──────────────────────────────────────────── */
    .medicine-card {
        background: var(--card-bg);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 1rem;
        transition: all 0.3s ease;
        height: 100%;
    }
    .medicine-card:hover {
        border-color: var(--primary);
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(0,0,0,0.3);
    }
    .medicine-name {
        font-size: 1rem;
        font-weight: 700;
        color: var(--text-primary);
        margin-bottom: 2px;
    }
    .medicine-hindi {
        color: var(--text-secondary);
        font-size: 0.85rem;
    }
    .medicine-price {
        font-size: 1.25rem;
        font-weight: 700;
        color: var(--primary-light);
    }
    .medicine-category {
        color: var(--accent);
        font-size: 0.8rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }

    /* ─── Status badges ──────────────────────────────────────────── */
    .status-placed { background: #3498DB; color: white; padding: 3px 10px; border-radius: 12px; font-size: 0.75rem; }
    .status-packed { background: #F39C12; color: white; padding: 3px 10px; border-radius: 12px; font-size: 0.75rem; }
    .status-assigned { background: #9B59B6; color: white; padding: 3px 10px; border-radius: 12px; font-size: 0.75rem; }
    .status-in_transit { background: #E67E22; color: white; padding: 3px 10px; border-radius: 12px; font-size: 0.75rem; }
    .status-delivered { background: #27AE60; color: white; padding: 3px 10px; border-radius: 12px; font-size: 0.75rem; }
    .status-cancelled { background: #E74C3C; color: white; padding: 3px 10px; border-radius: 12px; font-size: 0.75rem; }

    /* ─── Scrollbar ──────────────────────────────────────────────── */
    ::-webkit-scrollbar {
        width: 6px;
    }
    ::-webkit-scrollbar-track {
        background: var(--bg-dark);
    }
    ::-webkit-scrollbar-thumb {
        background: var(--primary-dark);
        border-radius: 3px;
    }
</style>
""", unsafe_allow_html=True)

# ─── Sidebar ─────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 💊 Aushdhalaya")
    st.markdown("##### औषधालय")
    st.caption("Online Village Pharmacy")
    st.markdown("---")

    if "user_id" in st.session_state and st.session_state.user_id:
        st.markdown(f"👤 **{st.session_state.get('user_name', 'User')}**")
        st.caption(f"Role: {st.session_state.get('role', 'customer').title()}")
        st.caption(f"📍 {st.session_state.get('village', '')}")

        cart_count = get_cart_count()
        if cart_count > 0:
            st.markdown(f"🛒 **Cart: {cart_count} items**")

        st.markdown("---")

        if st.button("🚪 Logout", use_container_width=True):
            from modules.auth import logout
            logout()
            st.rerun()
    else:
        st.info("🔒 Please login to get started")

    st.markdown("---")
    st.caption("v1.0 | Made with ❤️ for Rural India")
    st.caption("🔋 Powered by EV Delivery")

# ─── Main Content ────────────────────────────────────────────────────
st.markdown("""
<div class="hero-container">
    <div class="hero-title">💊 Aushdhalaya — औषधालय</div>
    <div class="hero-subtitle">Online Village Pharmacy Platform</div>
    <div class="hero-tagline">"Aapki Dawaai, Aapke Dwaar" — Your Medicine, At Your Doorstep</div>
</div>
""", unsafe_allow_html=True)

if "user_id" in st.session_state and st.session_state.user_id:
    st.markdown("### 🏠 Welcome back!")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("🛒 Cart Items", get_cart_count())
    with col2:
        from modules.order import get_user_orders
        orders = get_user_orders(st.session_state.user_id)
        st.metric("📦 My Orders", len(orders))
    with col3:
        active_orders = [o for o in orders if o["order_status"] not in ("delivered", "cancelled")]
        st.metric("🚚 Active Orders", len(active_orders))
    with col4:
        total_spent = sum(o["total_amount"] for o in orders if o["order_status"] != "cancelled")
        st.metric("💰 Total Spent", f"₹{total_spent:,.0f}")

    st.markdown("---")
    st.markdown("### 🧭 Quick Navigation")

    nav_col1, nav_col2, nav_col3 = st.columns(3)
    with nav_col1:
        st.page_link("pages/2_catalogue.py", label="🏪 Browse Medicines", icon="💊", use_container_width=True)
    with nav_col2:
        st.page_link("pages/3_cart.py", label="🛒 View Cart", icon="🛒", use_container_width=True)
    with nav_col3:
        st.page_link("pages/5_orders.py", label="📦 My Orders", icon="📦", use_container_width=True)

    if st.session_state.get("role") in ["admin", "superadmin"]:
        st.markdown("### 🔧 Admin Panel")
        st.page_link("pages/6_admin.py", label="⚙️ Admin Dashboard", icon="⚙️", use_container_width=True)

else:
    st.markdown("### 🌿 Why Aushdhalaya?")

    feat_col1, feat_col2, feat_col3 = st.columns(3)

    with feat_col1:
        st.markdown("""
        #### 🏥 Village-First Healthcare
        Medicines delivered right to your village doorstep.
        No need to travel to the city for essential medicines.
        """)

    with feat_col2:
        st.markdown("""
        #### 🔋 Eco-Friendly EV Delivery
        All deliveries via electric vehicles — good for
        your health and the environment.
        """)

    with feat_col3:
        st.markdown("""
        #### 💰 Affordable Pricing
        Transparent pricing with GST breakdown.
        Cash on Delivery available for all orders.
        """)

    st.markdown("---")

    st.markdown("### 🚀 Get Started")
    st.page_link("pages/1_login.py", label="🔐 Login / Register", icon="🔐", use_container_width=True)

    st.markdown("---")

    # Features grid
    st.markdown("### ✨ Platform Features")
    f1, f2 = st.columns(2)
    with f1:
        st.markdown("- 🔍 **Search** medicines in Hindi & English")
        st.markdown("- 🛒 **Easy ordering** with real-time GST calculation")
        st.markdown("- 📄 **PDF invoices** for every order")
        st.markdown("- 💳 **Multiple payment options** — COD, UPI, Card")
    with f2:
        st.markdown("- 🚚 **EV delivery** with OTP verification")
        st.markdown("- 📱 **SMS notifications** for order updates")
        st.markdown("- 🔒 **Secure** — bcrypt encrypted passwords")
        st.markdown("- 📊 **Track orders** in real-time")
