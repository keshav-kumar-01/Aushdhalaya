"""
Aushdhalaya — Medicine Management Module
All medicine CRUD, search, stock operations.
"""

from db import get_connection
from datetime import datetime, timedelta


def get_all_medicines(category: str = None, search: str = None,
                      min_price: float = 0, max_price: float = 9999) -> list:
    """Get filtered list of active medicines."""
    conn = get_connection()
    try:
        query = "SELECT * FROM medicines WHERE is_active = 1 AND price BETWEEN ? AND ?"
        params = [min_price, max_price]

        if category:
            query += " AND category = ?"
            params.append(category)

        if search:
            query += " AND (name_english LIKE ? OR name_hindi LIKE ? OR brand LIKE ? OR category LIKE ?)"
            search_pattern = f"%{search}%"
            params.extend([search_pattern] * 4)

        query += " ORDER BY name_english"
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_medicine_by_id(medicine_id: int) -> dict:
    """Return a single medicine dict."""
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM medicines WHERE id = ?", (medicine_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def add_medicine(data: dict) -> int:
    """Insert new medicine, return new ID."""
    conn = get_connection()
    try:
        cursor = conn.execute_returning("""
            INSERT INTO medicines (name_english, name_hindi, brand, category, description,
                                   price, gst_rate, stock_qty, unit, requires_prescription,
                                   expiry_date, reorder_level, image_path)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data["name_english"], data.get("name_hindi", ""),
            data.get("brand", ""), data["category"],
            data.get("description", ""),
            data["price"], data.get("gst_rate", 12.0),
            data.get("stock_qty", 0), data.get("unit", "strip"),
            data.get("requires_prescription", 0),
            data.get("expiry_date"), data.get("reorder_level", 10),
            data.get("image_path"),
        ))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def update_medicine(medicine_id: int, data: dict) -> bool:
    """Update medicine fields."""
    conn = get_connection()
    try:
        fields = []
        values = []
        for key, value in data.items():
            if key != "id":
                fields.append(f"{key} = ?")
                values.append(value)
        values.append(medicine_id)
        query = f"UPDATE medicines SET {', '.join(fields)} WHERE id = ?"
        conn.execute(query, values)
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()


def deduct_stock(medicine_id: int, quantity: int) -> bool:
    """Atomic stock deduction. Returns False if insufficient."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "UPDATE medicines SET stock_qty = stock_qty - ? WHERE id = ? AND stock_qty >= ?",
            (quantity, medicine_id, quantity)
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def restore_stock(medicine_id: int, quantity: int):
    """Restore stock when order is cancelled."""
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE medicines SET stock_qty = stock_qty + ? WHERE id = ?",
            (quantity, medicine_id)
        )
        conn.commit()
    finally:
        conn.close()


def get_low_stock(threshold: int = None) -> list:
    """Get medicines with stock below reorder level."""
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM medicines WHERE is_active = 1 AND stock_qty <= reorder_level ORDER BY stock_qty ASC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_expiring_soon(days: int = 30) -> list:
    """Get medicines expiring within N days."""
    conn = get_connection()
    try:
        cutoff = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
        rows = conn.execute(
            "SELECT * FROM medicines WHERE is_active = 1 AND expiry_date IS NOT NULL AND expiry_date <= ? ORDER BY expiry_date",
            (cutoff,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_categories() -> list:
    """Get distinct active medicine categories."""
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT DISTINCT category FROM medicines WHERE is_active = 1 ORDER BY category"
        ).fetchall()
        return [r["category"] for r in rows]
    finally:
        conn.close()
