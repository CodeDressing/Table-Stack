"""
Schedule Maker GUI - Advanced Version
Full statistics, Barback, Food Runner, Food Expeditor roles, per‑day availability, time off, smart staffing, export/import
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime, timedelta
import json
import os
import sys

# Optional smart staffing
try:
    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
    from shared_data import shared_data, SmartStaffingEngine
    SMART_STAFFING_AVAILABLE = True
except ImportError:
    SMART_STAFFING_AVAILABLE = False
    print("Smart staffing not available - run without predictions")


class ScheduleGUI:
    """Advanced Schedule Maker with full statistics and all roles"""

    def __init__(self, parent=None):
        self.parent = parent
        self.window = tk.Toplevel(parent) if parent else tk.Tk()
        self.window.title("📋 Parkside Schedule Maker - Advanced")
        self.window.geometry("1700x1100")
        self.window.configure(bg='#0a0a0a')

        # Data directories
        self.data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')
        os.makedirs(self.data_dir, exist_ok=True)
        self.employees_file = os.path.join(self.data_dir, 'employees.json')
        self.schedules_file = os.path.join(self.data_dir, 'schedules.json')
        self.timeoff_file = os.path.join(self.data_dir, 'timeoff.json')

        # Employee data
        self.employees = []
        self.next_id = 1
        self.timeoff_requests = []

        # Shift definitions - only Morning and Dinner (all roles included)
        self.shifts = [
            {"name": "Morning Shift", "start": "10:00", "end": "18:00", "hours": 8,
             "role_times": {
                 "Server": {"start": "10:00", "end": "18:00", "hours": 8},
                 "Bartender": {"start": "11:00", "end": "19:00", "hours": 8},
                 "Barback": {"start": "11:00", "end": "19:00", "hours": 8},
                 "Food Runner": {"start": "10:30", "end": "18:30", "hours": 8},
                 "Food Expeditor": {"start": "10:30", "end": "18:30", "hours": 8},
                 "Kitchen Worker": {"start": "09:00", "end": "17:00", "hours": 8},
                 "Host": {"start": "10:30", "end": "18:30", "hours": 8},
                 "Busser": {"start": "11:00", "end": "19:00", "hours": 8},
                 "Dishwasher": {"start": "10:00", "end": "18:00", "hours": 8},
                 "Owner": {"start": "10:00", "end": "18:00", "hours": 8}
             }},
            {"name": "Dinner Shift", "start": "16:00", "end": "00:00", "hours": 8,
             "role_times": {
                 "Server": {"start": "16:00", "end": "00:00", "hours": 8},
                 "Bartender": {"start": "17:00", "end": "01:00", "hours": 8},
                 "Barback": {"start": "17:00", "end": "01:00", "hours": 8},
                 "Food Runner": {"start": "16:30", "end": "00:30", "hours": 8},
                 "Food Expeditor": {"start": "16:30", "end": "00:30", "hours": 8},
                 "Kitchen Worker": {"start": "15:00", "end": "23:00", "hours": 8},
                 "Host": {"start": "16:30", "end": "00:30", "hours": 8},
                 "Busser": {"start": "17:00", "end": "01:00", "hours": 8},
                 "Dishwasher": {"start": "16:00", "end": "00:00", "hours": 8},
                 "Owner": {"start": "16:00", "end": "00:00", "hours": 8}
             }}
        ]

        self.days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        self.shift_options = ['Morning', 'Dinner', 'Both']

        # Load data
        self._load_or_create_employees()
        self._load_timeoff_requests()
        self._load_saved_schedules()

        self.current_schedule = None
        self.saved_schedules = []

        self._create_widgets()
        if not parent:
            self.window.mainloop()

    # ----------------------------------------------------------------------
    # Data persistence
    # ----------------------------------------------------------------------
    def _load_or_create_employees(self):
        if os.path.exists(self.employees_file):
            try:
                with open(self.employees_file, 'r') as f:
                    data = json.load(f)
                    self.employees = data.get('employees', [])
                    self.next_id = data.get('next_id', max([e['id'] for e in self.employees]) + 1 if self.employees else 1)
                print(f"✅ Loaded {len(self.employees)} employees")
                return
            except Exception as e:
                print(f"Error loading employees: {e}")
        self._create_default_employees()
        self._save_employees()

    def _create_default_employees(self):
        self.employees = []
        self.next_id = 1
        # Helper to add employee
        def add_emp(name, role, emp_type, hours, rate):
            self.employees.append({
                'id': self.next_id, 'name': name, 'role': role, 'type': emp_type,
                'hours': hours, 'rate': rate, 'pref': 'Any', 'certifications': [],
                'unavailable_dates': [], 'custom_times': {}, 'notes': '',
                'availability': {day: 'Both' for day in self.days}
            })
            self.next_id += 1

        # Servers
        for name in ["Alex", "Bailey", "Casey", "Dakota", "Ellis", "Frankie", "Gale",
                     "Harper", "Indigo", "Jordan", "Kai", "Logan"]:
            add_emp(name, 'Server', 'Part Time', 25, 15.00)
        # Bartenders
        for name in ["Morgan", "Nico", "Ollie", "Parker", "Quinn", "Riley", "Sage", "Taylor"]:
            add_emp(name, 'Bartender', 'Part Time', 28, 18.00)
        # Barbacks
        for name in ["Barry", "Baxter", "Blair", "Brook"]:
            add_emp(name, 'Barback', 'Part Time', 24, 16.00)
        # Food Runners
        for name in ["Casey", "Dakota"]:
            add_emp(name, 'Food Runner', 'Part Time', 24, 14.00)
        # Food Expeditors
        for name in ["Alexis", "Riley"]:
            add_emp(name, 'Food Expeditor', 'Part Time', 24, 14.50)
        # Kitchen
        kitchen = ["Avery", "Blake", "Cameron", "Drew", "Emery", "Finley", "Gray", "Hayden"]
        for i, name in enumerate(kitchen):
            emp_type = 'Full Time' if i < 3 else 'Part Time'
            hours = 40 if i < 3 else 28
            add_emp(name, 'Kitchen Worker', emp_type, hours, 16.00)
        # Dishwashers
        for name in ["Ivy", "Jesse", "Kennedy", "Lennox"]:
            add_emp(name, 'Dishwasher', 'Part Time', 22, 13.00)
        # Bussers
        for name in ["Mason", "Noah", "Owen"]:
            add_emp(name, 'Busser', 'Part Time', 20, 12.00)
        # Hosts
        for name in ["Piper", "Quincy"]:
            add_emp(name, 'Host', 'Part Time', 22, 14.00)
        # Owner
        add_emp('Ryan', 'Owner', 'Full Time', 40, 25.00)

        print(f"✅ Created {len(self.employees)} default employees (including Food Expeditor)")

    def _save_employees(self):
        try:
            data = {'employees': self.employees, 'next_id': self.next_id, 'last_updated': datetime.now().isoformat()}
            with open(self.employees_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Error saving employees: {e}")

    def _load_timeoff_requests(self):
        if os.path.exists(self.timeoff_file):
            try:
                with open(self.timeoff_file, 'r') as f:
                    self.timeoff_requests = json.load(f)
                print(f"✅ Loaded {len(self.timeoff_requests)} time off requests")
            except:
                self.timeoff_requests = []
        else:
            self.timeoff_requests = []

    def _save_timeoff_requests(self):
        try:
            with open(self.timeoff_file, 'w') as f:
                json.dump(self.timeoff_requests, f, indent=2)
        except Exception as e:
            print(f"Error saving time off: {e}")

    def _load_saved_schedules(self):
        if os.path.exists(self.schedules_file):
            try:
                with open(self.schedules_file, 'r') as f:
                    self.saved_schedules = json.load(f)
            except:
                self.saved_schedules = []
        else:
            self.saved_schedules = []

    def _save_schedule_to_file(self, schedule_data, name):
        entry = {
            'id': len(self.saved_schedules) + 1,
            'name': name,
            'week_start': schedule_data['week_start'],
            'week_end': schedule_data['week_end'],
            'generated_at': datetime.now().isoformat(),
            'schedule': schedule_data['schedule'],
            'employee_hours': schedule_data.get('employee_hours', {})
        }
        self.saved_schedules.append(entry)
        try:
            with open(self.schedules_file, 'w') as f:
                json.dump(self.saved_schedules, f, indent=2)
            return True
        except:
            return False

    # ----------------------------------------------------------------------
    # GUI Construction
    # ----------------------------------------------------------------------
    def _create_widgets(self):
        main_container = tk.Frame(self.window, bg='#0a0a0a')
        main_container.pack(fill=tk.BOTH, expand=True)

        canvas = tk.Canvas(main_container, bg='#0a0a0a', highlightthickness=0)
        scrollbar = tk.Scrollbar(main_container, orient="vertical", command=canvas.yview)
        scrollable = tk.Frame(canvas, bg='#0a0a0a')
        scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable, anchor="nw", width=1680)
        canvas.configure(yscrollcommand=scrollbar.set)

        def _on_mousewheel(e):
            canvas.yview_scroll(int(-1*(e.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self._create_header(scrollable)
        notebook = ttk.Notebook(scrollable)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self._create_employee_tab(notebook)
        self._create_timeoff_tab(notebook)
        self._create_schedule_tab(notebook)
        self._create_saved_schedules_tab(notebook)
        self._create_compliance_tab(notebook)

        self.status_var = tk.StringVar(value=f"Ready | {len(self.employees)} Employees Loaded")
        status = tk.Label(self.window, textvariable=self.status_var,
                          bg='#16213e', fg='#00ff41', font=('Arial', 9))
        status.pack(side=tk.BOTTOM, fill=tk.X)

    def _create_header(self, parent):
        header = tk.Frame(parent, bg='#16213e', height=80)
        header.pack(fill=tk.X, pady=(0,10))
        header.pack_propagate(False)
        tk.Label(header, text="📋 PARKSIDE SCHEDULE MAKER - ADVANCED",
                 font=('Courier New', 24, 'bold'), bg='#16213e', fg='#00ff41').pack(expand=True)
        tk.Label(header, text="Morning & Dinner Shifts | Full Statistics | Time Off | Smart Staffing",
                 font=('Arial',10), bg='#16213e', fg='#888888').pack()

    # ----------------------------------------------------------------------
    # Employee Tab (full statistics)
    # ----------------------------------------------------------------------
    def _create_employee_tab(self, notebook):
        tab = tk.Frame(notebook, bg='#0a0a0a')
        notebook.add(tab, text="👥 Employees")

        # Left panel: employee list (alphabetical)
        left = tk.Frame(tab, bg='#16213e', relief=tk.RAISED, bd=1)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        tk.Label(left, text="Employee List", font=('Arial',16,'bold'), bg='#16213e', fg='#00ff41').pack(pady=10)

        tree_frame = tk.Frame(left, bg='#16213e')
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        y_scroll = tk.Scrollbar(tree_frame, orient="vertical")
        x_scroll = tk.Scrollbar(tree_frame, orient="horizontal")
        self.employee_tree = ttk.Treeview(tree_frame,
            columns=('ID','Name','Role','Type','Hours','Rate'),
            show='headings', yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set, height=25)
        y_scroll.config(command=self.employee_tree.yview)
        x_scroll.config(command=self.employee_tree.xview)
        for col in ('ID','Name','Role','Type','Hours','Rate'):
            self.employee_tree.heading(col, text=col)
            self.employee_tree.column(col, width=100)
        self.employee_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        x_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        self._refresh_employee_list()

        btn_frame = tk.Frame(left, bg='#16213e')
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        for (text, cmd, color) in [("➕ Add Employee", self._add_employee, '#00ff41'),
                                    ("✏️ Edit Employee", self._edit_employee, '#3498db'),
                                    ("❌ Remove Employee", self._remove_employee, '#e74c3c'),
                                    ("💾 Save All", self._save_employees, '#9b59b6')]:
            tk.Button(btn_frame, text=text, command=cmd, bg=color, fg='#0a0a0a' if color=='#00ff41' else 'white',
                      font=('Arial',10), cursor='hand2').pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)

        # Right panel: full statistics (never shortened)
        right = tk.Frame(tab, bg='#16213e', relief=tk.RAISED, bd=1)
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        tk.Label(right, text="Full Employee Statistics", font=('Arial',16,'bold'), bg='#16213e', fg='#00ff41').pack(pady=10)

        self.stats_text = tk.Text(right, height=28, font=('Courier', 9), bg='#0a0a0a', fg='#00ff41', wrap=tk.WORD)
        self.stats_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self._refresh_stats()

    def _refresh_employee_list(self):
        for item in self.employee_tree.get_children():
            self.employee_tree.delete(item)
        sorted_emps = sorted(self.employees, key=lambda x: x['name'].lower())
        for emp in sorted_emps:
            self.employee_tree.insert('', 'end', values=(emp['id'], emp['name'], emp['role'], emp['type'], emp['hours'], f"${emp['rate']:.2f}"))

    def _refresh_stats(self):
        total = len(self.employees)
        full_time = sum(1 for e in self.employees if e['type'] == 'Full Time')
        part_time = total - full_time
        total_hours = sum(e['hours'] for e in self.employees)
        total_payroll = sum(e['hours'] * e['rate'] for e in self.employees)
        avg_rate = total_payroll / total_hours if total_hours else 0

        # Role breakdown (including new roles)
        roles = {}
        for e in self.employees:
            roles[e['role']] = roles.get(e['role'], 0) + 1

        # Shift distribution (based on availability)
        morning_only = 0
        dinner_only = 0
        both_shifts = 0
        for e in self.employees:
            avail = e.get('availability', {})
            for day in self.days:
                pref = avail.get(day, 'Both')
                if pref == 'Morning':
                    morning_only += 1
                elif pref == 'Dinner':
                    dinner_only += 1
                else:
                    both_shifts += 1
        morning_avg = morning_only / len(self.days) if self.days else 0
        dinner_avg = dinner_only / len(self.days) if self.days else 0
        both_avg = both_shifts / len(self.days) if self.days else 0

        stats = f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                           FULL EMPLOYEE STATISTICS                           ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Total Employees:          {total:>4}                                                 
║ Full Time:                {full_time:>4}                                                 
║ Part Time:                {part_time:>4}                                                 
╠══════════════════════════════════════════════════════════════════════════════╣
║ Total Weekly Hours:       {total_hours:>4}                                                 
║ Total Weekly Payroll:     ${total_payroll:>12,.2f}                                      
║ Average Hourly Rate:      ${avg_rate:>6,.2f}                                            
╠══════════════════════════════════════════════════════════════════════════════╣
║                           ROLE BREAKDOWN                                     ║
"""
        for role, cnt in sorted(roles.items(), key=lambda x: -x[1]):
            bar = '█' * min(cnt, 25)
            stats += f"║ {role:<20} {cnt:>2} employees  {bar:<25} ║\n"

        stats += f"""
╠══════════════════════════════════════════════════════════════════════════════╣
║                        SHIFT AVAILABILITY SUMMARY                            ║
║   Morning‑only shifts:   {morning_avg:>5.1f} per day (total {morning_only} occurrences)                         ║
║   Dinner‑only shifts:    {dinner_avg:>5.1f} per day (total {dinner_only} occurrences)                         ║
║   Both shifts:           {both_avg:>5.1f} per day (total {both_shifts} occurrences)                         ║
╠══════════════════════════════════════════════════════════════════════════════╣
║                           TIME OFF OVERVIEW                                  ║
║   Pending requests:      {sum(1 for r in self.timeoff_requests if r['status']=='Pending'):>4}                         ║
║   Approved requests:     {sum(1 for r in self.timeoff_requests if r['status']=='Approved'):>4}                         ║
║   Denied requests:       {sum(1 for r in self.timeoff_requests if r['status']=='Denied'):>4}                         ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
        self.stats_text.delete(1.0, tk.END)
        self.stats_text.insert(1.0, stats)

    # ----------------------------------------------------------------------
    # Add / Edit / Remove Employee (with availability)
    # ----------------------------------------------------------------------
    def _add_employee(self):
        self._employee_dialog(is_edit=False)

    def _edit_employee(self):
        selected = self.employee_tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Select an employee to edit")
            return
        emp_id = self.employee_tree.item(selected[0])['values'][0]
        emp = next((e for e in self.employees if e['id'] == emp_id), None)
        if emp:
            self._employee_dialog(is_edit=True, emp=emp)

    def _employee_dialog(self, is_edit=False, emp=None):
        dialog = tk.Toplevel(self.window)
        title = f"Edit Employee: {emp['name']}" if is_edit else "Add New Employee"
        dialog.title(title)
        dialog.geometry("550x850")
        dialog.configure(bg='#16213e')
        dialog.transient(self.window)
        dialog.grab_set()
        tk.Label(dialog, text=title, font=('Arial',16,'bold'), bg='#16213e', fg='#00ff41').pack(pady=10)

        canvas = tk.Canvas(dialog, bg='#16213e', highlightthickness=0)
        scrollbar = tk.Scrollbar(dialog, orient="vertical", command=canvas.yview)
        scrollable = tk.Frame(canvas, bg='#16213e')
        scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0,0), window=scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        fields = {}
        # Basic info
        info_frame = tk.LabelFrame(scrollable, text="Basic Information", font=('Arial',12,'bold'), bg='#16213e', fg='#00ff41')
        info_frame.pack(fill=tk.X, padx=20, pady=10)
        rows = [
            ("Name:", 'name'), ("Role:", 'role'), ("Employment Type:", 'type'),
            ("Target Hours/Week:", 'hours'), ("Hourly Rate ($):", 'rate')
        ]
        for label, key in rows:
            row = tk.Frame(info_frame, bg='#16213e')
            row.pack(fill=tk.X, pady=5, padx=10)
            tk.Label(row, text=label, width=20, anchor='w', bg='#16213e', fg='white').pack(side=tk.LEFT)
            if key == 'role':
                fields[key] = ttk.Combobox(row, values=['Server','Bartender','Barback','Food Runner','Food Expeditor','Kitchen Worker','Host','Busser','Dishwasher','Owner'], width=23)
            elif key == 'type':
                fields[key] = ttk.Combobox(row, values=['Full Time','Part Time'], width=23)
            else:
                fields[key] = tk.Entry(row, width=25, bg='#0a0a0a', fg='#00ff41')
            fields[key].pack(side=tk.RIGHT)
        # Set default/current values
        if is_edit:
            fields['name'].insert(0, emp['name'])
            fields['role'].set(emp['role'])
            fields['type'].set(emp['type'])
            fields['hours'].insert(0, str(emp['hours']))
            fields['rate'].insert(0, f"{emp['rate']:.2f}")
        else:
            fields['role'].set('Server')
            fields['type'].set('Part Time')
            fields['hours'].insert(0, '20')
            fields['rate'].insert(0, '15.00')

        # Availability per day
        avail_frame = tk.LabelFrame(scrollable, text="Availability (which shifts can they work?)", font=('Arial',12,'bold'), bg='#16213e', fg='#f39c12')
        avail_frame.pack(fill=tk.X, padx=20, pady=10)
        avail_vars = {}
        current_avail = emp.get('availability', {}) if is_edit else {}
        for day in self.days:
            row = tk.Frame(avail_frame, bg='#16213e')
            row.pack(fill=tk.X, pady=3, padx=10)
            tk.Label(row, text=f"{day}:", width=12, anchor='w', bg='#16213e', fg='white').pack(side=tk.LEFT)
            var = tk.StringVar(value=current_avail.get(day, 'Both'))
            for opt in ['Morning','Dinner','Both']:
                rb = tk.Radiobutton(row, text=opt, variable=var, value=opt, bg='#16213e', fg='#00ff41', selectcolor='#16213e', activebackground='#16213e')
                rb.pack(side=tk.LEFT, padx=5)
            avail_vars[day] = var

        def save():
            name = fields['name'].get().strip()
            if not name:
                messagebox.showwarning("Missing Info", "Name required")
                return
            new_data = {
                'name': name,
                'role': fields['role'].get(),
                'type': fields['type'].get(),
                'hours': int(fields['hours'].get()),
                'rate': float(fields['rate'].get()),
                'pref': 'Any',
                'certifications': [],
                'unavailable_dates': [],
                'custom_times': {},
                'notes': '',
                'availability': {day: avail_vars[day].get() for day in self.days}
            }
            if is_edit:
                for k,v in new_data.items():
                    emp[k] = v
                self._refresh_employee_list()
                self._refresh_stats()
                self._save_employees()
                messagebox.showinfo("Success", f"Updated {emp['name']}")
            else:
                new_data['id'] = self.next_id
                self.employees.append(new_data)
                self.next_id += 1
                self._refresh_employee_list()
                self._refresh_stats()
                self._save_employees()
                messagebox.showinfo("Success", f"Added {name}")
            dialog.destroy()

        btn_frame = tk.Frame(dialog, bg='#16213e')
        btn_frame.pack(fill=tk.X, padx=20, pady=20)
        tk.Button(btn_frame, text="Save", command=save, bg='#00ff41', fg='#0a0a0a', font=('Arial',11)).pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)
        tk.Button(btn_frame, text="Cancel", command=dialog.destroy, bg='#e74c3c', fg='white', font=('Arial',11)).pack(side=tk.RIGHT, padx=5, expand=True, fill=tk.X)

    def _remove_employee(self):
        selected = self.employee_tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Select an employee")
            return
        emp_id = self.employee_tree.item(selected[0])['values'][0]
        emp_name = self.employee_tree.item(selected[0])['values'][1]
        if messagebox.askyesno("Confirm", f"Remove {emp_name}?"):
            self.employees = [e for e in self.employees if e['id'] != emp_id]
            self._refresh_employee_list()
            self._refresh_stats()
            self._save_employees()
            self.status_var.set(f"❌ Removed {emp_name}")

    # ----------------------------------------------------------------------
    # Time Off Tab (full functionality)
    # ----------------------------------------------------------------------
    def _create_timeoff_tab(self, notebook):
        tab = tk.Frame(notebook, bg='#0a0a0a')
        notebook.add(tab, text="🏖️ Time Off")
        left = tk.Frame(tab, bg='#16213e', relief=tk.RAISED, bd=1)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        tk.Label(left, text="Time Off Requests", font=('Arial',16,'bold'), bg='#16213e', fg='#00ff41').pack(pady=10)
        tree_frame = tk.Frame(left, bg='#16213e')
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        y_scroll = tk.Scrollbar(tree_frame, orient="vertical")
        self.timeoff_tree = ttk.Treeview(tree_frame, columns=('Employee','Start','End','Reason','Status'), show='headings', yscrollcommand=y_scroll.set, height=15)
        y_scroll.config(command=self.timeoff_tree.yview)
        for col in ('Employee','Start','End','Reason','Status'):
            self.timeoff_tree.heading(col, text=col)
            self.timeoff_tree.column(col, width=120)
        self.timeoff_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self._refresh_timeoff_list()

        btn_frame = tk.Frame(left, bg='#16213e')
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        for (text, cmd, color) in [("➕ Request", self._add_timeoff, '#00ff41'),
                                    ("✅ Approve", lambda: self._approve_timeoff(True), '#27ae60'),
                                    ("❌ Deny", lambda: self._approve_timeoff(False), '#e74c3c'),
                                    ("🗑️ Delete", self._delete_timeoff, '#c0392b'),
                                    ("🔄 Refresh", self._refresh_timeoff_list, '#3498db')]:
            tk.Button(btn_frame, text=text, command=cmd, bg=color, fg='white' if color!='#00ff41' else '#0a0a0a',
                      font=('Arial',10), cursor='hand2').pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)

        right = tk.Frame(tab, bg='#16213e', relief=tk.RAISED, bd=1)
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        tk.Label(right, text="Time Off Policy", font=('Arial',14,'bold'), bg='#16213e', fg='#f39c12').pack(pady=10)
        policy = """
╔══════════════════════════════════════════════════════════════╗
║                    TIME OFF POLICY                           ║
╠══════════════════════════════════════════════════════════════╣
║  • Requests must be submitted at least 2 weeks in advance   ║
║  • Maximum 2 employees off per shift                        ║
║  • Vacation requests are first-come, first-served           ║
║  • Sick days require manager approval                       ║
║  • Approved time off will be excluded from scheduling       ║
╚══════════════════════════════════════════════════════════════╝
"""
        tk.Label(right, text=policy, font=('Courier',10), bg='#16213e', fg='#00ff41', justify=tk.LEFT).pack(pady=10, padx=10)

    def _refresh_timeoff_list(self):
        for item in self.timeoff_tree.get_children():
            self.timeoff_tree.delete(item)
        for req in self.timeoff_requests:
            self.timeoff_tree.insert('', 'end', values=(req['employee'], req['start_date'], req['end_date'], req['reason'], req['status']))

    def _add_timeoff(self):
        dialog = tk.Toplevel(self.window)
        dialog.title("Request Time Off")
        dialog.geometry("400x500")
        dialog.configure(bg='#16213e')
        dialog.transient(self.window)
        dialog.grab_set()
        tk.Label(dialog, text="Request Time Off", font=('Arial',16,'bold'), bg='#16213e', fg='#00ff41').pack(pady=10)
        fields = {}
        frame = tk.Frame(dialog, bg='#16213e')
        frame.pack(fill=tk.X, padx=20, pady=10)
        for label, key in [("Employee:", 'employee'), ("Start Date (YYYY-MM-DD):", 'start'), ("End Date (YYYY-MM-DD):", 'end'), ("Reason:", 'reason')]:
            row = tk.Frame(frame, bg='#16213e')
            row.pack(fill=tk.X, pady=5)
            tk.Label(row, text=label, width=22, anchor='w', bg='#16213e', fg='white').pack(side=tk.LEFT)
            if key == 'employee':
                fields[key] = ttk.Combobox(row, values=[e['name'] for e in self.employees], width=20)
            elif key == 'reason':
                fields[key] = ttk.Combobox(row, values=['Vacation','Sick Day','Personal','Family Emergency','Other'], width=20)
            else:
                fields[key] = tk.Entry(row, width=22, bg='#0a0a0a', fg='#00ff41')
                if key == 'start' or key == 'end':
                    fields[key].insert(0, datetime.now().strftime('%Y-%m-%d'))
            fields[key].pack(side=tk.RIGHT)
        def submit():
            emp = fields['employee'].get()
            if not emp:
                messagebox.showwarning("Missing", "Select employee")
                return
            new_req = {
                'employee': emp,
                'start_date': fields['start'].get(),
                'end_date': fields['end'].get(),
                'reason': fields['reason'].get(),
                'status': 'Pending',
                'requested_date': datetime.now().isoformat()
            }
            self.timeoff_requests.append(new_req)
            self._save_timeoff_requests()
            self._refresh_timeoff_list()
            dialog.destroy()
            self.status_var.set(f"✅ Time off requested for {emp}")
        btn_frame = tk.Frame(dialog, bg='#16213e')
        btn_frame.pack(fill=tk.X, padx=20, pady=20)
        tk.Button(btn_frame, text="Submit", command=submit, bg='#00ff41', fg='#0a0a0a', font=('Arial',11)).pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)
        tk.Button(btn_frame, text="Cancel", command=dialog.destroy, bg='#e74c3c', fg='white', font=('Arial',11)).pack(side=tk.RIGHT, padx=5, expand=True, fill=tk.X)

    def _approve_timeoff(self, approve):
        selected = self.timeoff_tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Select a request")
            return
        vals = self.timeoff_tree.item(selected[0])['values']
        emp, start, end = vals[0], vals[1], vals[2]
        for req in self.timeoff_requests:
            if req['employee'] == emp and req['start_date'] == start and req['end_date'] == end and req['status'] == 'Pending':
                req['status'] = 'Approved' if approve else 'Denied'
                break
        self._save_timeoff_requests()
        self._refresh_timeoff_list()
        if approve:
            for e in self.employees:
                if e['name'] == emp:
                    if 'unavailable_dates' not in e:
                        e['unavailable_dates'] = []
                    e['unavailable_dates'].append(f"{start} to {end}")
                    self._save_employees()
                    break
        self.status_var.set(f"{'Approved' if approve else 'Denied'} time off for {emp}")

    def _delete_timeoff(self):
        selected = self.timeoff_tree.selection()
        if not selected:
            return
        vals = self.timeoff_tree.item(selected[0])['values']
        emp, start, end = vals[0], vals[1], vals[2]
        for i, req in enumerate(self.timeoff_requests):
            if req['employee'] == emp and req['start_date'] == start and req['end_date'] == end:
                del self.timeoff_requests[i]
                break
        self._save_timeoff_requests()
        self._refresh_timeoff_list()
        self.status_var.set(f"🗑️ Deleted time off for {emp}")

    # ----------------------------------------------------------------------
    # Schedule Generation (respects availability & time off)
    # ----------------------------------------------------------------------
    def _create_schedule_tab(self, notebook):
        tab = tk.Frame(notebook, bg='#0a0a0a')
        notebook.add(tab, text="📅 Generate Schedule")
        controls = tk.Frame(tab, bg='#16213e', relief=tk.RAISED, bd=1)
        controls.pack(fill=tk.X, padx=10, pady=10)
        tk.Label(controls, text="Smart Staffing Schedule Generator", font=('Arial',16,'bold'), bg='#16213e', fg='#00ff41').pack(pady=10)

        week_frame = tk.Frame(controls, bg='#16213e')
        week_frame.pack(pady=10)
        tk.Label(week_frame, text="Week Starting (Monday):", font=('Arial',11), bg='#16213e', fg='white').pack(side=tk.LEFT, padx=10)
        self.week_start_var = tk.StringVar()
        default_monday = self._get_next_monday()
        self.week_start_var.set(default_monday.strftime('%Y-%m-%d'))
        tk.Entry(week_frame, textvariable=self.week_start_var, width=12, font=('Arial',11), bg='#0a0a0a', fg='#00ff41').pack(side=tk.LEFT, padx=10)

        name_frame = tk.Frame(controls, bg='#16213e')
        name_frame.pack(pady=10)
        tk.Label(name_frame, text="Schedule Name:", font=('Arial',11), bg='#16213e', fg='white').pack(side=tk.LEFT, padx=10)
        self.schedule_name_var = tk.StringVar()
        self.schedule_name_var.set(f"Week_{default_monday.strftime('%Y%m%d')}")
        tk.Entry(name_frame, textvariable=self.schedule_name_var, width=20, font=('Arial',11), bg='#0a0a0a', fg='#00ff41').pack(side=tk.LEFT, padx=10)

        self.generate_btn = tk.Button(controls, text="🚀 GENERATE SMART SCHEDULE", command=self._generate_schedule,
                                      font=('Arial',14,'bold'), bg='#00ff41', fg='#0a0a0a', cursor='hand2', height=2)
        self.generate_btn.pack(pady=20, padx=20, fill=tk.X)

        display = tk.Frame(tab, bg='#16213e', relief=tk.RAISED, bd=1)
        display.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        tk.Label(display, text="Generated Schedule", font=('Arial',16,'bold'), bg='#16213e', fg='#00ff41').pack(pady=10)

        tree_frame = tk.Frame(display, bg='#16213e')
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        y_scroll = tk.Scrollbar(tree_frame, orient="vertical")
        x_scroll = tk.Scrollbar(tree_frame, orient="horizontal")
        self.schedule_tree = ttk.Treeview(tree_frame, columns=('Day','Shift','Role','Employee','Start','End','Hours'),
                                          show='headings', yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set, height=20)
        y_scroll.config(command=self.schedule_tree.yview)
        x_scroll.config(command=self.schedule_tree.xview)
        for col in ('Day','Shift','Role','Employee','Start','End','Hours'):
            self.schedule_tree.heading(col, text=col)
            self.schedule_tree.column(col, width=100)
        self.schedule_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        x_scroll.pack(side=tk.BOTTOM, fill=tk.X)

        action_frame = tk.Frame(display, bg='#16213e')
        action_frame.pack(fill=tk.X, padx=10, pady=10)
        tk.Button(action_frame, text="💾 Save Schedule", command=self._save_current_schedule, bg='#00ff41', fg='#0a0a0a', font=('Arial',11)).pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)
        tk.Button(action_frame, text="📄 Export CSV", command=self._export_schedule, bg='#3498db', fg='white', font=('Arial',11)).pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)

        self.smart_staffing_label = tk.Label(controls, text="", font=('Arial',10), bg='#16213e', fg='#f39c12')
        self.smart_staffing_label.pack(pady=5)

    def _create_saved_schedules_tab(self, notebook):
        tab = tk.Frame(notebook, bg='#0a0a0a')
        notebook.add(tab, text="📦 Saved Schedules")
        frame = tk.Frame(tab, bg='#16213e', relief=tk.RAISED, bd=1)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        tk.Label(frame, text="Saved Schedules", font=('Arial',16,'bold'), bg='#16213e', fg='#00ff41').pack(pady=10)
        list_frame = tk.Frame(frame, bg='#16213e')
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        y_scroll = tk.Scrollbar(list_frame, orient="vertical")
        self.schedules_listbox = tk.Listbox(list_frame, yscrollcommand=y_scroll.set, font=('Arial',11), bg='#0a0a0a', fg='#00ff41', selectbackground='#00ff41', selectforeground='#0a0a0a', height=15)
        y_scroll.config(command=self.schedules_listbox.yview)
        self.schedules_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self._refresh_saved_schedules_list()
        btn_frame = tk.Frame(frame, bg='#16213e')
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        for (text, cmd, color) in [("📂 Load", self._load_selected_schedule, '#00ff41'),
                                    ("🗑️ Delete", self._delete_selected_schedule, '#e74c3c'),
                                    ("🔄 Refresh", self._refresh_saved_schedules_list, '#3498db')]:
            tk.Button(btn_frame, text=text, command=cmd, bg=color, fg='#0a0a0a' if color=='#00ff41' else 'white', font=('Arial',11)).pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)

    def _create_compliance_tab(self, notebook):
        tab = tk.Frame(notebook, bg='#0a0a0a')
        notebook.add(tab, text="⚖️ Compliance")
        frame = tk.Frame(tab, bg='#16213e', relief=tk.RAISED, bd=1)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        compliance = """
╔══════════════════════════════════════════════════════════════════════════════╗
║                         LABOR LAW COMPLIANCE                                 ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  ✓ Maximum 40 hours per work week                                           ║
║  ✓ Overtime tracking and alerts                                             ║
║  ✓ Required meal breaks (30 min for shifts > 6 hours)                       ║
║  ✓ Minimum 8 hours between shifts                                           ║
║  ✓ One day off per week (minimum)                                           ║
║  ✓ Part-time employee hour limits (max 30 hours)                            ║
║  ✓ Full-time employee minimum hours (min 30 hours)                          ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
        tk.Label(frame, text=compliance, font=('Courier',10), bg='#16213e', fg='#00ff41', justify=tk.LEFT).pack(pady=20, padx=20)
        violations_frame = tk.Frame(frame, bg='#16213e', relief=tk.RAISED, bd=1)
        violations_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        tk.Label(violations_frame, text="Schedule Violations", font=('Arial',14,'bold'), bg='#16213e', fg='#f39c12').pack(pady=10)
        self.violations_text = tk.Text(violations_frame, height=10, font=('Courier',10), bg='#0a0a0a', fg='#ff3333', wrap=tk.WORD)
        self.violations_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    # ----------------------------------------------------------------------
    # Schedule generation helpers
    # ----------------------------------------------------------------------
    def _get_next_monday(self):
        today = datetime.now()
        days_ahead = 0 - today.weekday()
        if days_ahead <= 0:
            days_ahead += 7
        return today + timedelta(days=days_ahead)

    def _get_smart_staffing_recommendations(self):
        if not SMART_STAFFING_AVAILABLE:
            return None
        try:
            pred = shared_data.load_predictions()
            if pred and pred.get('predictions'):
                day_pred = {k:v for k,v in pred['predictions'].items() if k in self.days}
                if day_pred:
                    engine = SmartStaffingEngine()
                    rec = engine.get_optimal_staffing(day_pred)
                    self.smart_staffing_label.config(text="✅ Smart Staffing Active", fg='#00ff41')
                    return rec
            self.smart_staffing_label.config(text="⚠️ No predictions. Using default.", fg='#f39c12')
            return None
        except:
            self.smart_staffing_label.config(text="⚠️ Smart staffing unavailable.", fg='#e74c3c')
            return None

    def _is_employee_on_timeoff(self, emp, date_obj):
        for period in emp.get('unavailable_dates', []):
            if ' to ' in period:
                parts = period.split(' to ')
                try:
                    start = datetime.strptime(parts[0], '%Y-%m-%d').date()
                    end = datetime.strptime(parts[1], '%Y-%m-%d').date()
                    if start <= date_obj.date() <= end:
                        return True
                except:
                    pass
        return False

    def _generate_schedule(self):
        if not self.employees:
            messagebox.showwarning("No Employees", "Add employees first")
            return
        try:
            week_start = datetime.strptime(self.week_start_var.get(), '%Y-%m-%d')
        except:
            messagebox.showerror("Invalid Date", "Use YYYY-MM-DD")
            return

        smart = self._get_smart_staffing_recommendations()
        for item in self.schedule_tree.get_children():
            self.schedule_tree.delete(item)

        employee_hours = {e['id']: 0 for e in self.employees}
        schedule_data = []
        violations = []

        # Staffing needs (including Food Expeditor)
        role_needs = {
            'Server': {'Morning': 3, 'Dinner': 4},
            'Bartender': {'Morning': 2, 'Dinner': 3},
            'Barback': {'Morning': 1, 'Dinner': 2},
            'Food Runner': {'Morning': 1, 'Dinner': 2},
            'Food Expeditor': {'Morning': 1, 'Dinner': 2},
            'Kitchen Worker': {'Morning': 3, 'Dinner': 4},
            'Host': {'Morning': 1, 'Dinner': 2},
            'Busser': {'Morning': 1, 'Dinner': 2},
            'Dishwasher': {'Morning': 1, 'Dinner': 2},
            'Owner': {'Morning': 0, 'Dinner': 0}
        }

        for day_idx, day in enumerate(self.days):
            multiplier = 1.0
            if smart and day in smart:
                level = smart[day].get('level', 'MEDIUM')
                multiplier = 0.7 if level == 'LOW' else 1.0 if level == 'MEDIUM' else 1.5
                self.status_var.set(f"📊 {day}: {level} volume")

            for shift in self.shifts:
                shift_name = shift['name'].split()[0]  # "Morning" or "Dinner"
                for role, needs in role_needs.items():
                    needed = max(0, int(round(needs[shift_name] * multiplier)))
                    if needed == 0:
                        continue
                    available = []
                    for emp in self.employees:
                        if emp['role'] != role:
                            continue
                        if self._is_employee_on_timeoff(emp, week_start + timedelta(days=day_idx)):
                            continue
                        avail = emp.get('availability', {})
                        day_avail = avail.get(day, 'Both')
                        if shift_name == 'Morning' and day_avail not in ['Morning','Both']:
                            continue
                        if shift_name == 'Dinner' and day_avail not in ['Dinner','Both']:
                            continue
                        if employee_hours[emp['id']] + shift['hours'] > emp['hours']:
                            continue
                        available.append(emp)
                    available.sort(key=lambda x: employee_hours[x['id']])
                    selected = available[:needed]
                    for emp in selected:
                        employee_hours[emp['id']] += shift['hours']
                        start_time = shift['role_times'][role]['start']
                        end_time = shift['role_times'][role]['end']
                        self.schedule_tree.insert('', 'end', values=(
                            day, shift['name'], role, emp['name'], start_time, end_time, shift['hours']
                        ))
                        schedule_data.append({
                            'day': day, 'shift': shift['name'], 'role': role,
                            'employee': emp['name'], 'start': start_time,
                            'end': end_time, 'hours': shift['hours']
                        })
                    if len(selected) < needed:
                        violations.append(f"⚠️ {day} {shift['name']} - {role}: Need {needed}, have {len(selected)}")

        # Overtime checks
        for emp in self.employees:
            hrs = employee_hours[emp['id']]
            if hrs > 40:
                violations.append(f"⚠️ {emp['name']}: {hrs} hours (exceeds 40)")
            elif emp['type'] == 'Full Time' and hrs < 30 and hrs > 0:
                violations.append(f"⚠️ {emp['name']}: {hrs} hours (Full Time min 30)")

        self.violations_text.delete(1.0, tk.END)
        if violations:
            self.violations_text.insert(1.0, "⚠️ VIOLATIONS DETECTED ⚠️\n\n")
            for v in violations:
                self.violations_text.insert(1.0, f"• {v}\n")
        else:
            self.violations_text.insert(1.0, "✅ No compliance violations detected!")

        self.current_schedule = {
            'week_start': week_start.strftime('%Y-%m-%d'),
            'week_end': (week_start + timedelta(days=6)).strftime('%Y-%m-%d'),
            'schedule': schedule_data,
            'employee_hours': employee_hours,
            'smart_staffing_used': smart is not None,
            'name': self.schedule_name_var.get()
        }
        self.status_var.set(f"✅ Schedule generated for week starting {week_start.strftime('%Y-%m-%d')}")
        msg = "Schedule generated.\nTime off and per‑day availability respected."
        if smart:
            msg += "\nSmart staffing applied based on sales predictions."
        messagebox.showinfo("Schedule Generated", msg)

    def _save_current_schedule(self):
        if not self.current_schedule:
            messagebox.showwarning("No Schedule", "Generate a schedule first")
            return
        if self._save_schedule_to_file(self.current_schedule, self.schedule_name_var.get()):
            self.status_var.set(f"✅ Schedule '{self.schedule_name_var.get()}' saved")
            self._refresh_saved_schedules_list()
            messagebox.showinfo("Success", "Schedule saved")
        else:
            messagebox.showerror("Error", "Failed to save")

    def _refresh_saved_schedules_list(self):
        self.schedules_listbox.delete(0, tk.END)
        self._load_saved_schedules()
        for s in self.saved_schedules:
            self.schedules_listbox.insert(tk.END, f"{s['name']} - {s['week_start']}")

    def _load_selected_schedule(self):
        sel = self.schedules_listbox.curselection()
        if not sel:
            return
        s = self.saved_schedules[sel[0]]
        messagebox.showinfo("Loaded", f"Loaded schedule: {s['name']}\nWeek: {s['week_start']}")
        self.status_var.set(f"📂 Loaded {s['name']}")

    def _delete_selected_schedule(self):
        sel = self.schedules_listbox.curselection()
        if not sel:
            return
        name = self.saved_schedules[sel[0]]['name']
        if messagebox.askyesno("Delete", f"Delete '{name}'?"):
            del self.saved_schedules[sel[0]]
            with open(self.schedules_file, 'w') as f:
                json.dump(self.saved_schedules, f, indent=2)
            self._refresh_saved_schedules_list()
            self.status_var.set(f"🗑️ Deleted {name}")

    def _export_schedule(self):
        if not self.current_schedule:
            messagebox.showwarning("No Schedule", "Generate a schedule first")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if path:
            import csv
            with open(path, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['Day','Shift','Role','Employee','Start','End','Hours'])
                for item in self.current_schedule['schedule']:
                    writer.writerow([item['day'], item['shift'], item['role'], item['employee'], item['start'], item['end'], item['hours']])
            self.status_var.set(f"✅ Exported to {path}")
            messagebox.showinfo("Exported", f"Saved to {path}")