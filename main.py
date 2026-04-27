"""
Parkside Prediction Platform - Main Entry Point
"""

import sys
import os
import tkinter as tk
from tkinter import messagebox

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


class ParksidePlatform:
    """Main application hub"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("⚡ PARKSIDE PREDICTION PLATFORM ⚡")
        self.root.geometry("1200x700")
        self.root.configure(bg='#0a0a0a')

        self._create_widgets()
        self.root.mainloop()

    def _create_widgets(self):
        """Create main platform interface"""

        # Header
        header = tk.Frame(self.root, bg='#16213e', height=100)
        header.pack(fill=tk.X)
        header.pack_propagate(False)

        title = tk.Label(header, text="⚡ PARKSIDE PREDICTION PLATFORM ⚡",
                        font=('Courier New', 28, 'bold'),
                        bg='#16213e', fg='#00ff41')
        title.pack(expand=True)

        subtitle = tk.Label(header, text="Sales Prediction System | Schedule Maker | Analytics Dashboard",
                           font=('Arial', 10), bg='#16213e', fg='#888888')
        subtitle.pack()

        # Main container
        main = tk.Frame(self.root, bg='#0a0a0a')
        main.pack(fill=tk.BOTH, expand=True, padx=50, pady=50)

        # Two main buttons
        btn_frame = tk.Frame(main, bg='#0a0a0a')
        btn_frame.pack(expand=True)

        # Sales Prediction Button
        sales_btn = tk.Button(btn_frame,
                             text="📊 SALES PREDICTION\n\nPredict sales from server reports\nWeather integration\nOCR data extraction\nHistorical analytics",
                             command=self._open_sales_prediction,
                             font=('Courier New', 14, 'bold'),
                             bg='#00ff41', fg='#0a0a0a',
                             cursor='hand2', height=8, width=35,
                             wraplength=300)
        sales_btn.pack(side=tk.LEFT, padx=30, expand=True)

        # Schedule Maker Button
        schedule_btn = tk.Button(btn_frame,
                                text="📅 SCHEDULE MAKER\n\nEmployee management\nAuto-schedule generation\nLabor law compliance\nShift optimization",
                                command=self._open_schedule_maker,
                                font=('Courier New', 14, 'bold'),
                                bg='#00cc33', fg='#0a0a0a',
                                cursor='hand2', height=8, width=35,
                                wraplength=300)
        schedule_btn.pack(side=tk.RIGHT, padx=30, expand=True)

        # Footer
        footer = tk.Frame(self.root, bg='#16213e', height=40)
        footer.pack(fill=tk.X, side=tk.BOTTOM)

        tk.Label(footer, text="Parkside Prediction Platform v1.0 | © 2024",
                font=('Arial', 9), bg='#16213e', fg='#888888').pack(expand=True)

    def _open_sales_prediction(self):
        """Open the sales prediction module"""
        try:
            from gui import SalesPredictionGUI
            self.root.withdraw()
            sales_app = SalesPredictionGUI()
            sales_app.root.protocol("WM_DELETE_WINDOW", lambda: self._on_module_close(sales_app.root))
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open Sales Prediction:\n{str(e)}")

    def _open_schedule_maker(self):
        """Open the schedule maker module"""
        try:
            # THIS IS THE IMPORT THAT MUST BE CORRECT
            from schedule_module.schedule_gui import ScheduleGUI

            self.root.withdraw()
            schedule_app = ScheduleGUI(parent=self.root)
            schedule_app.window.protocol("WM_DELETE_WINDOW", lambda: self._on_module_close(schedule_app.window))
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open Schedule Maker:\n{str(e)}")
            import traceback
            traceback.print_exc()
            self.root.deiconify()

    def _on_module_close(self, window):
        """Handle module window close"""
        window.destroy()
        self.root.deiconify()


if __name__ == "__main__":
    print("="*60)
    print("⚡ PARKSIDE PREDICTION PLATFORM ⚡")
    print("Sales Prediction + Schedule Management")
    print("="*60)
    print("Starting application...")
    app = ParksidePlatform()