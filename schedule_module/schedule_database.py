"""
Schedule Database - Stores employee data and generated schedules
"""

import sqlite3
import json
import os
from datetime import datetime
from config import DATA_DIR


class ScheduleDatabase:
    """Database for schedule module"""

    def __init__(self):
        os.makedirs(DATA_DIR, exist_ok=True)
        self.db_path = os.path.join(DATA_DIR, 'schedule.db')
        self.conn = sqlite3.connect(self.db_path)
        self.init_tables()
        print("✅ Schedule Database initialized")

    def init_tables(self):
        """Initialize schedule database tables"""
        cursor = self.conn.cursor()

        # Employees table with role field
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                employment_type TEXT NOT NULL,
                role TEXT NOT NULL,
                weekly_hours_target REAL,
                hours_worked_this_week REAL,
                shift_preferences TEXT,
                unavailable_days TEXT,
                unavailable_dates TEXT,
                max_hours_per_day REAL,
                min_hours_per_day REAL,
                preferred_shifts_per_week INTEGER,
                overtime_allowed INTEGER,
                notes TEXT,
                hourly_rate REAL,
                certifications TEXT,
                hire_date TEXT,
                created_at TEXT,
                updated_at TEXT
            )
        ''')

        # Schedules table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS schedules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                week_start_date TEXT NOT NULL,
                week_end_date TEXT NOT NULL,
                schedule_data TEXT,
                created_at TEXT,
                is_active INTEGER DEFAULT 1
            )
        ''')

        # Shift templates table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS shift_templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                start_time TEXT,
                end_time TEXT,
                hours REAL,
                min_employees INTEGER,
                max_employees INTEGER,
                required_roles TEXT
            )
        ''')

        # Insert default shift templates if none exist
        cursor.execute("SELECT COUNT(*) FROM shift_templates")
        if cursor.fetchone()[0] == 0:
            default_shifts = [
                ('Morning Shift', '06:00', '14:00', 8, 2, 5, json.dumps(['Server', 'Bartender', 'Kitchen Worker'])),
                ('Afternoon Shift', '14:00', '22:00', 8, 2, 5, json.dumps(['Server', 'Bartender', 'Kitchen Worker'])),
                ('Night Shift', '22:00', '06:00', 8, 1, 3, json.dumps(['Server', 'Bartender', 'Kitchen Worker'])),
                ('Lunch Rush', '11:00', '15:00', 4, 1, 3, json.dumps(['Server', 'Host'])),
                ('Dinner Rush', '17:00', '21:00', 4, 1, 3, json.dumps(['Server', 'Bartender', 'Host'])),
            ]
            cursor.executemany('''
                INSERT INTO shift_templates (name, start_time, end_time, hours, min_employees, max_employees, required_roles)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', default_shifts)

        self.conn.commit()

    def save_employees(self, employees):
        """Save employees to database"""
        cursor = self.conn.cursor()

        # Clear existing
        cursor.execute("DELETE FROM employees")

        for emp_id, emp in employees.items():
            cursor.execute('''
                INSERT INTO employees (
                    id, name, employment_type, role, weekly_hours_target,
                    hours_worked_this_week, shift_preferences, unavailable_days,
                    unavailable_dates, max_hours_per_day, min_hours_per_day,
                    preferred_shifts_per_week, overtime_allowed, notes,
                    hourly_rate, certifications, hire_date,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                emp.id, emp.name, emp.employment_type, emp.role, emp.weekly_hours_target,
                emp.hours_worked_this_week, json.dumps(emp.shift_preferences),
                json.dumps(emp.unavailable_days),
                json.dumps([d.isoformat() for d in emp.unavailable_dates]),
                emp.max_hours_per_day, emp.min_hours_per_day,
                emp.preferred_shifts_per_week, 1 if emp.overtime_allowed else 0,
                emp.notes, emp.hourly_rate, json.dumps(emp.certifications),
                emp.hire_date, datetime.now().isoformat(), datetime.now().isoformat()
            ))

        self.conn.commit()
        print(f"✅ Saved {len(employees)} employees to database")

    def load_employees(self):
        """Load employees from database"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM employees ORDER BY id")
        rows = cursor.fetchall()

        employees = {}
        for row in rows:
            from .employee_data import Employee

            emp = Employee(row[1], row[2], row[3], row[4], row[5])
            emp.id = row[0]
            emp.hours_worked_this_week = row[6] or 0
            emp.shift_preferences = json.loads(row[7]) if row[7] else []
            emp.unavailable_days = json.loads(row[8]) if row[8] else []
            emp.unavailable_dates = [datetime.fromisoformat(d) for d in json.loads(row[9])] if row[9] else []
            emp.max_hours_per_day = row[10] or (8 if emp.employment_type == "Full Time" else 6)
            emp.min_hours_per_day = row[11] or (4 if emp.employment_type == "Full Time" else 3)
            emp.preferred_shifts_per_week = row[12] or (5 if emp.employment_type == "Full Time" else 3)
            emp.overtime_allowed = bool(row[13])
            emp.notes = row[14] or ""
            emp.hourly_rate = row[15] or 15.00
            emp.certifications = json.loads(row[16]) if row[16] else []
            emp.hire_date = row[17] or datetime.now().isoformat()

            employees[emp.id] = emp

        print(f"✅ Loaded {len(employees)} employees from database")
        return employees

    def save_schedule(self, week_start, week_end, schedule_data):
        """Save generated schedule"""
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO schedules (week_start_date, week_end_date, schedule_data, created_at, is_active)
            VALUES (?, ?, ?, ?, 1)
        ''', (week_start, week_end, json.dumps(schedule_data), datetime.now().isoformat()))
        self.conn.commit()
        return cursor.lastrowid

    def get_active_schedule(self):
        """Get currently active schedule"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM schedules WHERE is_active = 1 ORDER BY created_at DESC LIMIT 1
        ''')
        row = cursor.fetchone()
        if row:
            return {
                'id': row[0],
                'week_start': row[1],
                'week_end': row[2],
                'data': json.loads(row[3]),
                'created_at': row[4]
            }
        return None

    def get_shift_templates(self):
        """Get available shift templates"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM shift_templates")
        rows = cursor.fetchall()
        return [
            {
                'id': row[0],
                'name': row[1],
                'start_time': row[2],
                'end_time': row[3],
                'hours': row[4],
                'min_employees': row[5],
                'max_employees': row[6],
                'required_roles': json.loads(row[7]) if row[7] else []
            }
            for row in rows
        ]

    def close(self):
        """Close database connection"""
        self.conn.close()