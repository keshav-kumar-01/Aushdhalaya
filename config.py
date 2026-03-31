"""
Aushdhalaya — Configuration & Constants
App settings, GST rates, categories, and other constants.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ─── Application Settings ───────────────────────────────────────────
APP_NAME = "Aushdhalaya — औषधालय"
APP_TAGLINE = "Aapki Dawaai, Aapke Dwaar — Your Medicine, At Your Doorstep"
APP_VERSION = "1.0"
APP_ICON = "💊"

# ─── Database ────────────────────────────────────────────────────────
DB_PATH = os.path.join(os.path.dirname(__file__), "data", "aushdhalaya.db")

# ─── File Storage ────────────────────────────────────────────────────
INVOICES_DIR = os.path.join(os.path.dirname(__file__), "data", "invoices")
PRESCRIPTIONS_DIR = os.path.join(os.path.dirname(__file__), "data", "prescriptions")
MEDICINE_IMAGES_DIR = os.path.join(os.path.dirname(__file__), "assets", "medicines")
LOGO_PATH = os.path.join(os.path.dirname(__file__), "assets", "logo.png")
SEED_CSV_PATH = os.path.join(os.path.dirname(__file__), "assets", "seed_medicines.csv")

# ─── Security ────────────────────────────────────────────────────────
BCRYPT_WORK_FACTOR = 12
MAX_UPLOAD_SIZE_MB = 5
ALLOWED_UPLOAD_EXTENSIONS = [".jpg", ".jpeg", ".png", ".pdf"]

# ─── GST Rates (India) ──────────────────────────────────────────────
GST_RATES = {
    "0%": 0.0,    # Life-saving drugs: insulin, vaccines, blood products
    "5%": 5.0,    # Common: paracetamol, antibiotics, vitamins
    "12%": 12.0,  # Patent/brand drugs, ayurvedic formulations
    "18%": 18.0,  # Cosmetic/non-therapeutic products
}
DEFAULT_GST_RATE = 12.0

# ─── Medicine Categories (English + Hindi) ──────────────────────────
MEDICINE_CATEGORIES = {
    "Antibiotic": "एंटीबायोटिक",
    "Painkiller": "दर्दनाशक",
    "Vitamin": "विटामिन",
    "Antacid": "एंटासिड",
    "Antiparasitic": "कृमिनाशक",
    "Antidiabetic": "मधुमेह नाशक",
    "Antihypertensive": "रक्तचाप नाशक",
    "Antiseptic": "पूतिरोधी",
    "ORS / Rehydration": "ओआरएस / जलयोजन",
    "Ayurvedic": "आयुर्वेदिक",
}

# ─── Medicine Units ──────────────────────────────────────────────────
MEDICINE_UNITS = ["strip", "bottle", "tube", "sachet", "tablet", "capsule", "syrup"]

# ─── Payment Modes ──────────────────────────────────────────────────
PAYMENT_MODES = ["Cash on Delivery (COD)", "UPI (PhonePe/GPay/Paytm)", "Debit/Credit Card"]

# ─── Order Statuses ─────────────────────────────────────────────────
ORDER_STATUSES = ["placed", "packed", "assigned", "in_transit", "delivered", "cancelled"]

# ─── Delivery Statuses ──────────────────────────────────────────────
DELIVERY_STATUSES = ["pending", "dispatched", "en_route", "delivered"]

# ─── EV Fleet Statuses ──────────────────────────────────────────────
EV_STATUSES = ["available", "on_route", "charging", "maintenance"]

# ─── User Roles ──────────────────────────────────────────────────────
USER_ROLES = ["customer", "admin", "driver", "superadmin"]

# ─── EV Delivery Config ─────────────────────────────────────────────
EV_AVERAGE_SPEED_KMH = 40
BATTERY_BUFFER_PERCENT = 20
ORDER_BATCH_WINDOW_HOURS = 6
LOW_BATTERY_THRESHOLD = 20

# ─── Twilio (Optional) ──────────────────────────────────────────────
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER", "")

# ─── Razorpay (Optional) ────────────────────────────────────────────
RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", "")

# ─── Indian States ──────────────────────────────────────────────────
INDIAN_STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar",
    "Chhattisgarh", "Goa", "Gujarat", "Haryana",
    "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala",
    "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya",
    "Mizoram", "Nagaland", "Odisha", "Punjab",
    "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana",
    "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
    "Delhi", "Jammu & Kashmir", "Ladakh",
    "Andaman & Nicobar", "Chandigarh", "Dadra & Nagar Haveli",
    "Daman & Diu", "Lakshadweep", "Puducherry",
]
