from __future__ import annotations

import logging
import os
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

import cv2
from PIL import Image, ImageTk

import config
from attendance import AttendanceService
from database import Database
from email_service import send_attendance_email
from face_engine import FaceEngine
from registration import capture_face_samples
from reports import export_rows
from utils import setup_logging, valid_email

setup_logging()
logger = logging.getLogger(__name__)


class AttendanceApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Face Recognition Student Attendance System')
        self.geometry('1220x760')
        self.minsize(980, 640)
        self.configure(bg='#f4f7fb')
        self.db = Database()
        self.engine = FaceEngine()
        self.attendance_service = AttendanceService(self.db)
        self.camera = None
        self.camera_running = False
        self.video_label = None
        self._setup_style()
        self._build_shell()
        self.show_dashboard()
        logger.info('Application started; LBPH available=%s', self.engine.using_lbph)

    def _setup_style(self):
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('TFrame', background='#f4f7fb')
        style.configure('TLabel', background='#f4f7fb', foreground='#203047', font=('Segoe UI', 10))
        style.configure('Title.TLabel', font=('Segoe UI Semibold', 22), foreground='#10233f')
        style.configure('Section.TLabel', font=('Segoe UI Semibold', 14), foreground='#10233f')
        style.configure('Muted.TLabel', foreground='#6d7b8c')
        style.configure('TButton', font=('Segoe UI Semibold', 10), padding=(13, 8))
        style.configure('Accent.TButton', background='#167d8d', foreground='white')
        style.map('Accent.TButton', background=[('active', '#0e6270')])
        style.configure('Treeview', rowheight=32, font=('Segoe UI', 10), fieldbackground='white')
        style.configure('Treeview.Heading', font=('Segoe UI Semibold', 10), background='#e7eef4', foreground='#203047')
        style.configure('TEntry', padding=7)

    def _build_shell(self):
        header = tk.Frame(self, bg='#10233f', height=72)
        header.pack(fill='x'); header.pack_propagate(False)
        tk.Label(header, text='Face Recognition Attendance System', bg='#10233f', fg='white', font=('Segoe UI Semibold', 20)).pack(side='left', padx=26, pady=17)
        tk.Label(header, text=datetime.now().strftime('%A, %d %B %Y'), bg='#10233f', fg='#b9cedc', font=('Segoe UI', 10)).pack(side='right', padx=26)
        body = tk.Frame(self, bg='#f4f7fb'); body.pack(fill='both', expand=True)
        self.nav = tk.Frame(body, bg='#173b57', width=218); self.nav.pack(side='left', fill='y'); self.nav.pack_propagate(False)
        self.content = ttk.Frame(body, padding=28); self.content.pack(side='left', fill='both', expand=True)
        for label, command in [('Dashboard', self.show_dashboard), ('Register Student', self.show_registration), ('Take Attendance', self.show_camera), ('Students', self.show_students), ('Attendance Reports', self.show_reports), ('Export', self.show_reports), ('Settings', self.show_settings), ('Exit', self.close)]:
            tk.Button(self.nav, text=label, command=command, anchor='w', relief='flat', bd=0, bg='#173b57', fg='white', activebackground='#22607a', activeforeground='white', font=('Segoe UI', 11), padx=25, pady=13).pack(fill='x')
        self.protocol('WM_DELETE_WINDOW', self.close)

    def clear(self):
        self.stop_camera()
        for child in self.content.winfo_children(): child.destroy()

    def heading(self, title, subtitle=''):
        ttk.Label(self.content, text=title, style='Title.TLabel').pack(anchor='w')
        if subtitle: ttk.Label(self.content, text=subtitle, style='Muted.TLabel').pack(anchor='w', pady=(4, 22))

    def show_dashboard(self):
        self.clear(); self.heading('Dashboard', 'A clear view of your attendance activity.')
        stats = self.db.dashboard_stats(datetime.now().strftime('%Y-%m-%d'))
        cards = ttk.Frame(self.content); cards.pack(fill='x', pady=(0, 24))
        for title, value, color in [('Total Students', stats['total'], '#167d8d'), ("Today's Attendance", stats['today'], '#e48744'), ('Present Today', stats['present'], '#2d9b69'), ('Attendance Percentage', f"{stats['percentage']:.1f}%", '#536d9f')]:
            card = tk.Frame(cards, bg='white', highlightbackground='#dce5ed', highlightthickness=1); card.pack(side='left', fill='both', expand=True, padx=(0, 14))
            tk.Frame(card, bg=color, height=5).pack(fill='x'); tk.Label(card, text=title, bg='white', fg='#6d7b8c', font=('Segoe UI', 10)).pack(anchor='w', padx=18, pady=(18, 4)); tk.Label(card, text=value, bg='white', fg='#10233f', font=('Segoe UI Semibold', 24)).pack(anchor='w', padx=18, pady=(0, 18))
        ttk.Label(self.content, text='Recent attendance', style='Section.TLabel').pack(anchor='w', pady=(6, 10))
        self._attendance_table(self.content, self.db.attendance_rows(), height=9)

    def _attendance_table(self, parent, rows, height=12):
        frame = ttk.Frame(parent); frame.pack(fill='both', expand=True)
        columns = ('name', 'roll', 'date', 'time', 'status')
        tree = ttk.Treeview(frame, columns=columns, show='headings', height=height)
        for col, text, width in [('name','Student Name',220), ('roll','Roll Number',130), ('date','Date',120), ('time','Time',110), ('status','Status',110)]: tree.heading(col, text=text); tree.column(col, width=width, anchor='w')
        for row in rows: tree.insert('', 'end', values=(row['name'], row['roll_number'], row['attendance_date'], row['attendance_time'], row['status']))
        tree.pack(side='left', fill='both', expand=True); scrollbar = ttk.Scrollbar(frame, command=tree.yview); scrollbar.pack(side='right', fill='y'); tree.configure(yscrollcommand=scrollbar.set)
        return tree

    def _form(self, parent, fields):
        entries = {}
        for index, (key, label) in enumerate(fields):
            ttk.Label(parent, text=label).grid(row=index, column=0, sticky='w', pady=8, padx=(0, 14)); entry = ttk.Entry(parent, width=42); entry.grid(row=index, column=1, sticky='ew', pady=8); entries[key] = entry
        parent.columnconfigure(1, weight=1); return entries

    def show_registration(self):
        self.clear(); self.heading('Register Student', 'Capture a consistent face profile for reliable daily recognition.')
        panel = ttk.Frame(self.content); panel.pack(anchor='nw', fill='x'); entries = self._form(panel, [('name','Student Name *'), ('roll','Roll Number *'), ('email','Email Address *'), ('section','Class / Section')])
        status = tk.StringVar(value='Ready to capture face samples.')
        ttk.Label(panel, textvariable=status, style='Muted.TLabel').grid(row=4, column=0, columnspan=2, sticky='w', pady=15)
        def register():
            name, roll, email = (entries[k].get().strip() for k in ('name','roll','email')); section = entries['section'].get().strip()
            if not name or not roll or not email: messagebox.showerror('Missing information', 'Name, roll number, and email are required.'); return
            if not valid_email(email): messagebox.showerror('Invalid email', 'Enter a valid email address.'); return
            if self.db.get_student_by_roll(roll): messagebox.showerror('Duplicate roll number', 'That roll number is already registered.'); return
            try:
                status.set('Opening camera. Look at the camera and keep one face visible...'); self.update_idletasks()
                samples = capture_face_samples(self.engine)
                student_id = self.db.add_student(name, roll, email, section); self.engine.save_samples(student_id, samples)
                logger.info('Registered student roll %s', roll); status.set('Registration completed.'); messagebox.showinfo('Success', f'{name} was registered successfully.')
                for entry in entries.values(): entry.delete(0, 'end')
            except Exception as exc: logger.exception('Registration failed'); messagebox.showerror('Registration failed', str(exc)); status.set('Ready to try again.')
        ttk.Button(panel, text='Capture Face & Register', style='Accent.TButton', command=register).grid(row=5, column=1, sticky='w', pady=18)

    def show_camera(self):
        self.clear(); self.heading('Take Attendance', 'The camera marks each recognized student once per day.')
        self.video_label = tk.Label(self.content, bg='#0b1826', width=800, height=450); self.video_label.pack(fill='both', expand=True)
        self.camera_status = tk.StringVar(value='Starting camera...'); ttk.Label(self.content, textvariable=self.camera_status, style='Section.TLabel').pack(anchor='w', pady=12)
        ttk.Button(self.content, text='Stop Camera', command=self.stop_camera).pack(anchor='w')
        self.camera = cv2.VideoCapture(config.CAMERA_INDEX)
        if not self.camera.isOpened(): self.camera_status.set('Camera unavailable or permission denied.'); messagebox.showerror('Camera error', 'Could not open the webcam. Check permissions and CAMERA_INDEX.'); return
        self.camera_running = True; self._camera_tick()

    def _camera_tick(self):
        if not self.camera_running or self.camera is None: return
        ok, frame = self.camera.read()
        if ok:
            for x, y, width, height in self.engine.detect(frame):
                face = frame[y:y+height, x:x+width]; student_id, score = self.engine.recognize(face); color = (50, 180, 100) if student_id else (40, 70, 220)
                label = 'Unknown Face'
                if student_id:
                    student = next((row for row in self.db.list_students() if row['id'] == student_id), None)
                    if student:
                        label = f"{student['name']} | {student['roll_number']}"; marked, message, _ = self.attendance_service.record(student_id); self.camera_status.set(message if marked else message)
                cv2.rectangle(frame, (x,y), (x+width,y+height), color, 2); cv2.putText(frame, label, (x, max(y-10, 20)), cv2.FONT_HERSHEY_SIMPLEX, .65, color, 2)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB); image = Image.fromarray(rgb); image.thumbnail((900, 500)); photo = ImageTk.PhotoImage(image); self.video_label.configure(image=photo); self.video_label.image = photo
        self.after(30, self._camera_tick)

    def stop_camera(self):
        self.camera_running = False
        if self.camera is not None: self.camera.release(); self.camera = None
        if self.video_label is not None: self.video_label.image = None
        cv2.destroyAllWindows()

    def show_students(self):
        self.clear(); self.heading('Students', 'Manage registered profiles and their stored face samples.')
        toolbar = ttk.Frame(self.content); toolbar.pack(fill='x', pady=(0, 12)); search = ttk.Entry(toolbar, width=35); search.pack(side='left'); ttk.Button(toolbar, text='Search', command=lambda: refresh()).pack(side='left', padx=8); ttk.Button(toolbar, text='Refresh', command=lambda: refresh()).pack(side='left')
        tree = ttk.Treeview(self.content, columns=('id','name','roll','email','section','created'), show='headings', height=14)
        for col, text, width in [('id','ID',55),('name','Name',190),('roll','Roll Number',120),('email','Email',220),('section','Class / Section',130),('created','Registered',170)]: tree.heading(col,text=text); tree.column(col,width=width)
        tree.pack(fill='both', expand=True)
        def refresh():
            tree.delete(*tree.get_children())
            for row in self.db.list_students(search.get()): tree.insert('', 'end', values=(row['id'],row['name'],row['roll_number'],row['email'],row['class_section'] or '',row['created_at']))
        def delete():
            selected = tree.selection()
            if not selected: messagebox.showwarning('Select a student','Choose a student first.'); return
            student_id = int(tree.item(selected[0])['values'][0])
            if messagebox.askyesno('Confirm deletion','Delete this student, face samples, and attendance history?'):
                self.db.delete_student(student_id); self.engine.remove_samples(student_id); refresh()
        def edit():
            selected = tree.selection()
            if not selected: messagebox.showwarning('Select a student', 'Choose a student first.'); return
            student_id = int(tree.item(selected[0])['values'][0])
            student = next((row for row in self.db.list_students() if row['id'] == student_id), None)
            if student is None: return
            dialog = tk.Toplevel(self); dialog.title('Update Student'); dialog.transient(self); dialog.grab_set()
            form = ttk.Frame(dialog, padding=22); form.pack(fill='both', expand=True)
            fields = self._form(form, [('name', 'Student Name'), ('roll', 'Roll Number'), ('email', 'Email Address'), ('section', 'Class / Section')])
            for key, value in [('name', student['name']), ('roll', student['roll_number']), ('email', student['email']), ('section', student['class_section'] or '')]: fields[key].insert(0, value)
            def save_update():
                values = {key: entry.get().strip() for key, entry in fields.items()}
                if not all(values[key] for key in ('name', 'roll', 'email')) or not valid_email(values['email']):
                    messagebox.showerror('Invalid information', 'Name, roll number, and a valid email are required.', parent=dialog); return
                existing = self.db.get_student_by_roll(values['roll'])
                if existing is not None and existing['id'] != student_id:
                    messagebox.showerror('Duplicate roll number', 'That roll number is already registered.', parent=dialog); return
                try:
                    self.db.update_student(student_id, values['name'], values['roll'], values['email'], values['section']); dialog.destroy(); refresh()
                except Exception as exc:
                    messagebox.showerror('Update failed', str(exc), parent=dialog)
            ttk.Button(form, text='Save Changes', style='Accent.TButton', command=save_update).grid(row=4, column=1, sticky='w', pady=(16, 0))
        buttons = ttk.Frame(self.content); buttons.pack(anchor='w', pady=12)
        ttk.Button(buttons, text='Edit Selected Student', command=edit).pack(side='left', padx=(0, 8))
        ttk.Button(buttons, text='Delete Selected Student', command=delete).pack(side='left'); refresh()

    def show_reports(self):
        self.clear(); self.heading('Attendance Reports', 'Filter records, review totals, and export the current view.')
        toolbar = ttk.Frame(self.content); toolbar.pack(fill='x', pady=(0, 12)); ttk.Label(toolbar, text='Date (YYYY-MM-DD)').pack(side='left'); date = ttk.Entry(toolbar, width=16); date.insert(0, datetime.now().strftime('%Y-%m-%d')); date.pack(side='left', padx=8); ttk.Label(toolbar, text='Name or roll').pack(side='left'); search = ttk.Entry(toolbar, width=22); search.pack(side='left', padx=8); rows_holder = {'rows': []}
        table_frame = ttk.Frame(self.content); table_frame.pack(fill='both', expand=True)
        summary = tk.StringVar(); ttk.Label(self.content, textvariable=summary, style='Section.TLabel').pack(anchor='w', pady=10)
        def refresh():
            rows_holder['rows'] = self.db.attendance_rows(date.get(), search.get()); self._render_report_table(table_frame, rows_holder['rows']); summary.set(f"{len(rows_holder['rows'])} Present record(s)")
        ttk.Button(toolbar, text='Apply Filters', command=refresh).pack(side='left'); ttk.Button(toolbar, text='Export CSV', command=lambda: self._export(rows_holder['rows'], 'csv')).pack(side='right', padx=4); ttk.Button(toolbar, text='Export Excel', command=lambda: self._export(rows_holder['rows'], 'xlsx')).pack(side='right')
        refresh()

    def _render_report_table(self, parent, rows):
        for child in parent.winfo_children(): child.destroy()
        self._attendance_table(parent, rows, height=14)

    def _export(self, rows, extension):
        if not rows: messagebox.showwarning('Nothing to export', 'There are no records in the current filter.'); return
        try: path = export_rows(rows, extension); messagebox.showinfo('Export complete', f'Report saved to:\n{path}')
        except Exception as exc: logger.exception('Export failed'); messagebox.showerror('Export failed', str(exc))

    def show_settings(self):
        self.clear(); self.heading('Settings', 'SMTP values are stored locally in .env and never written to logs.')
        panel = ttk.Frame(self.content); panel.pack(anchor='nw'); fields = self._form(panel, [('server','SMTP Server'),('port','SMTP Port'),('sender','Sender Email'),('password','App Password')]); fields['password'].configure(show='*')
        for key, env in [('server','SMTP_SERVER'),('port','SMTP_PORT'),('sender','SMTP_SENDER'),('password','SMTP_APP_PASSWORD')]: fields[key].insert(0, os.getenv(env, ''))
        def save():
            values = {key: entry.get().strip() for key, entry in fields.items()}; os.environ.update({'SMTP_SERVER':values['server'],'SMTP_PORT':values['port'],'SMTP_SENDER':values['sender'],'SMTP_APP_PASSWORD':values['password']})
            env_path = config.BASE_DIR / '.env'; env_path.write_text('\n'.join(f'{key}={values[field]}' for field, key in [('server','SMTP_SERVER'),('port','SMTP_PORT'),('sender','SMTP_SENDER'),('password','SMTP_APP_PASSWORD')]) + '\n', encoding='utf-8'); messagebox.showinfo('Saved','SMTP settings saved locally.')
        ttk.Button(panel, text='Save Settings', style='Accent.TButton', command=save).grid(row=4, column=1, sticky='w', pady=18)

    def close(self): self.stop_camera(); self.destroy()


if __name__ == '__main__':
    try: AttendanceApp().mainloop()
    except Exception: logger.exception('Fatal application error'); messagebox.showerror('Application error', 'The application could not start. See logs/app.log for details.')
