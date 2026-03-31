"""
Aushdhalaya — Authentication Module
User registration, login, role guard functions.
"""

import bcrypt
import streamlit as st
from db import get_connection
from config import BCRYPT_WORK_FACTOR


def register_user(full_name: str, phone: str, password: str,
                  village_name: str, pin_code: str,
                  district: str = "", state: str = "",
                  email: str = None) -> dict:
    """
    Register a new user.
    Returns dict with 'success' bool and 'message' string.
    """
    # Validate phone
    phone = phone.strip()
    if not phone.isdigit() or len(phone) != 10:
        return {"success": False, "message": "Phone number must be exactly 10 digits."}

    # Validate password
    if len(password) < 8:
        return {"success": False, "message": "Password must be at least 8 characters."}

    # Validate name
    if not full_name.strip():
        return {"success": False, "message": "Full name is required."}

    # Validate village
    if not village_name.strip():
        return {"success": False, "message": "Village name is required."}

    # Validate PIN code
    pin_code = pin_code.strip()
    if not pin_code.isdigit() or len(pin_code) != 6:
        return {"success": False, "message": "PIN code must be exactly 6 digits."}

    # Hash password
    password_hash = bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt(rounds=BCRYPT_WORK_FACTOR)
    ).decode("utf-8")

    conn = get_connection()
    try:
        conn.execute("""
            INSERT INTO users (full_name, phone, email, password_hash, village_name, pin_code, district, state)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (full_name.strip(), phone, email if email else None,
              password_hash, village_name.strip(), pin_code,
              district.strip(), state.strip()))
        conn.commit()
        return {"success": True, "message": "Registration successful! Please login."}
    except Exception as e:
        if "UNIQUE constraint" in str(e):
            if "phone" in str(e):
                return {"success": False, "message": "This phone number is already registered."}
            if "email" in str(e):
                return {"success": False, "message": "This email is already registered."}
        return {"success": False, "message": f"Registration failed: {str(e)}"}
    finally:
        conn.close()


def login_user(phone: str, password: str) -> dict:
    """
    Verify credentials. Returns user dict on success, None on failure.
    """
    phone = phone.strip()
    conn = get_connection()
    try:
        user = conn.execute(
            "SELECT * FROM users WHERE phone = ? AND is_active = 1", (phone,)
        ).fetchone()

        if user is None:
            return None

        if bcrypt.checkpw(password.encode("utf-8"), user["password_hash"].encode("utf-8")):
            return dict(user)
        return None
    finally:
        conn.close()


def require_login():
    """Check if user is logged in. Returns False and shows warning if not."""
    if "user_id" not in st.session_state or st.session_state.user_id is None:
        st.warning("🔒 Please login to access this page.")
        st.stop()
        return False
    return True


def require_admin():
    """Check if logged-in user is admin. Shows error and stops if not."""
    require_login()
    if st.session_state.get("role") not in ["admin", "superadmin"]:
        st.error("🚫 Access denied. Admin privileges required.")
        st.stop()
        return False
    return True


def logout():
    """Clear all session state and redirect to login."""
    for key in list(st.session_state.keys()):
        del st.session_state[key]


def get_all_users(role: str = None) -> list:
    """Get all users, optionally filtered by role."""
    conn = get_connection()
    try:
        if role:
            rows = conn.execute(
                "SELECT * FROM users WHERE role = ? AND is_active = 1 ORDER BY full_name", (role,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM users WHERE is_active = 1 ORDER BY full_name"
            ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_user_by_id(user_id: int) -> dict:
    """Get a single user by ID."""
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()
