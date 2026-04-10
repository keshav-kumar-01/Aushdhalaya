"""
Aushdhalaya — Login & Registration Page
"""

import streamlit as st
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from modules.auth import register_user, login_user
from config import INDIAN_STATES

st.set_page_config(page_title="Login — Aushdhalaya", page_icon="🔐", layout="centered")

# ─── Custom CSS ──────────────────────────────────────────────────────
st.markdown("""
<style>
    .stApp {
        background: radial-gradient(circle at 10% 20%, rgba(0, 229, 255, 0.05), transparent 40%),
                    radial-gradient(circle at 90% 80%, rgba(24, 255, 255, 0.03), transparent 40%),
                    #070B14;
    }
    .auth-header {
        text-align: center;
        margin-bottom: 2.5rem;
        padding: 2rem;
        background: rgba(15, 23, 42, 0.4);
        border: 1px solid rgba(0, 229, 255, 0.1);
        border-radius: 20px;
        backdrop-filter: blur(12px);
        box-shadow: 0 10px 30px rgba(0,0,0,0.3);
    }
    .auth-title {
        font-size: 3rem;
        font-weight: 900;
        background: linear-gradient(135deg, #00E5FF, #FFFFFF);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        letter-spacing: -1px;
        text-shadow: 0 0 15px rgba(0, 229, 255, 0.2);
        margin-bottom: 0.5rem;
    }
    .auth-subtitle {
        color: #94A3B8;
        font-size: 1.15rem;
        font-weight: 500;
    }
</style>
""", unsafe_allow_html=True)

# ─── Check if already logged in ─────────────────────────────────────
if "user_id" in st.session_state and st.session_state.user_id:
    st.success(f"✅ You are already logged in as **{st.session_state.get('user_name', 'User')}**")
    st.page_link("app.py", label="🏠 Go to Home", use_container_width=True)
    st.stop()

# ─── Header ─────────────────────────────────────────────────────────
st.markdown("""
<div class="auth-header">
    <div class="auth-title">💊 Aushdhalaya — औषधालय</div>
    <div class="auth-subtitle">Login or Register to get started</div>
</div>
""", unsafe_allow_html=True)

# ─── Tabs ────────────────────────────────────────────────────────────
login_tab, register_tab = st.tabs(["🔑 Login", "📝 Register"])

# ─── LOGIN TAB ───────────────────────────────────────────────────────
with login_tab:
    with st.form("login_form", clear_on_submit=False):
        st.markdown("### 🔑 Login to Your Account")

        phone = st.text_input("📱 Phone Number", placeholder="Enter 10-digit mobile number",
                              max_chars=10, help="Your registered phone number")
        password = st.text_input("🔒 Password", type="password", placeholder="Enter your password")

        submitted = st.form_submit_button("🚀 Login", use_container_width=True, type="primary")

        if submitted:
            if not phone or not password:
                st.error("Please fill in all fields.")
            else:
                user = login_user(phone, password)
                if user:
                    st.session_state.user_id = user["id"]
                    st.session_state.user_name = user["full_name"]
                    st.session_state.phone = user["phone"]
                    st.session_state.role = user["role"]
                    st.session_state.village = user["village_name"]
                    st.session_state.pin_code = user["pin_code"]
                    st.success(f"✅ Welcome back, **{user['full_name']}**!")
                    st.balloons()
                    st.rerun()
                else:
                    st.error("❌ Invalid phone number or password.")

    st.markdown("---")
    st.info("**Demo Admin Login:** Phone: `9999999999` | Password: `admin1234`")

# ─── REGISTER TAB ───────────────────────────────────────────────────
with register_tab:
    with st.form("register_form", clear_on_submit=True):
        st.markdown("### 📝 Create New Account")

        col1, col2 = st.columns(2)
        with col1:
            full_name = st.text_input("👤 Full Name *", placeholder="Enter your full name")
            phone_reg = st.text_input("📱 Phone Number *", placeholder="10-digit mobile number",
                                       max_chars=10)
            email = st.text_input("📧 Email (Optional)", placeholder="email@example.com")
        with col2:
            village_name = st.text_input("🏘️ Village Name *", placeholder="Your village/town name")
            pin_code = st.text_input("📍 PIN Code *", placeholder="6-digit postal PIN",
                                      max_chars=6)
            district = st.text_input("🏙️ District", placeholder="Your district")

        state = st.selectbox("📍 State", options=[""] + INDIAN_STATES, index=0)

        pwd_col1, pwd_col2 = st.columns(2)
        with pwd_col1:
            password_reg = st.text_input("🔒 Password *", type="password",
                                          placeholder="Minimum 8 characters")
        with pwd_col2:
            password_confirm = st.text_input("🔒 Confirm Password *", type="password",
                                              placeholder="Re-enter password")

        submitted_reg = st.form_submit_button("📝 Register", use_container_width=True, type="primary")

        if submitted_reg:
            if password_reg != password_confirm:
                st.error("❌ Passwords do not match.")
            else:
                result = register_user(
                    full_name=full_name,
                    phone=phone_reg,
                    password=password_reg,
                    village_name=village_name,
                    pin_code=pin_code,
                    district=district,
                    state=state,
                    email=email if email else None,
                )

                if result["success"]:
                    st.success(f"✅ {result['message']}")
                    st.balloons()
                else:
                    st.error(f"❌ {result['message']}")
