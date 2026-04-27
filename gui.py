"""
Main GUI application with responsive scrolling and screen adjustment
Fully scrollable like the Schedule Maker
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import os
from datetime import datetime

from config import COLORS, FONTS, WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT, WINDOW_DEFAULT_WIDTH, WINDOW_DEFAULT_HEIGHT, LOCATION_CITY, LOCATION_STATE
from database import DatabaseManager
from weather_service import WeatherService
from ocr_processor import OCRProcessor
from models import SalesPredictor


class SalesPredictionGUI:
    """Main application window with responsive scrolling"""

    def __init__(self, parent=None):
        if parent:
            self.root = tk.Toplevel(parent)
        else:
            self.root = tk.Tk()

        self.root.title("📊 PARKSIDE SALES PREDICTION")
        self.root.configure(bg=COLORS['bg_dark'])

        # Set window size with minimum constraints
        self.root.minsize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)
        self.root.geometry(f"{WINDOW_DEFAULT_WIDTH}x{WINDOW_DEFAULT_HEIGHT}")

        # Initialize services
        self.db = DatabaseManager()
        self.weather_service = WeatherService()
        self.ocr = OCRProcessor()
        self.predictor = SalesPredictor()

        # Store data
        self.top_image_path = None
        self.bottom_image_path = None
        self.extracted_top = {}
        self.extracted_bottom = {}
        self.current_weather = None
        self.saved_reports = []

        # Create GUI
        self._create_widgets()

        # Handle close
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        if not parent:
            self.root.mainloop()

    def _create_widgets(self):
        """Create all GUI widgets with scrolling"""

        # Main container with scrollbar (same as schedule maker)
        main_container = tk.Frame(self.root, bg=COLORS['bg_dark'])
        main_container.pack(fill=tk.BOTH, expand=True)

        # Canvas for scrolling
        canvas = tk.Canvas(main_container, bg=COLORS['bg_dark'], highlightthickness=0)
        scrollbar = tk.Scrollbar(main_container, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=COLORS['bg_dark'])

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # Mouse wheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Create all sections in scrollable frame
        self._create_header(scrollable_frame)
        self._create_image_section(scrollable_frame)
        self._create_extract_button(scrollable_frame)
        self._create_editable_data_section(scrollable_frame)
        self._create_save_and_train_section(scrollable_frame)
        self._create_future_prediction_section(scrollable_frame)
        self._create_controls(scrollable_frame)
        self._create_results(scrollable_frame)
        self._create_history_button(scrollable_frame)

    def _create_header(self, parent):
        """Create header section"""
        header = tk.Frame(parent, bg=COLORS['bg_medium'], height=100)
        header.pack(fill=tk.X, pady=(0, 10))
        header.pack_propagate(False)

        title = tk.Label(header, text="📊 PARKSIDE SALES PREDICTION",
                        font=('Courier New', 24, 'bold'),
                        bg=COLORS['bg_medium'], fg=COLORS['primary'])
        title.pack(expand=True)

        subtitle = tk.Label(header, text="OCR Data Extraction | Weather Integration | ML Predictions | Historical Analysis",
                           font=FONTS['small'], bg=COLORS['bg_medium'], fg=COLORS['text_dim'])
        subtitle.pack()

    def _create_image_section(self, parent):
        """Create image upload section"""
        frame = tk.Frame(parent, bg=COLORS['bg_medium'], relief=tk.RAISED, bd=1)
        frame.pack(fill=tk.X, padx=20, pady=10)

        tk.Label(frame, text="📸 UPLOAD REPORT IMAGES", font=FONTS['heading'],
                bg=COLORS['bg_medium'], fg=COLORS['primary']).pack(pady=10)

        # Two columns using grid for responsive layout
        images_row = tk.Frame(frame, bg=COLORS['bg_medium'])
        images_row.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        images_row.grid_columnconfigure(0, weight=1)
        images_row.grid_columnconfigure(1, weight=1)

        # Top Report
        top_frame = tk.Frame(images_row, bg=COLORS['bg_light'], relief=tk.RAISED, bd=1)
        top_frame.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")

        tk.Label(top_frame, text="📋 TOP REPORT", font=FONTS['subheading'],
                bg=COLORS['bg_light'], fg=COLORS['secondary']).pack(pady=5)

        self.top_image_label = tk.Label(top_frame, text="No image loaded\n\nClick 'Upload Top Report'",
                                       bg=COLORS['bg_dark'], fg=COLORS['text_dim'],
                                       height=12, width=40)
        self.top_image_label.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

        tk.Button(top_frame, text="Upload Top Report", command=self._upload_top,
                 bg=COLORS['primary'], fg=COLORS['bg_dark'],
                 font=FONTS['body'], cursor='hand2').pack(pady=5, padx=10, fill=tk.X)

        # Bottom Report
        bottom_frame = tk.Frame(images_row, bg=COLORS['bg_light'], relief=tk.RAISED, bd=1)
        bottom_frame.grid(row=0, column=1, padx=5, pady=5, sticky="nsew")

        tk.Label(bottom_frame, text="📋 BOTTOM REPORT", font=FONTS['subheading'],
                bg=COLORS['bg_light'], fg=COLORS['secondary']).pack(pady=5)

        self.bottom_image_label = tk.Label(bottom_frame, text="No image loaded\n\nClick 'Upload Bottom Report'",
                                          bg=COLORS['bg_dark'], fg=COLORS['text_dim'],
                                          height=12, width=40)
        self.bottom_image_label.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

        tk.Button(bottom_frame, text="Upload Bottom Report", command=self._upload_bottom,
                 bg=COLORS['primary'], fg=COLORS['bg_dark'],
                 font=FONTS['body'], cursor='hand2').pack(pady=5, padx=10, fill=tk.X)

    def _create_extract_button(self, parent):
        """Create extract data button"""
        btn = tk.Button(parent, text="🔍 EXTRACT DATA FROM IMAGES", command=self._extract_data,
                       font=FONTS['heading'], bg=COLORS['secondary'], fg=COLORS['bg_dark'],
                       cursor='hand2', height=2)
        btn.pack(pady=10, padx=20, fill=tk.X)

    def _create_editable_data_section(self, parent):
        """Create editable data section for manual correction"""
        frame = tk.Frame(parent, bg=COLORS['bg_medium'], relief=tk.RAISED, bd=2)
        frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        header_frame = tk.Frame(frame, bg=COLORS['bg_medium'])
        header_frame.pack(fill=tk.X, padx=10, pady=5)

        tk.Label(header_frame, text="✏️ EDITABLE DATA SECTION", font=FONTS['heading'],
                bg=COLORS['bg_medium'], fg=COLORS['warning']).pack(side=tk.LEFT)

        tk.Label(header_frame, text="⚠️ Review and correct extracted data below", font=FONTS['small'],
                bg=COLORS['bg_medium'], fg=COLORS['text_dim']).pack(side=tk.RIGHT)

        notebook = ttk.Notebook(frame)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # === TOP REPORT EDITABLE TAB ===
        top_tab = tk.Frame(notebook, bg=COLORS['bg_dark'])
        notebook.add(top_tab, text="📋 Top Report Data (Editable)")

        # Create scrollable frame for top report fields
        top_canvas = tk.Canvas(top_tab, bg=COLORS['bg_dark'], highlightthickness=0)
        top_scrollbar = tk.Scrollbar(top_tab, orient="vertical", command=top_canvas.yview)
        top_scrollable = tk.Frame(top_canvas, bg=COLORS['bg_dark'])

        top_scrollable.bind("<Configure>", lambda e: top_canvas.configure(scrollregion=top_canvas.bbox("all")))
        top_canvas.create_window((0, 0), window=top_scrollable, anchor="nw")
        top_canvas.configure(yscrollcommand=top_scrollbar.set)

        self.top_entries = {}
        top_fields = [
            ("Server Name", "server_name", ""),
            ("Shift Start Time", "shift_start", ""),
            ("Shift End Time", "shift_end", ""),
            ("Total Guests", "total_guests", 0),
            ("Average Spend Per Guest ($)", "avg_spend_per_guest", 0.0),
            ("Total Tips ($)", "total_tips", 0.0),
            ("Tip Percentage (%)", "tip_percentage", 0.0),
            ("Cash Tips ($)", "cash_tips", 0.0),
            ("Non-Cash Tips ($)", "non_cash_tips", 0.0),
        ]

        for label, key, default in top_fields:
            field_frame = tk.Frame(top_scrollable, bg=COLORS['bg_dark'])
            field_frame.pack(fill=tk.X, pady=5, padx=10)

            tk.Label(field_frame, text=label, width=25, anchor='w',
                    bg=COLORS['bg_dark'], fg=COLORS['text_primary'],
                    font=FONTS['body']).pack(side=tk.LEFT)

            entry = tk.Entry(field_frame, width=30, font=FONTS['body'],
                            bg=COLORS['bg_light'], fg=COLORS['text_secondary'],
                            insertbackground=COLORS['primary'])
            entry.insert(0, str(default))
            entry.pack(side=tk.RIGHT, padx=10)
            self.top_entries[key] = entry

        top_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        top_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # === BOTTOM REPORT EDITABLE TAB ===
        bottom_tab = tk.Frame(notebook, bg=COLORS['bg_dark'])
        notebook.add(bottom_tab, text="📊 Bottom Report Data (Editable)")

        bottom_canvas = tk.Canvas(bottom_tab, bg=COLORS['bg_dark'], highlightthickness=0)
        bottom_scrollbar = tk.Scrollbar(bottom_tab, orient="vertical", command=bottom_canvas.yview)
        bottom_scrollable = tk.Frame(bottom_canvas, bg=COLORS['bg_dark'])

        bottom_scrollable.bind("<Configure>", lambda e: bottom_canvas.configure(scrollregion=bottom_canvas.bbox("all")))
        bottom_canvas.create_window((0, 0), window=bottom_scrollable, anchor="nw")
        bottom_canvas.configure(yscrollcommand=bottom_scrollbar.set)

        self.bottom_entries = {}
        bottom_fields = [
            ("Food Quantity", "food_qty", 0),
            ("Food Sales ($)", "food_sales", 0.0),
            ("Beer Quantity", "beer_qty", 0),
            ("Beer Sales ($)", "beer_sales", 0.0),
            ("Liquor Quantity", "liquor_qty", 0),
            ("Liquor Sales ($)", "liquor_sales", 0.0),
            ("Wine BTB Quantity", "wine_btb_qty", 0),
            ("Wine BTB Sales ($)", "wine_btb_sales", 0.0),
            ("Wine BTG Quantity", "wine_btg_qty", 0),
            ("Wine BTG Sales ($)", "wine_btg_sales", 0.0),
            ("NA Beverage Quantity", "na_beverage_qty", 0),
            ("NA Beverage Sales ($)", "na_beverage_sales", 0.0),
            ("Total Net Sales ($)", "total_net_sales", 0.0),
            ("Number of Transactions", "transaction_count", 0),
        ]

        for label, key, default in bottom_fields:
            field_frame = tk.Frame(bottom_scrollable, bg=COLORS['bg_dark'])
            field_frame.pack(fill=tk.X, pady=5, padx=10)

            tk.Label(field_frame, text=label, width=25, anchor='w',
                    bg=COLORS['bg_dark'], fg=COLORS['text_primary'],
                    font=FONTS['body']).pack(side=tk.LEFT)

            entry = tk.Entry(field_frame, width=30, font=FONTS['body'],
                            bg=COLORS['bg_light'], fg=COLORS['text_secondary'],
                            insertbackground=COLORS['primary'])
            entry.insert(0, str(default))
            entry.pack(side=tk.RIGHT, padx=10)
            self.bottom_entries[key] = entry

        bottom_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        bottom_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Buttons for manual entry
        button_frame = tk.Frame(frame, bg=COLORS['bg_medium'])
        button_frame.pack(fill=tk.X, padx=10, pady=10)

        tk.Button(button_frame, text="🔄 Reset to Extracted Values", command=self._reset_to_extracted,
                 bg=COLORS['info'], fg=COLORS['bg_dark'], font=FONTS['body'],
                 cursor='hand2').pack(side=tk.LEFT, padx=5)

        tk.Button(button_frame, text="✅ Use Current Values for Prediction", command=self._use_edited_values,
                 bg=COLORS['success'], fg=COLORS['bg_dark'], font=FONTS['body'],
                 cursor='hand2').pack(side=tk.LEFT, padx=5)

    def _create_save_and_train_section(self, parent):
        """Create section for saving data and retraining model"""
        frame = tk.Frame(parent, bg=COLORS['bg_medium'], relief=tk.RAISED, bd=2)
        frame.pack(fill=tk.X, padx=20, pady=10)

        tk.Label(frame, text="💾 SAVE & TRAIN", font=FONTS['heading'],
                bg=COLORS['bg_medium'], fg=COLORS['primary']).pack(pady=10)

        # Two columns
        row = tk.Frame(frame, bg=COLORS['bg_medium'])
        row.pack(fill=tk.X, padx=20, pady=10)

        # Left column - Save current data
        save_frame = tk.Frame(row, bg=COLORS['bg_light'], relief=tk.RAISED, bd=1)
        save_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10)

        tk.Label(save_frame, text="Save Current Shift Data", font=FONTS['subheading'],
                bg=COLORS['bg_light'], fg=COLORS['secondary']).pack(pady=5)

        actual_sales_frame = tk.Frame(save_frame, bg=COLORS['bg_light'])
        actual_sales_frame.pack(pady=5)
        tk.Label(actual_sales_frame, text="Actual Sales ($):", font=FONTS['body'],
                bg=COLORS['bg_light'], fg=COLORS['text_primary']).pack(side=tk.LEFT, padx=5)
        self.actual_sales_entry = tk.Entry(actual_sales_frame, width=15, font=FONTS['body'],
                                           bg=COLORS['bg_dark'], fg=COLORS['text_secondary'])
        self.actual_sales_entry.pack(side=tk.LEFT, padx=5)

        tk.Button(save_frame, text="💾 Save to Database", command=self._save_current_data,
                 bg=COLORS['primary'], fg=COLORS['bg_dark'], font=FONTS['body'],
                 cursor='hand2').pack(pady=5, padx=10, fill=tk.X)

        # Right column - Retrain model
        train_frame = tk.Frame(row, bg=COLORS['bg_light'], relief=tk.RAISED, bd=1)
        train_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10)

        tk.Label(train_frame, text="Model Training", font=FONTS['subheading'],
                bg=COLORS['bg_light'], fg=COLORS['secondary']).pack(pady=5)

        self.training_status = tk.Label(train_frame, text="Ready to train", font=FONTS['small'],
                                       bg=COLORS['bg_light'], fg=COLORS['text_dim'])
        self.training_status.pack()

        tk.Button(train_frame, text="🔄 Retrain Model with All Data", command=self._retrain_model,
                 bg=COLORS['warning'], fg=COLORS['bg_dark'], font=FONTS['body'],
                 cursor='hand2').pack(pady=5, padx=10, fill=tk.X)

        # Statistics display
        stats_frame = tk.Frame(frame, bg=COLORS['bg_dark'], relief=tk.RAISED, bd=1)
        stats_frame.pack(fill=tk.X, padx=20, pady=10)

        self.stats_label = tk.Label(stats_frame, text="Loading statistics...", font=FONTS['small'],
                                    bg=COLORS['bg_dark'], fg=COLORS['text_primary'])
        self.stats_label.pack(pady=5)

        self._update_statistics()

    def _create_future_prediction_section(self, parent):
        """Create section for predicting future shifts"""
        frame = tk.Frame(parent, bg=COLORS['bg_medium'], relief=tk.RAISED, bd=2)
        frame.pack(fill=tk.X, padx=20, pady=10)

        tk.Label(frame, text="🔮 FUTURE SHIFT PREDICTION", font=FONTS['heading'],
                bg=COLORS['bg_medium'], fg=COLORS['primary']).pack(pady=10)

        # Prediction settings row
        settings_row = tk.Frame(frame, bg=COLORS['bg_medium'])
        settings_row.pack(fill=tk.X, padx=20, pady=10)

        # Day of week selection
        day_frame = tk.Frame(settings_row, bg=COLORS['bg_medium'])
        day_frame.pack(side=tk.LEFT, padx=20)

        tk.Label(day_frame, text="Select Day:", font=FONTS['body'],
                bg=COLORS['bg_medium'], fg=COLORS['text_primary']).pack(side=tk.LEFT)

        self.prediction_day_var = tk.StringVar(value="Monday")
        day_options = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        day_menu = ttk.Combobox(day_frame, textvariable=self.prediction_day_var, values=day_options, width=12)
        day_menu.pack(side=tk.LEFT, padx=5)

        # Shift selection for prediction
        shift_frame = tk.Frame(settings_row, bg=COLORS['bg_medium'])
        shift_frame.pack(side=tk.LEFT, padx=20)

        tk.Label(shift_frame, text="Shift:", font=FONTS['body'],
                bg=COLORS['bg_medium'], fg=COLORS['text_primary']).pack(side=tk.LEFT)

        self.prediction_shift_var = tk.StringVar(value="PM")
        pred_am = tk.Radiobutton(shift_frame, text="AM", variable=self.prediction_shift_var, value="AM",
                                 bg=COLORS['bg_medium'], fg=COLORS['text_secondary'])
        pred_pm = tk.Radiobutton(shift_frame, text="PM", variable=self.prediction_shift_var, value="PM",
                                 bg=COLORS['bg_medium'], fg=COLORS['text_secondary'])
        pred_am.pack(side=tk.LEFT, padx=5)
        pred_pm.pack(side=tk.LEFT, padx=5)

        # Historical data toggle
        hist_frame = tk.Frame(settings_row, bg=COLORS['bg_medium'])
        hist_frame.pack(side=tk.LEFT, padx=20)

        self.use_historical_var = tk.BooleanVar(value=True)
        tk.Checkbutton(hist_frame, text="Use Historical Data", variable=self.use_historical_var,
                      bg=COLORS['bg_medium'], fg=COLORS['text_primary'],
                      selectcolor=COLORS['bg_medium']).pack()

        # Predict button
        tk.Button(frame, text="📈 PREDICT FUTURE SHIFT", command=self._predict_future_shift,
                 bg=COLORS['secondary'], fg=COLORS['bg_dark'], font=FONTS['heading'],
                 cursor='hand2', height=1).pack(pady=10, padx=20, fill=tk.X)

        # Future prediction results
        future_frame = tk.Frame(frame, bg=COLORS['bg_dark'], relief=tk.RAISED, bd=1)
        future_frame.pack(fill=tk.X, padx=20, pady=10)

        self.future_prediction_label = tk.Label(future_frame, text="Future Prediction: Not calculated yet",
                                                font=FONTS['body'], bg=COLORS['bg_dark'], fg=COLORS['text_primary'])
        self.future_prediction_label.pack(pady=5)

        self.tips_prediction_label = tk.Label(future_frame, text="Tips Prediction: Not calculated yet",
                                              font=FONTS['body'], bg=COLORS['bg_dark'], fg=COLORS['text_primary'])
        self.tips_prediction_label.pack(pady=5)

    def _create_controls(self, parent):
        """Create controls section"""
        frame = tk.Frame(parent, bg=COLORS['bg_medium'], relief=tk.RAISED, bd=1)
        frame.pack(fill=tk.X, padx=20, pady=10)

        tk.Label(frame, text="⚙️ CONTROLS", font=FONTS['heading'],
                bg=COLORS['bg_medium'], fg=COLORS['primary']).pack(pady=10)

        controls_row = tk.Frame(frame, bg=COLORS['bg_medium'])
        controls_row.pack(fill=tk.X, padx=20, pady=10)

        # Date entry
        date_frame = tk.Frame(controls_row, bg=COLORS['bg_medium'])
        date_frame.pack(side=tk.LEFT, padx=20)

        tk.Label(date_frame, text="Date:", font=FONTS['body'],
                bg=COLORS['bg_medium'], fg=COLORS['text_primary']).pack(side=tk.LEFT)

        self.date_entry = tk.Entry(date_frame, width=12, font=FONTS['body'],
                                   bg=COLORS['bg_dark'], fg=COLORS['text_primary'],
                                   insertbackground=COLORS['primary'])
        self.date_entry.insert(0, datetime.now().strftime('%Y-%m-%d'))
        self.date_entry.pack(side=tk.LEFT, padx=5)

        # Weather button
        tk.Button(controls_row, text="🌤️ Fetch Weather", command=self._fetch_weather,
                 bg=COLORS['info'], fg=COLORS['bg_dark'], font=FONTS['body'],
                 cursor='hand2').pack(side=tk.LEFT, padx=20)

        # Predict button
        tk.Button(controls_row, text="🔮 PREDICT CURRENT SHIFT", command=self._predict_current_shift,
                 bg=COLORS['primary'], fg=COLORS['bg_dark'], font=FONTS['heading'],
                 cursor='hand2', height=1).pack(side=tk.LEFT, padx=20)

    def _create_results(self, parent):
        """Create results section"""
        frame = tk.Frame(parent, bg=COLORS['bg_medium'], relief=tk.RAISED, bd=1)
        frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        tk.Label(frame, text="📈 CURRENT SHIFT RESULTS", font=FONTS['heading'],
                bg=COLORS['bg_medium'], fg=COLORS['primary']).pack(pady=10)

        self.prediction_label = tk.Label(frame, text="$---", font=('Courier New', 48, 'bold'),
                                         bg=COLORS['bg_medium'], fg=COLORS['success'])
        self.prediction_label.pack(pady=10)

        self.weather_label = tk.Label(frame, text="Weather: Not fetched", font=FONTS['body'],
                                      bg=COLORS['bg_medium'], fg=COLORS['text_dim'])
        self.weather_label.pack()

        self.insights_text = tk.Text(frame, height=8, font=FONTS['body'],
                                     bg=COLORS['bg_dark'], fg=COLORS['text_secondary'],
                                     wrap=tk.WORD)
        self.insights_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def _create_history_button(self, parent):
        """Create history button"""
        btn = tk.Button(parent, text="📜 VIEW HISTORY", command=self._show_history,
                       font=FONTS['heading'], bg=COLORS['tertiary'], fg=COLORS['primary'],
                       cursor='hand2', height=2)
        btn.pack(pady=20, padx=20, fill=tk.X)

    def _upload_top(self):
        file_path = filedialog.askopenfilename(filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp")])
        if file_path:
            self.top_image_path = file_path
            img = Image.open(file_path)
            img.thumbnail((350, 350))
            photo = ImageTk.PhotoImage(img)
            self.top_image_label.configure(image=photo, text="")
            self.top_image_label.image = photo

    def _upload_bottom(self):
        file_path = filedialog.askopenfilename(filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp")])
        if file_path:
            self.bottom_image_path = file_path
            img = Image.open(file_path)
            img.thumbnail((350, 350))
            photo = ImageTk.PhotoImage(img)
            self.bottom_image_label.configure(image=photo, text="")
            self.bottom_image_label.image = photo

    def _extract_data(self):
        """Extract data from both images"""
        if not self.top_image_path or not self.bottom_image_path:
            messagebox.showwarning("Missing Images", "Please upload both top and bottom report images")
            return

        try:
            top_text = self.ocr.extract_text(self.top_image_path)
            self.extracted_top = self.ocr.parse_top_report(top_text)

            for key, entry in self.top_entries.items():
                value = self.extracted_top.get(key, "")
                entry.delete(0, tk.END)
                entry.insert(0, str(value))

            bottom_text = self.ocr.extract_text(self.bottom_image_path)
            self.extracted_bottom = self.ocr.parse_bottom_report(bottom_text)

            for key, entry in self.bottom_entries.items():
                value = self.extracted_bottom.get(key, 0)
                entry.delete(0, tk.END)
                if isinstance(value, float):
                    entry.insert(0, f"{value:.2f}")
                else:
                    entry.insert(0, str(value))

            messagebox.showinfo("Success", "Data extracted! Please review and correct if needed.")

        except Exception as e:
            messagebox.showerror("Error", f"Extraction failed: {str(e)}")

    def _reset_to_extracted(self):
        """Reset to extracted values"""
        if self.extracted_top:
            for key, entry in self.top_entries.items():
                value = self.extracted_top.get(key, "")
                entry.delete(0, tk.END)
                entry.insert(0, str(value))

        if self.extracted_bottom:
            for key, entry in self.bottom_entries.items():
                value = self.extracted_bottom.get(key, 0)
                entry.delete(0, tk.END)
                if isinstance(value, float):
                    entry.insert(0, f"{value:.2f}")
                else:
                    entry.insert(0, str(value))

        messagebox.showinfo("Reset Complete", "Fields reset to extracted values.")

    def _use_edited_values(self):
        """Use edited values for prediction"""
        self.edited_top = {}
        for key, entry in self.top_entries.items():
            value = entry.get()
            if key in ['total_guests']:
                try:
                    self.edited_top[key] = int(float(value)) if value else 0
                except:
                    self.edited_top[key] = 0
            elif key in ['avg_spend_per_guest', 'total_tips', 'tip_percentage', 'cash_tips', 'non_cash_tips']:
                try:
                    self.edited_top[key] = float(value) if value else 0.0
                except:
                    self.edited_top[key] = 0.0
            else:
                self.edited_top[key] = value

        self.edited_bottom = {}
        for key, entry in self.bottom_entries.items():
            value = entry.get()
            if key in ['food_qty', 'beer_qty', 'liquor_qty', 'wine_btb_qty', 'wine_btg_qty', 'na_beverage_qty', 'transaction_count']:
                try:
                    self.edited_bottom[key] = int(float(value)) if value else 0
                except:
                    self.edited_bottom[key] = 0
            else:
                try:
                    self.edited_bottom[key] = float(value) if value else 0.0
                except:
                    self.edited_bottom[key] = 0.0

        food = self.edited_bottom.get('food_sales', 0)
        beer = self.edited_bottom.get('beer_sales', 0)
        liquor = self.edited_bottom.get('liquor_sales', 0)
        wine = self.edited_bottom.get('wine_btb_sales', 0) + self.edited_bottom.get('wine_btg_sales', 0)
        total_sales = food + beer + liquor + wine

        self.bottom_entries['total_net_sales'].delete(0, tk.END)
        self.bottom_entries['total_net_sales'].insert(0, f"{total_sales:.2f}")
        self.edited_bottom['total_net_sales'] = total_sales

        messagebox.showinfo("Data Updated", "Edited values saved!")

    def _fetch_weather(self):
        date_str = self.date_entry.get()
        shift = "PM"
        self.current_weather = self.weather_service.get_weather(date_str, shift)
        self.weather_label.config(text=f"Weather: {self.current_weather['temp']:.1f}°F, {self.current_weather['condition']}")
        messagebox.showinfo("Weather", f"Temperature: {self.current_weather['temp']:.1f}°F\nCondition: {self.current_weather['condition']}")

    def _predict_current_shift(self):
        """Predict current shift based on edited values"""
        try:
            if not hasattr(self, 'edited_bottom') or not self.edited_bottom:
                messagebox.showwarning("No Data", "Please extract and use edited values first")
                return

            food = self.edited_bottom.get('food_sales', 0)
            beer = self.edited_bottom.get('beer_sales', 0)
            liquor = self.edited_bottom.get('liquor_sales', 0)
            wine = self.edited_bottom.get('wine_btb_sales', 0) + self.edited_bottom.get('wine_btg_sales', 0)
            transactions = self.edited_bottom.get('transaction_count', 0)
            guests = self.edited_top.get('total_guests', 0)

            if not self.current_weather:
                self._fetch_weather()

            temp = self.current_weather['temp'] if self.current_weather else 70
            shift = "PM"

            prediction = self.predictor.predict(food, beer, liquor, wine, transactions, guests, temp)

            if shift == "PM":
                prediction *= 1.15

            self.prediction_label.config(text=f"${prediction:,.2f}")

            if prediction > 1000:
                self.prediction_label.config(fg=COLORS['success'])
            elif prediction > 700:
                self.prediction_label.config(fg=COLORS['warning'])
            else:
                self.prediction_label.config(fg=COLORS['error'])

            food_percent = (food / (food + beer + liquor + wine) * 100) if (food + beer + liquor + wine) > 0 else 0

            insights = f"""
📊 SALES BREAKDOWN:
• Server: {self.edited_top.get('server_name', 'Unknown')}
• Current Total: ${food + beer + liquor + wine:,.2f}
• Predicted Total: ${prediction:,.2f}
• Food: {food_percent:.1f}% of sales
• Guests: {guests}
• Transactions: {transactions}

🌤️ WEATHER: {temp:.1f}°F - {self.current_weather['condition']}

💡 RECOMMENDATIONS:
"""
            if food_percent < 40:
                insights += "• Food sales are low - consider food specials\n"
            if temp > 85:
                insights += "• HOT WEATHER: Promote cold beverages\n"
            elif temp < 45:
                insights += "• COLD WEATHER: Promote hot food\n"

            self.insights_text.delete(1.0, tk.END)
            self.insights_text.insert(1.0, insights)

        except Exception as e:
            messagebox.showerror("Error", f"Prediction failed: {str(e)}")

    def _save_current_data(self):
        """Save current data to database"""
        try:
            if not hasattr(self, 'edited_bottom') or not self.edited_bottom:
                messagebox.showwarning("No Data", "Please extract and use edited values first")
                return

            actual_sales = float(self.actual_sales_entry.get()) if self.actual_sales_entry.get() else 0

            if actual_sales <= 0:
                messagebox.showwarning("Missing Data", "Please enter actual sales amount")
                return

            food = self.edited_bottom.get('food_sales', 0)
            beer = self.edited_bottom.get('beer_sales', 0)
            liquor = self.edited_bottom.get('liquor_sales', 0)
            wine = self.edited_bottom.get('wine_btb_sales', 0) + self.edited_bottom.get('wine_btg_sales', 0)
            total_sales = food + beer + liquor + wine
            transactions = self.edited_bottom.get('transaction_count', 0)
            guests = self.edited_top.get('total_guests', 0)

            date_obj = datetime.strptime(self.date_entry.get(), '%Y-%m-%d')

            data = (
                self.date_entry.get(),
                "PM",
                self.edited_top.get('server_name', 'Unknown'),
                f"{LOCATION_CITY}, {LOCATION_STATE}",
                self.edited_top.get('shift_start', ''),
                self.edited_top.get('shift_end', ''),
                guests,
                self.edited_top.get('avg_spend_per_guest', 0),
                self.edited_top.get('total_tips', 0),
                self.edited_top.get('tip_percentage', 0),
                self.edited_top.get('cash_tips', 0),
                self.edited_top.get('non_cash_tips', 0),
                self.edited_bottom.get('food_qty', 0), food,
                self.edited_bottom.get('beer_qty', 0), beer,
                self.edited_bottom.get('liquor_qty', 0), liquor,
                self.edited_bottom.get('wine_btb_qty', 0), self.edited_bottom.get('wine_btb_sales', 0),
                self.edited_bottom.get('wine_btg_qty', 0), self.edited_bottom.get('wine_btg_sales', 0),
                self.edited_bottom.get('na_beverage_qty', 0), self.edited_bottom.get('na_beverage_sales', 0),
                total_sales, transactions,
                self.current_weather['temp'] if self.current_weather else 70,
                self.current_weather['condition'] if self.current_weather else 'Unknown',
                self.current_weather.get('humidity', 0) if self.current_weather else 0,
                self.current_weather.get('wind_speed', 0) if self.current_weather else 0,
                date_obj.weekday(), 1 if date_obj.weekday() >= 5 else 0, date_obj.month,
                actual_sales
            )

            self.db.save_report(data)
            messagebox.showinfo("Success", f"Data saved! Actual sales: ${actual_sales:,.2f}")
            self._update_statistics()
            self.actual_sales_entry.delete(0, tk.END)

        except Exception as e:
            messagebox.showerror("Error", f"Save failed: {str(e)}")

    def _retrain_model(self):
        """Retrain the model"""
        try:
            self.training_status.config(text="Training in progress...", fg=COLORS['warning'])
            self.root.update()

            self.predictor.train_model()

            self.training_status.config(text="Training complete! Model updated.", fg=COLORS['success'])
            messagebox.showinfo("Success", "Model retrained with all historical data!")

        except Exception as e:
            self.training_status.config(text="Training failed", fg=COLORS['error'])
            messagebox.showerror("Error", f"Training failed: {str(e)}")

    def _predict_future_shift(self):
        """Predict future shift sales and tips"""
        try:
            day_name = self.prediction_day_var.get()
            shift = self.prediction_shift_var.get()
            use_historical = self.use_historical_var.get()

            day_map = {"Monday": 0, "Tuesday": 1, "Wednesday": 2, "Thursday": 3, "Friday": 4, "Saturday": 5, "Sunday": 6}
            target_weekday = day_map.get(day_name, 0)

            all_reports = self.db.get_all_reports(limit=1000)

            if use_historical and len(all_reports) > 0:
                same_day_reports = []
                for report in all_reports:
                    try:
                        report_date = datetime.strptime(report[1], '%Y-%m-%d')
                        if report_date.weekday() == target_weekday:
                            same_day_reports.append(report)
                    except:
                        pass

                if same_day_reports:
                    avg_sales = sum(r[27] for r in same_day_reports) / len(same_day_reports)
                    avg_tips = sum(r[9] for r in same_day_reports) / len(same_day_reports)
                    avg_tip_percent = sum(r[10] for r in same_day_reports) / len(same_day_reports)
                    avg_guests = sum(r[7] for r in same_day_reports) / len(same_day_reports)

                    historical_text = f"\n📊 Historical Data ({len(same_day_reports)} previous {day_name} shifts):"
                    historical_text += f"\n   Average Sales: ${avg_sales:,.2f}"
                    historical_text += f"\n   Average Tips: ${avg_tips:,.2f}"
                    historical_text += f"\n   Average Tip %: {avg_tip_percent:.1f}%"
                else:
                    historical_text = f"\n⚠️ No historical data for {day_name}. Using default estimates."
                    avg_sales = 750
                    avg_tip_percent = 18.5
                    avg_tips = avg_sales * (avg_tip_percent / 100)
            else:
                historical_text = "\n⚠️ No historical data available. Using default estimates."
                avg_sales = 750
                avg_tip_percent = 18.5
                avg_tips = avg_sales * (avg_tip_percent / 100)

            if shift == "PM":
                predicted_sales = avg_sales * 1.15
                predicted_tips = avg_tips * 1.15
            else:
                predicted_sales = avg_sales
                predicted_tips = avg_tips

            future_date = self._get_next_weekday(target_weekday)
            estimated_weather = self.weather_service.get_weather(future_date.strftime('%Y-%m-%d'), shift)

            result_text = f"""
╔══════════════════════════════════════════════════════════════╗
║           FUTURE SHIFT PREDICTION                           ║
╠══════════════════════════════════════════════════════════════╣
║ Day: {day_name} ({future_date.strftime('%B %d, %Y')})                         
║ Shift: {shift}                                                  
╠══════════════════════════════════════════════════════════════╣
║ 📈 PREDICTED SALES: ${predicted_sales:,.2f}                               
║ 💰 PREDICTED TIPS: ${predicted_tips:,.2f}                                 
║ 📊 PREDICTED TIP %: {avg_tip_percent:.1f}%                                   
╠══════════════════════════════════════════════════════════════╣
║ 🌤️ ESTIMATED WEATHER:                                         
║    Temperature: {estimated_weather['temp']:.1f}°F                          
║    Condition: {estimated_weather['condition']}                              
╚══════════════════════════════════════════════════════════════╝
{historical_text}
"""

            self.future_prediction_label.config(text=f"📈 Predicted Sales: ${predicted_sales:,.2f}")
            self.tips_prediction_label.config(text=f"💰 Predicted Tips: ${predicted_tips:,.2f} ({avg_tip_percent:.1f}%)")

            messagebox.showinfo("Future Shift Prediction", result_text)

        except Exception as e:
            messagebox.showerror("Error", f"Future prediction failed: {str(e)}")

    def _get_next_weekday(self, target_weekday):
        """Get next occurrence of a weekday"""
        today = datetime.now()
        days_ahead = target_weekday - today.weekday()
        if days_ahead <= 0:
            days_ahead += 7
        return today + timedelta(days=days_ahead)

    def _update_statistics(self):
        """Update statistics display"""
        try:
            stats = self.db.get_statistics()
            self.stats_label.config(text=f"📊 Database Stats: {stats['total_reports']} reports | {stats['total_servers']} servers | Avg Sales: ${stats['avg_sales']:,.2f}")
        except:
            self.stats_label.config(text="📊 Database Stats: Loading...")

    def _show_history(self):
        """Show history window"""
        history_window = tk.Toplevel(self.root)
        history_window.title("Sales History")
        history_window.geometry("1200x500")
        history_window.configure(bg=COLORS['bg_dark'])

        rows = self.db.get_all_reports()

        if not rows:
            tk.Label(history_window, text="No data yet", font=FONTS['body'],
                    bg=COLORS['bg_dark'], fg=COLORS['text_dim']).pack(expand=True)
            return

        tree = ttk.Treeview(history_window, columns=('Date', 'Shift', 'Server', 'Sales', 'Tips', 'Guests', 'Temp', 'Predicted'), show='headings')

        for col in tree['columns']:
            tree.heading(col, text=col)
            tree.column(col, width=120)

        for row in rows:
            tree.insert('', 'end', values=(
                row[1], row[2], row[3], f"${row[27]:.0f}", f"${row[9]:.0f}", row[7], f"{row[29]:.0f}°F", f"${row[34]:.0f}" if row[34] else "N/A"
            ))

        tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        btn_frame = tk.Frame(history_window, bg=COLORS['bg_dark'])
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="Export to CSV", command=self._export_data,
                 bg=COLORS['primary'], fg=COLORS['bg_dark'], font=FONTS['body'],
                 cursor='hand2').pack(side=tk.LEFT, padx=5)

    def _export_data(self):
        """Export data to CSV"""
        filename = self.db.export_to_csv()
        if filename:
            messagebox.showinfo("Export Complete", f"Data exported to {filename}")
        else:
            messagebox.showwarning("No Data", "No data to export")

    def _on_close(self):
        """Handle window close"""
        self.db.close()
        self.root.destroy()