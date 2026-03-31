"""
Aushdhalaya — Database Initialiser
Supports both SQLite (local dev) and PostgreSQL (Supabase production).
"""

import os
import csv

# ─── Determine database type ────────────────────────────────────────
DATABASE_URL = os.getenv("DATABASE_URL", "")
if not DATABASE_URL:
    try:
        import streamlit as st
        if hasattr(st, "secrets") and "DATABASE_URL" in st.secrets:
            DATABASE_URL = st.secrets["DATABASE_URL"]
    except Exception:
        pass

USE_POSTGRES = bool(DATABASE_URL)

if USE_POSTGRES:
    import psycopg2
    from psycopg2.extras import RealDictCursor
else:
    import sqlite3

from config import DB_PATH, SEED_CSV_PATH


# ─── Database Wrapper ───────────────────────────────────────────────
class CursorWrapper:
    """Wraps cursor to provide unified interface."""
    def __init__(self, cursor, is_postgres=False):
        self._cursor = cursor
        self._is_postgres = is_postgres
        self._lastrowid = None

    @property
    def lastrowid(self):
        return self._lastrowid

    @property
    def rowcount(self):
        return self._cursor.rowcount

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchall(self):
        return self._cursor.fetchall()


class DatabaseWrapper:
    """Unified interface for SQLite and PostgreSQL."""

    def __init__(self, conn, is_postgres=False):
        self._conn = conn
        self._is_postgres = is_postgres

    def execute(self, query, params=None):
        if self._is_postgres:
            query = query.replace("?", "%s")
            cursor = self._conn.cursor(cursor_factory=RealDictCursor)
        else:
            cursor = self._conn.cursor()

        cursor.execute(query, params or ())
        wrapped = CursorWrapper(cursor, self._is_postgres)

        # Handle lastrowid for INSERT statements
        is_insert = query.strip().upper().startswith("INSERT")
        if is_insert:
            if self._is_postgres:
                # Use RETURNING id if not already present
                if "RETURNING" not in query.upper():
                    # Re-execute with RETURNING id
                    query_ret = query.rstrip().rstrip(";") + " RETURNING id"
                    cursor2 = self._conn.cursor(cursor_factory=RealDictCursor)
                    # Can't re-execute, so for future inserts we'll handle differently
                    # For now, try to get from cursor
                    pass
            else:
                wrapped._lastrowid = cursor.lastrowid

        return wrapped

    def execute_returning(self, query, params=None):
        """Execute INSERT with RETURNING id (works for both DBs)."""
        if self._is_postgres:
            query = query.replace("?", "%s")
            if "RETURNING" not in query.upper():
                query = query.rstrip().rstrip(";") + " RETURNING id"
            cursor = self._conn.cursor(cursor_factory=RealDictCursor)
        else:
            if "RETURNING" not in query.upper():
                query = query.rstrip().rstrip(";") + " RETURNING id"
            cursor = self._conn.cursor()

        cursor.execute(query, params or ())
        row = cursor.fetchone()
        wrapped = CursorWrapper(cursor, self._is_postgres)
        if row:
            wrapped._lastrowid = row["id"] if isinstance(row, dict) else row[0]
        return wrapped

    def executemany(self, query, params_list):
        if self._is_postgres:
            query = query.replace("?", "%s")
            cursor = self._conn.cursor()
            for params in params_list:
                cursor.execute(query, params)
        else:
            cursor = self._conn.cursor()
            cursor.executemany(query, params_list)
        return CursorWrapper(cursor, self._is_postgres)

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()


def get_connection():
    """Return a wrapped database connection."""
    if USE_POSTGRES:
        conn = psycopg2.connect(DATABASE_URL)
        return DatabaseWrapper(conn, is_postgres=True)
    else:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys = ON")
        return DatabaseWrapper(conn, is_postgres=False)


# ─── DDL Adaptation ─────────────────────────────────────────────────
def _adapt_ddl(sql):
    """Convert SQLite DDL to PostgreSQL if needed."""
    if USE_POSTGRES:
        sql = sql.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY")
        sql = sql.replace("DATETIME", "TIMESTAMP")
    return sql


def init_db():
    """Create all 8 tables if they do not exist."""
    conn = get_connection()

    tables = [
        # 1. users
        """CREATE TABLE IF NOT EXISTS users (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name       TEXT    NOT NULL,
            phone           TEXT    UNIQUE NOT NULL,
            email           TEXT    UNIQUE,
            password_hash   TEXT    NOT NULL,
            village_name    TEXT    NOT NULL,
            pin_code        TEXT    NOT NULL,
            district        TEXT,
            state           TEXT,
            role            TEXT    DEFAULT 'customer',
            is_active       INTEGER DEFAULT 1,
            created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
        )""",
        # 2. medicines
        """CREATE TABLE IF NOT EXISTS medicines (
            id                    INTEGER PRIMARY KEY AUTOINCREMENT,
            name_english          TEXT    NOT NULL,
            name_hindi            TEXT,
            brand                 TEXT,
            category              TEXT    NOT NULL,
            description           TEXT,
            price                 REAL    NOT NULL,
            gst_rate              REAL    DEFAULT 12.0,
            stock_qty             INTEGER DEFAULT 0,
            unit                  TEXT    DEFAULT 'strip',
            requires_prescription INTEGER DEFAULT 0,
            expiry_date           DATE,
            reorder_level         INTEGER DEFAULT 10,
            image_path            TEXT,
            is_active             INTEGER DEFAULT 1,
            created_at            DATETIME DEFAULT CURRENT_TIMESTAMP
        )""",
        # 3. addresses (before orders, since orders references it)
        """CREATE TABLE IF NOT EXISTS addresses (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER NOT NULL,
            label      TEXT    DEFAULT 'Home',
            house_no   TEXT,
            street     TEXT,
            village    TEXT    NOT NULL,
            district   TEXT    NOT NULL,
            state      TEXT    NOT NULL,
            pin_code   TEXT    NOT NULL,
            is_default INTEGER DEFAULT 0
        )""",
        # 4. orders
        """CREATE TABLE IF NOT EXISTS orders (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id           INTEGER NOT NULL,
            address_id        INTEGER,
            subtotal          REAL    NOT NULL,
            gst_amount        REAL    NOT NULL,
            total_amount      REAL    NOT NULL,
            payment_mode      TEXT    NOT NULL,
            payment_status    TEXT    DEFAULT 'pending',
            order_status      TEXT    DEFAULT 'placed',
            prescription_path TEXT,
            invoice_path      TEXT,
            notes             TEXT,
            created_at        DATETIME DEFAULT CURRENT_TIMESTAMP
        )""",
        # 5. order_items
        """CREATE TABLE IF NOT EXISTS order_items (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id    INTEGER NOT NULL,
            medicine_id INTEGER NOT NULL,
            quantity    INTEGER NOT NULL,
            unit_price  REAL    NOT NULL,
            gst_rate    REAL    NOT NULL,
            subtotal    REAL    NOT NULL
        )""",
        # 6. ev_fleet
        """CREATE TABLE IF NOT EXISTS ev_fleet (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_number      TEXT    UNIQUE NOT NULL,
            vehicle_name        TEXT    NOT NULL,
            battery_capacity_km INTEGER NOT NULL,
            current_battery_pct INTEGER DEFAULT 100,
            status              TEXT    DEFAULT 'available',
            assigned_driver_id  INTEGER,
            last_charged_at     DATETIME
        )""",
        # 7. village_zones
        """CREATE TABLE IF NOT EXISTS village_zones (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            zone_name      TEXT    NOT NULL,
            pin_codes      TEXT    NOT NULL,
            distance_km    REAL    NOT NULL,
            delivery_days  TEXT    DEFAULT 'Mon,Wed,Fri',
            delivery_slots TEXT,
            is_active      INTEGER DEFAULT 1
        )""",
        # 8. deliveries
        """CREATE TABLE IF NOT EXISTS deliveries (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id        INTEGER UNIQUE,
            ev_id           INTEGER,
            driver_id       INTEGER,
            village_zone_id INTEGER,
            batch_id        TEXT,
            otp             TEXT,
            status          TEXT    DEFAULT 'pending',
            estimated_eta   DATETIME,
            delivered_at    DATETIME,
            driver_notes    TEXT
        )""",
    ]

    for ddl in tables:
        conn.execute(_adapt_ddl(ddl))

    # Indexes
    indexes = [
        "CREATE INDEX IF NOT EXISTS idx_users_phone ON users(phone)",
        "CREATE INDEX IF NOT EXISTS idx_medicines_category ON medicines(category)",
        "CREATE INDEX IF NOT EXISTS idx_orders_user_id ON orders(user_id)",
        "CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(order_status)",
        "CREATE INDEX IF NOT EXISTS idx_order_items_order_id ON order_items(order_id)",
        "CREATE INDEX IF NOT EXISTS idx_deliveries_order_id ON deliveries(order_id)",
        "CREATE INDEX IF NOT EXISTS idx_addresses_user_id ON addresses(user_id)",
    ]
    for idx in indexes:
        conn.execute(idx)

    conn.commit()
    conn.close()


def seed_data():
    """Insert default village zones, sample EVs, and medicines from CSV."""
    conn = get_connection()

    # ─── Seed village zones ──────────────────────────────────────────
    result = conn.execute("SELECT COUNT(*) as cnt FROM village_zones").fetchone()
    count = result["cnt"] if isinstance(result, dict) else result[0]
    if count == 0:
        zones = [
            ("Zone A — Nearby", "201001,201002,201003", 12.0, "Mon,Wed,Fri", "09:00-12:00,14:00-17:00"),
            ("Zone B — Mid-range", "201010,201011,201012", 25.0, "Tue,Thu", "09:00-13:00"),
            ("Zone C — Far villages", "201020,201021", 42.0, "Mon,Thu", "08:00-14:00"),
            ("Zone D — Remote", "201030,201031", 62.0, "Wed", "07:00-15:00"),
        ]
        conn.executemany(
            "INSERT INTO village_zones (zone_name, pin_codes, distance_km, delivery_days, delivery_slots) VALUES (?,?,?,?,?)",
            zones,
        )

    # ─── Seed EV fleet ───────────────────────────────────────────────
    result = conn.execute("SELECT COUNT(*) as cnt FROM ev_fleet").fetchone()
    count = result["cnt"] if isinstance(result, dict) else result[0]
    if count == 0:
        evs = [
            ("UP-14-EV-0001", "Ather 450X", 100, 100, "available"),
            ("UP-14-EV-0002", "Ola S1 Pro", 135, 95, "available"),
            ("UP-14-EV-0003", "TVS iQube", 100, 80, "available"),
            ("UP-14-EV-0004", "Bajaj Chetak", 108, 100, "available"),
        ]
        conn.executemany(
            "INSERT INTO ev_fleet (vehicle_number, vehicle_name, battery_capacity_km, current_battery_pct, status) VALUES (?,?,?,?,?)",
            evs,
        )

    # ─── Seed medicines from CSV ─────────────────────────────────────
    result = conn.execute("SELECT COUNT(*) as cnt FROM medicines").fetchone()
    count = result["cnt"] if isinstance(result, dict) else result[0]
    if count == 0 and os.path.exists(SEED_CSV_PATH):
        with open(SEED_CSV_PATH, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                conn.execute(
                    """INSERT INTO medicines (name_english, name_hindi, brand, category, description,
                                   price, gst_rate, stock_qty, unit, requires_prescription,
                                   expiry_date, reorder_level)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        row["name_english"], row.get("name_hindi", ""),
                        row.get("brand", ""), row["category"],
                        row.get("description", ""),
                        float(row["price"]), float(row.get("gst_rate", 12.0)),
                        int(row.get("stock_qty", 50)),
                        row.get("unit", "strip"),
                        int(row.get("requires_prescription", 0)),
                        row.get("expiry_date", "2027-12-31"),
                        int(row.get("reorder_level", 10)),
                    ),
                )

    # ─── Seed admin user ─────────────────────────────────────────────
    result = conn.execute("SELECT COUNT(*) as cnt FROM users WHERE role='admin'").fetchone()
    count = result["cnt"] if isinstance(result, dict) else result[0]
    if count == 0:
        import bcrypt
        password_hash = bcrypt.hashpw("admin1234".encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")
        conn.execute(
            """INSERT INTO users (full_name, phone, password_hash, village_name, pin_code, district, state, role)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            ("Admin Pharmacist", "9999999999", password_hash, "Pharmacy Hub", "201001", "Ghaziabad", "Uttar Pradesh", "admin"),
        )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    seed_data()
    print("✅ Database initialised and seeded successfully!")
