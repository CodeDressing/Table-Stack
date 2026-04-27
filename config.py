"""
Configuration settings for the Restaurant Sales System
Neon Coder Green Theme
"""

import os

# ============================================
# API Configuration
# ============================================

# OpenWeatherMap API Key - PUT YOUR ACTUAL API KEY HERE
OPENWEATHER_API_KEY =   # <-- REPLACE with your key

# Location Settings
LOCATION_CITY = "Morristown"
LOCATION_STATE = "NJ"
LOCATION_COUNTRY = "US"

# ============================================
# Theme Colors - Neon Coder Green
# ============================================

COLORS = {
    'bg_dark': '#0a0a0a',
    'bg_medium': '#0f0f0f',
    'bg_light': '#1a1a1a',
    'bg_card': '#0d0d0d',
    'primary': '#00ff41',
    'secondary': '#00cc33',
    'tertiary': '#008800',
    'warning': '#ffaa00',
    'error': '#ff3333',
    'info': '#00aaff',
    'text_primary': '#00ff41',
    'text_secondary': '#33ff66',
    'text_dim': '#008800',
    'text_muted': '#004400',
    'success': '#00ff41',
    'danger': '#ff3333',
    'warning_bg': '#332200',
}

# ============================================
# Font Settings
# ============================================

FONTS = {
    'title': ('Courier New', 24, 'bold'),
    'heading': ('Courier New', 16, 'bold'),
    'subheading': ('Courier New', 12, 'bold'),
    'body': ('Courier New', 10),
    'small': ('Courier New', 8),
    'code': ('Consolas', 9),
}

# ============================================
# Window Settings - THESE ARE THE MISSING ONES
# ============================================

WINDOW_MIN_WIDTH = 1200
WINDOW_MIN_HEIGHT = 800
WINDOW_DEFAULT_WIDTH = 1600
WINDOW_DEFAULT_HEIGHT = 1000

# ============================================
# Path Settings
# ============================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
MODELS_DIR = os.path.join(BASE_DIR, 'models')
EXPORTS_DIR = os.path.join(BASE_DIR, 'exports')
IMAGES_DIR = os.path.join(BASE_DIR, 'images')

for dir_path in [DATA_DIR, MODELS_DIR, EXPORTS_DIR, IMAGES_DIR]:
    os.makedirs(dir_path, exist_ok=True)

DATABASE_PATH = os.path.join(DATA_DIR, 'restaurant_sales.db')

# ============================================
# OCR Settings
# ============================================

TESSERACT_PATHS = [
    r'C:\Program Files\Tesseract-OCR\tesseract.exe',
    r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
]

# ============================================
# Shift Definitions
# ============================================

SHIFTS = {
    'AM': {'name': 'AM Shift', 'start': '12:00', 'end': '15:59', 'factor': 1.0},
    'PM': {'name': 'PM Shift', 'start': '16:00', 'end': '23:30', 'factor': 1.15},
}

# ============================================
# Model Settings
# ============================================

MODEL_TRAINING_SAMPLES = 5000
MODEL_RANDOM_STATE = 42