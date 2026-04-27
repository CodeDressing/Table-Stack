"""
OCR processing for extracting data from report images
"""

import cv2
import pytesseract
import re
import os
from config import TESSERACT_PATHS


class OCRProcessor:
    """Handles OCR text extraction"""

    def __init__(self):
        self.available = self._setup_tesseract()

    def _setup_tesseract(self):
        """Setup Tesseract OCR"""
        for path in TESSERACT_PATHS:
            if os.path.exists(path):
                pytesseract.pytesseract.tesseract_cmd = path
                return True
        return False

    def extract_text(self, image_path):
        """Extract text from image"""
        if not self.available:
            return ""

        try:
            img = cv2.imread(image_path)
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)
            denoised = cv2.medianBlur(thresh, 3)
            return pytesseract.image_to_string(denoised)
        except Exception as e:
            print(f"OCR error: {e}")
            return ""

    def parse_top_report(self, text):
        """Parse top report (server info, tips, guests)"""
        data = {
            'server_name': '',
            'shift_start': '',
            'shift_end': '',
            'total_guests': 0,
            'avg_spend_per_guest': 0.0,
            'total_tips': 0.0,
            'tip_percentage': 0.0,
            'cash_tips': 0.0,
            'non_cash_tips': 0.0
        }

        # Server name
        name_match = re.search(r'Shift Review Summary\s+([A-Za-z\s]+)', text, re.IGNORECASE)
        if name_match:
            data['server_name'] = name_match.group(1).strip()

        # Shift times
        time_match = re.search(r'(\d+:\d+\s+[AP]M)\s*-\s*(\d+:\d+\s+[AP]M)', text, re.IGNORECASE)
        if time_match:
            data['shift_start'] = time_match.group(1)
            data['shift_end'] = time_match.group(2)

        # Guests
        guests_match = re.search(r'Total guests served\s+(\d+)', text, re.IGNORECASE)
        if guests_match:
            data['total_guests'] = int(guests_match.group(1))

        # Average spend
        avg_match = re.search(r'Average spend per guest\s+\$?([\d,]+\.?\d*)', text, re.IGNORECASE)
        if avg_match:
            data['avg_spend_per_guest'] = float(avg_match.group(1).replace(',', ''))

        # Tips
        tips_match = re.search(r'Non-cash tips\s+\(([\d.]+)%\)\s+\$?([\d,]+\.?\d*)', text, re.IGNORECASE)
        if tips_match:
            data['tip_percentage'] = float(tips_match.group(1))
            data['non_cash_tips'] = float(tips_match.group(2).replace(',', ''))

        cash_match = re.search(r'Cash tips \(declared\)\s+\$?([\d,]+\.?\d*)', text, re.IGNORECASE)
        if cash_match:
            data['cash_tips'] = float(cash_match.group(1).replace(',', ''))

        total_match = re.search(r'Total tips & fees\s+\$?([\d,]+\.?\d*)', text, re.IGNORECASE)
        if total_match:
            data['total_tips'] = float(total_match.group(1).replace(',', ''))

        return data

    def parse_bottom_report(self, text):
        """Parse bottom report (sales by category)"""
        data = {
            'food_qty': 0, 'food_sales': 0.0,
            'beer_qty': 0, 'beer_sales': 0.0,
            'liquor_qty': 0, 'liquor_sales': 0.0,
            'wine_btb_qty': 0, 'wine_btb_sales': 0.0,
            'wine_btg_qty': 0, 'wine_btg_sales': 0.0,
            'na_beverage_qty': 0, 'na_beverage_sales': 0.0,
            'total_net_sales': 0.0,
            'transaction_count': 0
        }

        # Food
        food_match = re.search(r'PT Food \((\d+)\)\s+\$([\d,]+\.?\d*)', text)
        if food_match:
            data['food_qty'] = int(food_match.group(1))
            data['food_sales'] = float(food_match.group(2).replace(',', ''))

        # Beer
        beer_match = re.search(r'PT Draft Beer \((\d+)\)\s+\$([\d,]+\.?\d*)', text)
        if beer_match:
            data['beer_qty'] = int(beer_match.group(1))
            data['beer_sales'] = float(beer_match.group(2).replace(',', ''))

        # Liquor
        liquor_match = re.search(r'SL Liquor \((\d+)\)\s+\$([\d,]+\.?\d*)', text)
        if liquor_match:
            data['liquor_qty'] = int(liquor_match.group(1))
            data['liquor_sales'] = float(liquor_match.group(2).replace(',', ''))

        # Wine BTB
        wine_btb_match = re.search(r'PT Wine BTB \((\d+)\)\s+\$([\d,]+\.?\d*)', text)
        if wine_btb_match:
            data['wine_btb_qty'] = int(wine_btb_match.group(1))
            data['wine_btb_sales'] = float(wine_btb_match.group(2).replace(',', ''))

        # Wine BTG
        wine_btg_match = re.search(r'PT Wine BTG \((\d+)\)\s+\$([\d,]+\.?\d*)', text)
        if wine_btg_match:
            data['wine_btg_qty'] = int(wine_btg_match.group(1))
            data['wine_btg_sales'] = float(wine_btg_match.group(2).replace(',', ''))

        # NA Beverage
        na_match = re.search(r'PT NA Beverage \((\d+)\)\s+\$([\d,]+\.?\d*)', text)
        if na_match:
            data['na_beverage_qty'] = int(na_match.group(1))
            data['na_beverage_sales'] = float(na_match.group(2).replace(',', ''))

        # Total sales
        sales_match = re.search(r'PT Dining Room \(\d+\)\s+\$([\d,]+\.?\d*)', text)
        if sales_match:
            data['total_net_sales'] = float(sales_match.group(1).replace(',', ''))

        # Transactions
        trans_match = re.search(r'Amount \((\d+)\)', text)
        if trans_match:
            data['transaction_count'] = int(trans_match.group(1))

        return data