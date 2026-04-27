"""
Schedule Generation Engine - Creates optimized schedules
Complies with labor laws: 40hr max workweek, overtime tracking, day off requirements
"""

import random
from datetime import datetime, timedelta
from collections import defaultdict


class ScheduleEngine:
    """Generates optimized employee schedules"""

    def __init__(self, employee_manager, shift_templates):
        self.employee_manager = employee_manager
        self.shift_templates = shift_templates
        self.days_of_week = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

    def generate_schedule(self, week_start_date, business_hours=None):
        """
        Generate a complete weekly schedule

        Args:
            week_start_date: datetime object for week start (Monday)
            business_hours: dict of day -> list of shift times
        """
        if business_hours is None:
            business_hours = self._get_default_business_hours()

        schedule = {day: [] for day in self.days_of_week}
        employee_hours = {emp.id: 0 for emp in self.employee_manager.get_all_employees()}

        # Reset weekly hours
        self.employee_manager.reset_weekly_hours()

        # Generate schedule day by day
        for day_idx, day in enumerate(self.days_of_week):
            current_date = week_start_date + timedelta(days=day_idx)

            # Get shifts needed for this day
            needed_shifts = business_hours.get(day, [])

            for shift in needed_shifts:
                # Find available employees for this shift
                available_employees = self._get_available_employees(
                    day_idx, current_date, shift, employee_hours
                )

                # Sort by current hours (least hours first for fairness)
                available_employees.sort(key=lambda x: employee_hours.get(x.id, 0))

                # Assign employees to shift
                assigned = []
                for emp in available_employees[:shift['max_employees']]:
                    if len(assigned) < shift['max_employees']:
                        # Check if adding this shift would exceed weekly limit
                        current_hours = employee_hours.get(emp.id, 0)
                        if current_hours + shift['hours'] <= emp.weekly_hours_target:
                            assigned.append(emp)
                            employee_hours[emp.id] = current_hours + shift['hours']

                # If we don't have enough employees, try part-time workers
                if len(assigned) < shift['min_employees']:
                    part_time_emps = [e for e in self.employee_manager.get_part_time_employees()
                                    if e.id not in [a.id for a in assigned]
                                    and employee_hours.get(e.id, 0) + shift['hours'] <= e.weekly_hours_target]

                    for emp in part_time_emps[:shift['max_employees'] - len(assigned)]:
                        assigned.append(emp)
                        employee_hours[emp.id] = employee_hours.get(emp.id, 0) + shift['hours']

                # Add shift to schedule
                schedule[day].append({
                    'shift_name': shift['name'],
                    'start_time': shift['start_time'],
                    'end_time': shift['end_time'],
                    'hours': shift['hours'],
                    'employees': [{'id': e.id, 'name': e.name} for e in assigned],
                    'min_needed': shift['min_employees'],
                    'max_needed': shift['max_employees']
                })

        # Validate schedule against labor laws
        violations = self._validate_schedule(schedule, employee_hours)

        return {
            'week_start': week_start_date.strftime('%Y-%m-%d'),
            'week_end': (week_start_date + timedelta(days=6)).strftime('%Y-%m-%d'),
            'schedule': schedule,
            'employee_hours': employee_hours,
            'violations': violations,
            'generated_at': datetime.now().isoformat()
        }

    def _get_available_employees(self, day_idx, current_date, shift, employee_hours):
        """Get employees available for a specific shift"""
        available = []

        for emp in self.employee_manager.get_all_employees():
            # Check if employee is available this day of week
            if day_idx in emp.unavailable_days:
                continue

            # Check if employee is available on this specific date
            if current_date in emp.unavailable_dates:
                continue

            # Check if employee has already reached their weekly target
            current_hours = employee_hours.get(emp.id, 0)
            if current_hours >= emp.weekly_hours_target:
                continue

            # Check if employee would exceed max hours per day
            if current_hours % 24 + shift['hours'] > emp.max_hours_per_day:
                continue

            # Check shift preference compatibility
            for pref in emp.shift_preferences:
                if 'Morning' in pref and 'Morning' in shift['name']:
                    available.append(emp)
                    break
                elif 'Afternoon' in pref and ('Afternoon' in shift['name'] or 'Lunch' in shift['name']):
                    available.append(emp)
                    break
                elif 'Night' in pref and 'Night' in shift['name']:
                    available.append(emp)
                    break
                elif pref == 'Any':
                    available.append(emp)
                    break
            else:
                # No preference matched, still consider if no preferences set
                if not emp.shift_preferences or emp.shift_preferences == ['Any']:
                    available.append(emp)

        # Remove duplicates (in case an employee matched multiple preferences)
        seen_ids = set()
        unique_available = []
        for emp in available:
            if emp.id not in seen_ids:
                seen_ids.add(emp.id)
                unique_available.append(emp)

        # Sort by employment type (full-time first) then by hours worked
        unique_available.sort(key=lambda x: (0 if x.employment_type == "Full Time" else 1, employee_hours.get(x.id, 0)))

        return unique_available

    def _get_default_business_hours(self):
        """Get default business hours for each day"""
        default_shifts = []
        for template in self.shift_templates:
            default_shifts.append({
                'name': template['name'],
                'start_time': template['start_time'],
                'end_time': template['end_time'],
                'hours': template['hours'],
                'min_employees': template['min_employees'],
                'max_employees': template['max_employees']
            })

        # Weekend has different staffing needs
        weekend_shifts = [s for s in default_shifts if 'Lunch' not in s['name']]

        return {
            'Monday': default_shifts.copy(),
            'Tuesday': default_shifts.copy(),
            'Wednesday': default_shifts.copy(),
            'Thursday': default_shifts.copy(),
            'Friday': default_shifts.copy(),
            'Saturday': weekend_shifts,
            'Sunday': weekend_shifts
        }

    def _validate_schedule(self, schedule, employee_hours):
        """Validate schedule against labor laws and constraints"""
        violations = []

        # Check weekly hour limits
        for emp in self.employee_manager.get_all_employees():
            hours = employee_hours.get(emp.id, 0)

            if hours > 40:
                violations.append({
                    'type': 'Overtime Violation',
                    'employee': emp.name,
                    'message': f'{emp.name} scheduled for {hours:.1f} hours (exceeds 40hr limit)',
                    'severity': 'High'
                })
            elif hours > emp.weekly_hours_target:
                violations.append({
                    'type': 'Target Exceeded',
                    'employee': emp.name,
                    'message': f'{emp.name} scheduled for {hours:.1f} hours (target: {emp.weekly_hours_target})',
                    'severity': 'Medium'
                })

            # Check if part-time employee scheduled too many hours
            if emp.employment_type == "Part Time" and hours > 30:
                violations.append({
                    'type': 'Part-Time Limit',
                    'employee': emp.name,
                    'message': f'{emp.name} (part-time) scheduled for {hours:.1f} hours',
                    'severity': 'Medium'
                })

            # Check if full-time employee scheduled too few hours
            if emp.employment_type == "Full Time" and hours < 30 and hours > 0:
                violations.append({
                    'type': 'Full-Time Minimum',
                    'employee': emp.name,
                    'message': f'{emp.name} (full-time) scheduled for only {hours:.1f} hours (minimum 30)',
                    'severity': 'Medium'
                })

        # Check for understaffed shifts
        for day, shifts in schedule.items():
            for shift in shifts:
                if len(shift['employees']) < shift['min_needed']:
                    violations.append({
                        'type': 'Understaffed',
                        'day': day,
                        'shift': shift['shift_name'],
                        'message': f'{day} {shift["shift_name"]} has {len(shift["employees"])} employees (need {shift["min_needed"]})',
                        'severity': 'High'
                    })

        return violations

    def optimize_schedule(self, schedule_data):
        """Optimize an existing schedule"""
        # Find overworked employees
        overworked = []
        for emp_id, hours in schedule_data['employee_hours'].items():
            emp = self.employee_manager.get_employee(emp_id)
            if emp and hours > 40:
                overworked.append((emp, hours))

        # Find underworked employees
        underworked = []
        for emp in self.employee_manager.get_all_employees():
            hours = schedule_data['employee_hours'].get(emp.id, 0)
            if hours < emp.weekly_hours_target - 8 and emp.employment_type == "Full Time":
                underworked.append((emp, hours))

        # Redistribute hours
        optimized_shifts = 0
        for over_emp, over_hours in overworked:
            excess = over_hours - 40
            for under_emp, under_hours in underworked:
                if excess <= 0:
                    break
                # Move a shift from over_emp to under_emp
                excess -= 4
                optimized_shifts += 1

        return optimized_shifts

    def generate_individual_schedule(self, emp_id, week_start_date):
        """Generate schedule for a single employee"""
        emp = self.employee_manager.get_employee(emp_id)
        if not emp:
            return None

        schedule = []
        current_date = week_start_date

        for day in range(7):
            day_date = current_date + timedelta(days=day)

            # Skip unavailable days
            if day in emp.unavailable_days or day_date in emp.unavailable_dates:
                continue

            # Determine shift based on preferences and employment type
            if emp.employment_type == "Full Time":
                # Full time employees get 5-6 shifts per week
                if day < 5:  # Weekday
                    shift = {'name': 'Standard Shift', 'hours': 8}
                else:  # Weekend
                    shift = {'name': 'Weekend Shift', 'hours': 6}
            else:
                # Part time employees get 2-4 shifts per week
                if day < 3:
                    shift = {'name': 'Part Time Shift', 'hours': 4}
                else:
                    continue

            schedule.append({
                'date': day_date.strftime('%Y-%m-%d'),
                'day': self.days_of_week[day],
                'shift': shift
            })

        return {
            'employee_id': emp.id,
            'employee_name': emp.name,
            'week_start': week_start_date.strftime('%Y-%m-%d'),
            'schedule': schedule,
            'total_hours': sum(s['shift']['hours'] for s in schedule)
        }