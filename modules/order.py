"""
Aushdhalaya — Order Management Module
Order placement, invoice PDF generation, status updates.
"""

import os
from datetime import datetime
from db import get_connection
from modules.medicine import deduct_stock, restore_stock
from config import INVOICES_DIR, APP_NAME


def place_order(user_id: int, address_id: int, cart_items: list,
                payment_mode: str, prescription_path: str = None,
                notes: str = None) -> dict:
    """
    Place an order transactionally:
    1. Insert into orders
    2. Insert order_items
    3. Deduct stock
    Returns dict with order_id on success.
    """
    conn = get_connection()
    try:
        subtotal = sum(item["subtotal"] for item in cart_items)
        gst_amount = sum(item["gst_amount"] for item in cart_items)
        total_amount = subtotal + gst_amount

        cursor = conn.execute_returning("""
            INSERT INTO orders (user_id, address_id, subtotal, gst_amount, total_amount,
                                payment_mode, prescription_path, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, address_id, round(subtotal, 2), round(gst_amount, 2),
              round(total_amount, 2), payment_mode, prescription_path, notes))

        order_id = cursor.lastrowid

        for item in cart_items:
            conn.execute("""
                INSERT INTO order_items (order_id, medicine_id, quantity, unit_price, gst_rate, subtotal)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (order_id, item["medicine_id"], item["quantity"],
                  item["price"], item["gst_rate"], item["subtotal"]))

            # Deduct stock
            conn.execute(
                "UPDATE medicines SET stock_qty = stock_qty - ? WHERE id = ? AND stock_qty >= ?",
                (item["quantity"], item["medicine_id"], item["quantity"])
            )

        conn.commit()

        # Generate invoice
        invoice_path = generate_invoice(order_id)
        if invoice_path:
            conn.execute("UPDATE orders SET invoice_path = ? WHERE id = ?", (invoice_path, order_id))
            conn.commit()

        return {"success": True, "order_id": order_id, "total": total_amount, "invoice_path": invoice_path}

    except Exception as e:
        conn.rollback()
        return {"success": False, "message": f"Order failed: {str(e)}"}
    finally:
        conn.close()


def generate_invoice(order_id: int) -> str:
    """Generate PDF invoice using fpdf2. Returns file path."""
    try:
        from fpdf import FPDF

        conn = get_connection()
        order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        if not order:
            return None

        items = conn.execute("""
            SELECT oi.*, m.name_english, m.name_hindi, m.unit, m.brand
            FROM order_items oi
            JOIN medicines m ON oi.medicine_id = m.id
            WHERE oi.order_id = ?
        """, (order_id,)).fetchall()

        user = conn.execute("SELECT * FROM users WHERE id = ?", (order["user_id"],)).fetchone()
        conn.close()

        os.makedirs(INVOICES_DIR, exist_ok=True)

        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)

        # Header
        pdf.set_font("Helvetica", "B", 20)
        pdf.cell(0, 12, "AUSHDHALAYA", ln=True, align="C")
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 6, "Online Village Pharmacy Platform", ln=True, align="C")
        pdf.cell(0, 6, "Your Medicine, At Your Doorstep", ln=True, align="C")
        pdf.ln(5)

        # Line separator
        pdf.set_draw_color(0, 128, 0)
        pdf.set_line_width(0.5)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(5)

        # Invoice details
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, f"INVOICE", ln=True)
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(95, 6, f"Order ID: #{order_id}")
        pdf.cell(95, 6, f"Date: {order['created_at']}", ln=True)
        pdf.cell(95, 6, f"Customer: {user['full_name']}")
        pdf.cell(95, 6, f"Phone: {user['phone']}", ln=True)
        pdf.cell(95, 6, f"Payment: {order['payment_mode']}")
        pdf.cell(95, 6, f"Status: {order['payment_status'].upper()}", ln=True)
        pdf.ln(5)

        # Items table header
        pdf.set_fill_color(0, 128, 0)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(10, 8, "#", border=1, fill=True, align="C")
        pdf.cell(60, 8, "Medicine", border=1, fill=True)
        pdf.cell(20, 8, "Qty", border=1, fill=True, align="C")
        pdf.cell(25, 8, "Price", border=1, fill=True, align="R")
        pdf.cell(20, 8, "GST%", border=1, fill=True, align="C")
        pdf.cell(25, 8, "GST", border=1, fill=True, align="R")
        pdf.cell(30, 8, "Total", border=1, fill=True, align="R")
        pdf.ln()

        # Items
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "", 9)
        for i, item in enumerate(items, 1):
            gst_amt = item["subtotal"] * (item["gst_rate"] / 100)
            total = item["subtotal"] + gst_amt
            pdf.cell(10, 7, str(i), border=1, align="C")
            pdf.cell(60, 7, item["name_english"][:30], border=1)
            pdf.cell(20, 7, str(item["quantity"]), border=1, align="C")
            pdf.cell(25, 7, f"Rs.{item['unit_price']:.2f}", border=1, align="R")
            pdf.cell(20, 7, f"{item['gst_rate']}%", border=1, align="C")
            pdf.cell(25, 7, f"Rs.{gst_amt:.2f}", border=1, align="R")
            pdf.cell(30, 7, f"Rs.{total:.2f}", border=1, align="R")
            pdf.ln()

        # Totals
        pdf.ln(3)
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(135, 7, "")
        pdf.cell(25, 7, "Subtotal:", align="R")
        pdf.cell(30, 7, f"Rs.{order['subtotal']:.2f}", align="R", ln=True)

        pdf.cell(135, 7, "")
        pdf.cell(25, 7, "GST:", align="R")
        pdf.cell(30, 7, f"Rs.{order['gst_amount']:.2f}", align="R", ln=True)

        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(135, 8, "")
        pdf.cell(25, 8, "TOTAL:", align="R")
        pdf.cell(30, 8, f"Rs.{order['total_amount']:.2f}", align="R", ln=True)

        # Footer
        pdf.ln(10)
        pdf.set_font("Helvetica", "I", 8)
        pdf.cell(0, 5, "Thank you for choosing Aushdhalaya! Your health, our priority.", ln=True, align="C")
        pdf.cell(0, 5, "For queries: support@aushdhalaya.in | Helpline: 1800-XXX-XXXX", ln=True, align="C")

        invoice_filename = f"invoice_{order_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        invoice_path = os.path.join(INVOICES_DIR, invoice_filename)
        pdf.output(invoice_path)
        return invoice_path

    except Exception as e:
        print(f"Invoice generation error: {e}")
        return None


def get_user_orders(user_id: int) -> list:
    """Get order history for a user with item details."""
    conn = get_connection()
    try:
        orders = conn.execute(
            "SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,)
        ).fetchall()

        result = []
        for order in orders:
            order_dict = dict(order)
            items = conn.execute("""
                SELECT oi.*, m.name_english, m.name_hindi, m.unit, m.brand
                FROM order_items oi
                JOIN medicines m ON oi.medicine_id = m.id
                WHERE oi.order_id = ?
            """, (order["id"],)).fetchall()
            order_dict["items"] = [dict(item) for item in items]
            result.append(order_dict)

        return result
    finally:
        conn.close()


def get_all_orders(status: str = None) -> list:
    """Get all orders (admin). Optionally filter by status."""
    conn = get_connection()
    try:
        if status:
            orders = conn.execute("""
                SELECT o.*, u.full_name, u.phone, u.village_name
                FROM orders o
                JOIN users u ON o.user_id = u.id
                WHERE o.order_status = ?
                ORDER BY o.created_at DESC
            """, (status,)).fetchall()
        else:
            orders = conn.execute("""
                SELECT o.*, u.full_name, u.phone, u.village_name
                FROM orders o
                JOIN users u ON o.user_id = u.id
                ORDER BY o.created_at DESC
            """).fetchall()
        return [dict(o) for o in orders]
    finally:
        conn.close()


def update_order_status(order_id: int, new_status: str) -> bool:
    """Update order status."""
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE orders SET order_status = ? WHERE id = ?",
            (new_status, order_id)
        )
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()


def cancel_order(order_id: int) -> bool:
    """Cancel order and restore stock."""
    conn = get_connection()
    try:
        # Get order items
        items = conn.execute(
            "SELECT medicine_id, quantity FROM order_items WHERE order_id = ?",
            (order_id,)
        ).fetchall()

        # Restore stock
        for item in items:
            conn.execute(
                "UPDATE medicines SET stock_qty = stock_qty + ? WHERE id = ?",
                (item["quantity"], item["medicine_id"])
            )

        # Update status
        conn.execute(
            "UPDATE orders SET order_status = 'cancelled', payment_status = 'refunded' WHERE id = ?",
            (order_id,)
        )
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        return False
    finally:
        conn.close()


def get_order_by_id(order_id: int) -> dict:
    """Get single order with items."""
    conn = get_connection()
    try:
        order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        if not order:
            return None
        order_dict = dict(order)
        items = conn.execute("""
            SELECT oi.*, m.name_english, m.name_hindi, m.unit, m.brand
            FROM order_items oi
            JOIN medicines m ON oi.medicine_id = m.id
            WHERE oi.order_id = ?
        """, (order_id,)).fetchall()
        order_dict["items"] = [dict(item) for item in items]
        return order_dict
    finally:
        conn.close()
