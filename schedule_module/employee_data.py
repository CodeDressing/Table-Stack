"""
Employee Data Management for Schedule Module
Handles up to 50 employees with role-based positions
"""

import json
from datetime import datetime, timedelta
from enum import Enum


class EmploymentType(Enum):
    FULL_TIME = "Full Time"
    PART_TIME = "Part Time"


class EmployeeRole(Enum):
    """Employee position roles"""
    BARTENDER = "Bartender"
    SERVER = "Server"
    BUSSER = "Busser"
    HOST = "Host"
    KITCHEN = "Kitchen Worker"
    DISHWASHER = "Dishwasher"
    MANAGER = "Manager"


class ShiftPreference(Enum):
    MORNING = "Morning (6am-2pm)"
    AFTERNOON = "Afternoon (2pm-10pm)"
    NIGHT = "Night (10pm-6am)"
    ANY = "Any"
    MORNING_AFTERNOON = "Morning + Afternoon"
    MORNING_NIGHT = "Morning + Night"
    AFTERNOON_NIGHT = "Afternoon + Night"
    ALL = "All Shifts"


class Employee:
    """Individual employee data structure with role support"""

    def __init__(self, emp_id, name, employment_type, role, weekly_hours_target=40):
        self.id = emp_id
        self.name = name
        self.employment_type = employment_type  # "Full Time" or "Part Time"
        self.role = role  # EmployeeRole value
        self.weekly_hours_target = weekly_hours_target
        self.hours_worked_this_week = 0
        self.shift_preferences = []  # List of preferences (multiple allowed)
        self.unavailable_days = []  # List of weekday numbers (0=Monday)
        self.unavailable_dates = []  # List of specific dates
        self.max_hours_per_day = 8 if employment_type == "Full Time" else 6
        self.min_hours_per_day = 4 if employment_type == "Full Time" else 3
        self.preferred_shifts_per_week = 5 if employment_type == "Full Time" else 3
        self.overtime_allowed = False
        self.notes = ""
        self.hourly_rate = 15.00  # Default hourly rate
        self.certifications = []  # e.g., ['Bartending License', 'Food Handler Card']
        self.hire_date = datetime.now().isoformat()

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'employment_type': self.employment_type,
            'role': self.role,
            'weekly_hours_target': self.weekly_hours_target,
            'hours_worked_this_week': self.hours_worked_this_week,
            'shift_preferences': self.shift_preferences,
            'unavailable_days': self.unavailable_days,
            'unavailable_dates': [d.isoformat() for d in self.unavailable_dates],
            'max_hours_per_day': self.max_hours_per_day,
            'min_hours_per_day': self.min_hours_per_day,
            'preferred_shifts_per_week': self.preferred_shifts_per_week,
            'overtime_allowed': self.overtime_allowed,
            'notes': self.notes,
            'hourly_rate': self.hourly_rate,
            'certifications': self.certifications,
            'hire_date': self.hire_date
        }

    @classmethod
    def from_dict(cls, data):
        emp = cls(data['id'], data['name'], data['employment_type'], data['role'], data['weekly_hours_target'])
        emp.hours_worked_this_week = data.get('hours_worked_this_week', 0)
        emp.shift_preferences = data.get('shift_preferences', [])
        emp.unavailable_days = data.get('unavailable_days', [])
        emp.unavailable_dates = [datetime.fromisoformat(d) for d in data.get('unavailable_dates', [])]
        emp.max_hours_per_day = data.get('max_hours_per_day', 8 if emp.employment_type == "Full Time" else 6)
        emp.min_hours_per_day = data.get('min_hours_per_day', 4 if emp.employment_type == "Full Time" else 3)
        emp.preferred_shifts_per_week = data.get('preferred_shifts_per_week', 5 if emp.employment_type == "Full Time" else 3)
        emp.overtime_allowed = data.get('overtime_allowed', False)
        emp.notes = data.get('notes', '')
        emp.hourly_rate = data.get('hourly_rate', 15.00)
        emp.certifications = data.get('certifications', [])
        emp.hire_date = data.get('hire_date', datetime.now().isoformat())
        return emp


class EmployeeManager:
    """Manages all employees (up to 50) with role support"""

    def __init__(self, db_connection):
        self.db = db_connection
        self.employees = {}
        self.load_employees()

    def add_employee(self, name, employment_type, role, weekly_hours_target=40):
        """Add a new employee with role"""
        emp_id = max(self.employees.keys()) + 1 if self.employees else 1
        emp = Employee(emp_id, name, employment_type, role, weekly_hours_target)
        self.employees[emp_id] = emp
        self.save_employees()
        return emp_id

    def remove_employee(self, emp_id):
        """Remove an employee"""
        if emp_id in self.employees:
            del self.employees[emp_id]
            self.save_employees()
            return True
        return False

    def get_employee(self, emp_id):
        """Get employee by ID"""
        return self.employees.get(emp_id)

    def get_all_employees(self):
        """Get all employees"""
        return list(self.employees.values())

    def get_employees_by_role(self, role):
        """Get employees by role"""
        return [e for e in self.employees.values() if e.role == role]

    def get_full_time_employees(self):
        """Get only full-time employees"""
        return [e for e in self.employees.values() if e.employment_type == "Full Time"]

    def get_part_time_employees(self):
        """Get only part-time employees"""
        return [e for e in self.employees.values() if e.employment_type == "Part Time"]

    def get_role_counts(self):
        """Get count of employees by role"""
        counts = {}
        for role in EmployeeRole:
            counts[role.value] = len(self.get_employees_by_role(role.value))
        return counts

    def update_employee(self, emp_id, updates):
        """Update employee information"""
        emp = self.get_employee(emp_id)
        if emp:
            for key, value in updates.items():
                if hasattr(emp, key):
                    setattr(emp, key, value)
            self.save_employees()
            return True
        return False

    def reset_weekly_hours(self):
        """Reset hours worked for all employees (weekly reset)"""
        for emp in self.employees.values():
            emp.hours_worked_this_week = 0
        self.save_employees()

    def save_employees(self):
        """Save employees to database"""
        self.db.save_employees(self.employees)
        print(f"✅ Saved {len(self.employees)} employees to database")

    def load_employees(self):
        """Load employees from database"""
        loaded = self.db.load_employees()
        if loaded:
            self.employees = loaded
            print(f"✅ Loaded {len(self.employees)} employees from database")

    def get_stats(self):
        """Get employee statistics"""
        full_time = len(self.get_full_time_employees())
        part_time = len(self.get_part_time_employees())
        total_hours_capacity = sum(e.weekly_hours_target for e in self.employees.values())
        role_counts = self.get_role_counts()

        return {
            'total': len(self.employees),
            'full_time': full_time,
            'part_time': part_time,
            'total_hours_capacity': total_hours_capacity,
            'max_capacity': 50,
            'role_counts': role_counts
        }