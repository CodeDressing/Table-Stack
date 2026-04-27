"""
Database operations for the Restaurant Sales System
Complete upgraded version with full training and analytics support
"""

import sqlite3
import os
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from config import DATABASE_PATH, EXPORTS_DIR


class DatabaseManager:
    """Handles all database operations with full training support"""

    def __init__(self):
        os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
        self.conn = sqlite3.connect(DATABASE_PATH)
        self.conn.row_factory = sqlite3.Row
        self.init_tables()
        print("✅ Database initialized")

    def init_tables(self):
        """Initialize all database tables"""
        cursor = self.conn.cursor()

        # Main sales reports table (enhanced)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sales_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_date TEXT NOT NULL,
                shift TEXT NOT NULL,
                server_name TEXT NOT NULL,
                location TEXT,
                shift_start TEXT,
                shift_end TEXT,
                total_guests INTEGER,
                avg_spend_per_guest REAL,
                total_tips REAL,
                tip_percentage REAL,
                cash_tips REAL,
                non_cash_tips REAL,
                food_qty INTEGER,
                food_sales REAL,
                beer_qty INTEGER,
                beer_sales REAL,
                liquor_qty INTEGER,
                liquor_sales REAL,
                wine_btb_qty INTEGER,
                wine_btb_sales REAL,
                wine_btg_qty INTEGER,
                wine_btg_sales REAL,
                na_beverage_qty INTEGER,
                na_beverage_sales REAL,
                total_net_sales REAL,
                transaction_count INTEGER,
                weather_temp REAL,
                weather_condition TEXT,
                weather_humidity INTEGER,
                weather_wind_speed REAL,
                day_of_week INTEGER,
                is_weekend INTEGER,
                month INTEGER,
                predicted_sales REAL,
                actual_sales REAL,
                created_at TEXT
            )
        ''')

        # Training data table (for ML model)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS training_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_id INTEGER,
                features TEXT,
                target_sales REAL,
                target_tips REAL,
                training_date TEXT,
                is_trained INTEGER DEFAULT 0,
                FOREIGN KEY (report_id) REFERENCES sales_reports(id)
            )
        ''')

        # Model performance tracking
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS model_performance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                training_date TEXT NOT NULL,
                model_type TEXT NOT NULL,
                r2_score REAL,
                mae REAL,
                rmse REAL,
                training_samples INTEGER,
                notes TEXT
            )
        ''')

        # Daily aggregates table (for faster analytics)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_aggregates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_date TEXT UNIQUE NOT NULL,
                day_of_week TEXT,
                total_sales REAL,
                total_tips REAL,
                total_guests INTEGER,
                total_transactions INTEGER,
                avg_tip_percentage REAL,
                am_sales REAL,
                pm_sales REAL,
                updated_at TEXT
            )
        ''')

        # Weekly patterns table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS weekly_patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                day_of_week TEXT,
                shift TEXT,
                avg_sales REAL,
                avg_tips REAL,
                avg_guests REAL,
                avg_transactions REAL,
                avg_tip_percentage REAL,
                sample_count INTEGER,
                last_updated TEXT
            )
        ''')

        self.conn.commit()
        print("✅ All tables initialized")

    def save_report(self, data):
        """Save a complete sales report to database"""
        cursor = self.conn.cursor()

        # Check if report already exists for this date and server
        cursor.execute('''
            SELECT id FROM sales_reports 
            WHERE report_date = ? AND server_name = ? AND shift = ?
        ''', (data[0], data[2], data[1]))

        existing = cursor.fetchone()

        if existing:
            # Update existing report
            cursor.execute('''
                UPDATE sales_reports SET
                    shift_start = ?, shift_end = ?, total_guests = ?,
                    avg_spend_per_guest = ?, total_tips = ?, tip_percentage = ?,
                    cash_tips = ?, non_cash_tips = ?, food_qty = ?, food_sales = ?,
                    beer_qty = ?, beer_sales = ?, liquor_qty = ?, liquor_sales = ?,
                    wine_btb_qty = ?, wine_btb_sales = ?, wine_btg_qty = ?, wine_btg_sales = ?,
                    na_beverage_qty = ?, na_beverage_sales = ?, total_net_sales = ?,
                    transaction_count = ?, weather_temp = ?, weather_condition = ?,
                    weather_humidity = ?, weather_wind_speed = ?, day_of_week = ?,
                    is_weekend = ?, month = ?, predicted_sales = ?, actual_sales = ?,
                    updated_at = ?
                WHERE report_date = ? AND server_name = ? AND shift = ?
            ''', (
                data[4], data[5], data[6], data[7], data[8], data[9],
                data[10], data[11], data[12], data[13], data[14], data[15],
                data[16], data[17], data[18], data[19], data[20], data[21],
                data[22], data[23], data[24], data[25], data[26], data[27],
                data[28], data[29], data[30], data[31], data[32], data[33],
                datetime.now().isoformat(), data[0], data[2], data[1]
            ))
            report_id = existing['id']
        else:
            # Insert new report
            cursor.execute('''
                INSERT INTO sales_reports (
                    report_date, shift, server_name, location,
                    shift_start, shift_end, total_guests, avg_spend_per_guest,
                    total_tips, tip_percentage, cash_tips, non_cash_tips,
                    food_qty, food_sales, beer_qty, beer_sales,
                    liquor_qty, liquor_sales, wine_btb_qty, wine_btb_sales,
                    wine_btg_qty, wine_btg_sales, na_beverage_qty, na_beverage_sales,
                    total_net_sales, transaction_count,
                    weather_temp, weather_condition, weather_humidity, weather_wind_speed,
                    day_of_week, is_weekend, month, predicted_sales, actual_sales, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', data + (datetime.now().isoformat(),))
            report_id = cursor.lastrowid

        self.conn.commit()

        # Update daily aggregates
        self._update_daily_aggregates(data[0])

        # Update weekly patterns
        self._update_weekly_patterns()

        # Add to training data if actual sales is provided
        if data[34] and data[34] > 0:
            self._add_to_training_data(report_id, data)

        return report_id

    def _add_to_training_data(self, report_id, data):
        """Add report to training data for ML model"""
        cursor = self.conn.cursor()

        # Prepare features as JSON
        features = {
            'food_sales': data[13],
            'beer_sales': data[15],
            'liquor_sales': data[17],
            'wine_sales': data[19] + data[21],
            'transactions': data[25],
            'guests': data[6],
            'temperature': data[26],
            'day_of_week': data[30],
            'is_weekend': data[31],
            'shift': data[1]
        }

        import json
        features_json = json.dumps(features)

        cursor.execute('''
            INSERT INTO training_data (report_id, features, target_sales, target_tips, training_date, is_trained)
            VALUES (?, ?, ?, ?, ?, 0)
        ''', (report_id, features_json, data[24], data[8], datetime.now().isoformat()))

        self.conn.commit()

    def _update_daily_aggregates(self, report_date):
        """Update daily aggregate data"""
        cursor = self.conn.cursor()

        # Get all reports for this date
        cursor.execute('''
            SELECT shift, total_net_sales, total_tips, total_guests, transaction_count, tip_percentage
            FROM sales_reports WHERE report_date = ?
        ''', (report_date,))

        reports = cursor.fetchall()

        if not reports:
            return

        total_sales = 0
        total_tips = 0
        total_guests = 0
        total_transactions = 0
        am_sales = 0
        pm_sales = 0
        tip_percentages = []

        for report in reports:
            total_sales += report['total_net_sales']
            total_tips += report['total_tips']
            total_guests += report['total_guests']
            total_transactions += report['transaction_count']
            tip_percentages.append(report['tip_percentage'])

            if report['shift'] == 'AM':
                am_sales += report['total_net_sales']
            else:
                pm_sales += report['total_net_sales']

        avg_tip = sum(tip_percentages) / len(tip_percentages) if tip_percentages else 0

        # Get day of week name
        date_obj = datetime.strptime(report_date, '%Y-%m-%d')
        day_name = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'][date_obj.weekday()]

        cursor.execute('''
            INSERT OR REPLACE INTO daily_aggregates (
                report_date, day_of_week, total_sales, total_tips,
                total_guests, total_transactions, avg_tip_percentage,
                am_sales, pm_sales, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            report_date, day_name, total_sales, total_tips,
            total_guests, total_transactions, avg_tip,
            am_sales, pm_sales, datetime.now().isoformat()
        ))

        self.conn.commit()

    def _update_weekly_patterns(self):
        """Update weekly pattern averages"""
        cursor = self.conn.cursor()

        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        shifts = ['AM', 'PM']

        for day in days:
            for shift in shifts:
                cursor.execute('''
                    SELECT 
                        AVG(total_net_sales) as avg_sales,
                        AVG(total_tips) as avg_tips,
                        AVG(total_guests) as avg_guests,
                        AVG(transaction_count) as avg_transactions,
                        AVG(tip_percentage) as avg_tip_percent,
                        COUNT(*) as sample_count
                    FROM sales_reports s
                    JOIN daily_aggregates d ON s.report_date = d.report_date
                    WHERE d.day_of_week = ? AND s.shift = ?
                ''', (day, shift))

                result = cursor.fetchone()

                if result and result['sample_count'] > 0:
                    cursor.execute('''
                        INSERT OR REPLACE INTO weekly_patterns (
                            day_of_week, shift, avg_sales, avg_tips,
                            avg_guests, avg_transactions, avg_tip_percentage,
                            sample_count, last_updated
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        day, shift,
                        result['avg_sales'] or 0,
                        result['avg_tips'] or 0,
                        result['avg_guests'] or 0,
                        result['avg_transactions'] or 0,
                        result['avg_tip_percent'] or 0,
                        result['sample_count'],
                        datetime.now().isoformat()
                    ))

        self.conn.commit()

    def get_all_reports(self, limit=500):
        """Get all reports with optional limit"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM sales_reports 
            ORDER BY report_date DESC, shift DESC 
            LIMIT ?
        ''', (limit,))
        return cursor.fetchall()

    def get_reports_by_date_range(self, start_date, end_date):
        """Get reports within date range"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM sales_reports 
            WHERE report_date BETWEEN ? AND ?
            ORDER BY report_date DESC
        ''', (start_date, end_date))
        return cursor.fetchall()

    def get_reports_by_server(self, server_name, limit=100):
        """Get reports for specific server"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM sales_reports 
            WHERE server_name = ? 
            ORDER BY report_date DESC LIMIT ?
        ''', (server_name, limit))
        return cursor.fetchall()

    def get_training_data(self, min_samples=10):
        """Get all training data for model training"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT features, target_sales, target_tips 
            FROM training_data 
            WHERE target_sales > 0
            ORDER BY training_date DESC
        ''')
        return cursor.fetchall()

    def get_weekly_pattern(self, day_of_week, shift):
        """Get weekly pattern for specific day and shift"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM weekly_patterns 
            WHERE day_of_week = ? AND shift = ?
        ''', (day_of_week, shift))
        return cursor.fetchone()

    def get_daily_aggregates(self, days=30):
        """Get daily aggregates for last N days"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM daily_aggregates 
            ORDER BY report_date DESC LIMIT ?
        ''', (days,))
        return cursor.fetchall()

    def get_statistics(self):
        """Get comprehensive database statistics"""
        cursor = self.conn.cursor()

        # Total reports
        cursor.execute("SELECT COUNT(*) FROM sales_reports")
        total_reports = cursor.fetchone()[0]

        # Total servers
        cursor.execute("SELECT COUNT(DISTINCT server_name) FROM sales_reports")
        total_servers = cursor.fetchone()[0]

        # Average sales
        cursor.execute("SELECT AVG(total_net_sales) FROM sales_reports WHERE total_net_sales > 0")
        avg_sales = cursor.fetchone()[0] or 0

        # Total sales all time
        cursor.execute("SELECT SUM(total_net_sales) FROM sales_reports")
        total_sales = cursor.fetchone()[0] or 0

        # Total tips all time
        cursor.execute("SELECT SUM(total_tips) FROM sales_reports")
        total_tips = cursor.fetchone()[0] or 0

        # Average tip percentage
        cursor.execute("SELECT AVG(tip_percentage) FROM sales_reports WHERE tip_percentage > 0")
        avg_tip = cursor.fetchone()[0] or 0

        # Training samples
        cursor.execute("SELECT COUNT(*) FROM training_data WHERE target_sales > 0")
        training_samples = cursor.fetchone()[0]

        # Date range
        cursor.execute("SELECT MIN(report_date), MAX(report_date) FROM sales_reports")
        date_range = cursor.fetchone()

        # Reports by shift
        cursor.execute("SELECT shift, COUNT(*) FROM sales_reports GROUP BY shift")
        shift_counts = dict(cursor.fetchall())

        return {
            'total_reports': total_reports,
            'total_servers': total_servers,
            'avg_sales': avg_sales,
            'total_sales': total_sales,
            'total_tips': total_tips,
            'avg_tip': avg_tip,
            'training_samples': training_samples,
            'earliest_date': date_range[0] if date_range[0] else 'N/A',
            'latest_date': date_range[1] if date_range[1] else 'N/A',
            'am_reports': shift_counts.get('AM', 0),
            'pm_reports': shift_counts.get('PM', 0)
        }

    def get_future_prediction(self, day_of_week, shift):
        """Get prediction for future shift based on historical data"""
        pattern = self.get_weekly_pattern(day_of_week, shift)

        if pattern:
            return {
                'predicted_sales': pattern['avg_sales'],
                'predicted_tips': pattern['avg_tips'],
                'predicted_guests': pattern['avg_guests'],
                'predicted_transactions': pattern['avg_transactions'],
                'tip_percentage': pattern['avg_tip_percentage'],
                'confidence': min(pattern['sample_count'] / 20, 1.0),  # 20 samples = 100% confidence
                'sample_count': pattern['sample_count']
            }
        else:
            # Default estimates if no historical data
            base_sales = 750 if shift == 'AM' else 862
            return {
                'predicted_sales': base_sales,
                'predicted_tips': base_sales * 0.185,
                'predicted_guests': 20,
                'predicted_transactions': 15,
                'tip_percentage': 18.5,
                'confidence': 0.3,
                'sample_count': 0
            }

    def save_model_performance(self, model_type, r2_score, mae, rmse, training_samples, notes=""):
        """Save model performance metrics"""
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO model_performance (
                training_date, model_type, r2_score, mae, rmse, training_samples, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            datetime.now().isoformat(),
            model_type, r2_score, mae, rmse, training_samples, notes
        ))
        self.conn.commit()

    def get_model_performance(self, limit=10):
        """Get recent model performance metrics"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM model_performance 
            ORDER BY training_date DESC LIMIT ?
        ''', (limit,))
        return cursor.fetchall()

    def export_to_csv(self, filename=None, table='sales_reports'):
        """Export data to CSV"""
        cursor = self.conn.cursor()
        cursor.execute(f"SELECT * FROM {table} ORDER BY report_date DESC")
        rows = cursor.fetchall()

        if not rows:
            return None

        columns = [description[0] for description in cursor.description]
        df = pd.DataFrame(rows, columns=columns)

        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = os.path.join(EXPORTS_DIR, f'{table}_{timestamp}.csv')

        df.to_csv(filename, index=False)
        return filename

    def export_training_data(self, filename=None):
        """Export training data specifically for ML"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT s.report_date, s.shift, s.server_name,
                   s.food_sales, s.beer_sales, s.liquor_sales,
                   s.wine_btb_sales, s.wine_btg_sales,
                   s.transaction_count, s.total_guests,
                   s.weather_temp, s.weather_condition,
                   s.total_net_sales as actual_sales,
                   s.total_tips as actual_tips
            FROM sales_reports s
            WHERE s.actual_sales > 0
            ORDER BY s.report_date
        ''')

        rows = cursor.fetchall()

        if not rows:
            return None

        columns = [description[0] for description in cursor.description]
        df = pd.DataFrame(rows, columns=columns)

        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = os.path.join(EXPORTS_DIR, f'training_data_{timestamp}.csv')

        df.to_csv(filename, index=False)
        return filename

    def delete_report(self, report_id):
        """Delete a report by ID"""
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM sales_reports WHERE id = ?", (report_id,))
        cursor.execute("DELETE FROM training_data WHERE report_id = ?", (report_id,))
        self.conn.commit()
        return cursor.rowcount > 0

    def get_column_names(self, table='sales_reports'):
        """Get column names for a table"""
        cursor = self.conn.cursor()
        cursor.execute(f"PRAGMA table_info({table})")
        return [row[1] for row in cursor.fetchall()]

    def close(self):
        """Close database connection"""
        self.conn.close()