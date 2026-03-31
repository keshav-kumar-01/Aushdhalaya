"""
Aushdhalaya — EV Delivery Engine
Zone resolution, order batching, EV assignment, OTP, delivery status.
"""

import random
import bcrypt
from datetime import datetime, timedelta
from db import get_connection
from config import EV_AVERAGE_SPEED_KMH, BATTERY_BUFFER_PERCENT, ORDER_BATCH_WINDOW_HOURS, BCRYPT_WORK_FACTOR


def resolve_zone(pin_code: str) -> dict:
    """Match a PIN code to a village_zone record."""
    conn = get_connection()
    try:
        zones = conn.execute("SELECT * FROM village_zones WHERE is_active = 1").fetchall()
        for zone in zones:
            pins = [p.strip() for p in zone["pin_codes"].split(",")]
            if pin_code.strip() in pins:
                return dict(zone)
        return None
    finally:
        conn.close()


def get_all_zones() -> list:
    """Get all active village zones."""
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM village_zones WHERE is_active = 1 ORDER BY zone_name").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def batch_orders(zone_id: int, hours_window: int = ORDER_BATCH_WINDOW_HOURS) -> list:
    """Group orders in a zone within time window for batched delivery."""
    conn = get_connection()
    try:
        zone = conn.execute("SELECT * FROM village_zones WHERE id = ?", (zone_id,)).fetchone()
        if not zone:
            return []

        pin_list = [p.strip() for p in zone["pin_codes"].split(",")]
        placeholders = ",".join(["?"] * len(pin_list))
        rows = conn.execute(f"""
            SELECT o.id AS order_id, o.user_id, o.total_amount, o.created_at,
                   u.full_name, u.phone, u.village_name, u.pin_code
            FROM orders o
            JOIN users u ON o.user_id = u.id
            WHERE o.order_status IN ('placed', 'packed')
              AND u.pin_code IN ({placeholders})
            ORDER BY o.created_at
        """, pin_list).fetchall()

        return [dict(r) for r in rows]
    finally:
        conn.close()


def assign_ev(zone_id: int) -> dict:
    """Find available EV with sufficient battery for zone round trip."""
    conn = get_connection()
    try:
        zone = conn.execute("SELECT * FROM village_zones WHERE id = ?", (zone_id,)).fetchone()
        if not zone:
            return None

        distance_km = zone["distance_km"]
        evs = conn.execute(
            "SELECT * FROM ev_fleet WHERE status = 'available' ORDER BY current_battery_pct DESC"
        ).fetchall()

        for ev in evs:
            required_pct = (distance_km * 2 / ev["battery_capacity_km"] * 100) + BATTERY_BUFFER_PERCENT
            if ev["current_battery_pct"] >= required_pct:
                return dict(ev)

        return None
    finally:
        conn.close()


def get_all_evs() -> list:
    """Get all EVs in fleet."""
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM ev_fleet ORDER BY vehicle_number").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def create_delivery(order_id: int, ev_id: int, driver_id: int, zone_id: int) -> dict:
    """Create delivery record with OTP."""
    conn = get_connection()
    try:
        # Generate 6-digit OTP
        otp_plain = f"{random.randint(100000, 999999)}"
        otp_hash = bcrypt.hashpw(otp_plain.encode("utf-8"), bcrypt.gensalt(rounds=BCRYPT_WORK_FACTOR)).decode("utf-8")

        # Calculate ETA
        zone = conn.execute("SELECT * FROM village_zones WHERE id = ?", (zone_id,)).fetchone()
        eta_minutes = (zone["distance_km"] / EV_AVERAGE_SPEED_KMH) * 60
        estimated_eta = (datetime.now() + timedelta(minutes=eta_minutes)).strftime("%Y-%m-%d %H:%M:%S")

        # Generate batch ID
        batch_id = f"BATCH-{zone_id}-{datetime.now().strftime('%Y%m%d%H%M')}"

        conn.execute("""
            INSERT INTO deliveries (order_id, ev_id, driver_id, village_zone_id, batch_id, otp, status, estimated_eta)
            VALUES (?, ?, ?, ?, ?, ?, 'dispatched', ?)
        """, (order_id, ev_id, driver_id, zone_id, batch_id, otp_hash, estimated_eta))

        # Update order status
        conn.execute("UPDATE orders SET order_status = 'assigned' WHERE id = ?", (order_id,))

        # Update EV status
        conn.execute("UPDATE ev_fleet SET status = 'on_route', assigned_driver_id = ? WHERE id = ?", (driver_id, ev_id))

        conn.commit()
        return {
            "success": True,
            "otp": otp_plain,
            "batch_id": batch_id,
            "estimated_eta": estimated_eta,
        }
    except Exception as e:
        conn.rollback()
        return {"success": False, "message": str(e)}
    finally:
        conn.close()


def verify_otp(delivery_id: int, entered_otp: str) -> bool:
    """Verify OTP and mark as delivered."""
    conn = get_connection()
    try:
        delivery = conn.execute("SELECT * FROM deliveries WHERE id = ?", (delivery_id,)).fetchone()
        if not delivery:
            return False

        if bcrypt.checkpw(entered_otp.encode("utf-8"), delivery["otp"].encode("utf-8")):
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            conn.execute(
                "UPDATE deliveries SET status = 'delivered', delivered_at = ? WHERE id = ?",
                (now, delivery_id)
            )
            conn.execute(
                "UPDATE orders SET order_status = 'delivered', payment_status = 'paid' WHERE id = ?",
                (delivery["order_id"],)
            )
            conn.execute(
                "UPDATE ev_fleet SET status = 'available', assigned_driver_id = NULL WHERE id = ?",
                (delivery["ev_id"],)
            )
            conn.commit()
            return True
        return False
    finally:
        conn.close()


def update_delivery_status(delivery_id: int, status: str) -> bool:
    """Update delivery status."""
    conn = get_connection()
    try:
        conn.execute("UPDATE deliveries SET status = ? WHERE id = ?", (status, delivery_id))
        # Also update order status
        delivery = conn.execute("SELECT order_id FROM deliveries WHERE id = ?", (delivery_id,)).fetchone()
        if delivery and status == "en_route":
            conn.execute("UPDATE orders SET order_status = 'in_transit' WHERE id = ?", (delivery["order_id"],))
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()


def get_deliveries(status: str = None) -> list:
    """Get all deliveries with related info."""
    conn = get_connection()
    try:
        query = """
            SELECT d.*, o.total_amount, o.order_status,
                   u.full_name AS customer_name, u.phone AS customer_phone, u.village_name,
                   e.vehicle_number, e.vehicle_name,
                   drv.full_name AS driver_name,
                   vz.zone_name
            FROM deliveries d
            JOIN orders o ON d.order_id = o.id
            JOIN users u ON o.user_id = u.id
            LEFT JOIN ev_fleet e ON d.ev_id = e.id
            LEFT JOIN users drv ON d.driver_id = drv.id
            LEFT JOIN village_zones vz ON d.village_zone_id = vz.id
        """
        if status:
            query += " WHERE d.status = ?"
            rows = conn.execute(query + " ORDER BY d.id DESC", (status,)).fetchall()
        else:
            rows = conn.execute(query + " ORDER BY d.id DESC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_eta(zone_id: int) -> str:
    """Calculate ETA for a zone."""
    conn = get_connection()
    try:
        zone = conn.execute("SELECT * FROM village_zones WHERE id = ?", (zone_id,)).fetchone()
        if not zone:
            return "Unknown"
        minutes = (zone["distance_km"] / EV_AVERAGE_SPEED_KMH) * 60
        eta = datetime.now() + timedelta(minutes=minutes)
        return eta.strftime("%Y-%m-%d %H:%M")
    finally:
        conn.close()


def update_ev_battery(ev_id: int, battery_pct: int) -> bool:
    """Update EV battery percentage."""
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE ev_fleet SET current_battery_pct = ?, last_charged_at = CURRENT_TIMESTAMP WHERE id = ?",
            (battery_pct, ev_id)
        )
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()
