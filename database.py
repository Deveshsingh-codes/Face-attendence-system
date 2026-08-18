from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

from config import DB_PATH, ensure_directories


class Database:
    def __init__(self, path: Path = DB_PATH):
        ensure_directories()
        self.path = path
        self.initialize()

    @contextmanager
    def connection(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute('PRAGMA foreign_keys = ON')
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.connection() as connection:
            connection.executescript('''
                CREATE TABLE IF NOT EXISTS students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    roll_number TEXT UNIQUE NOT NULL,
                    email TEXT NOT NULL,
                    class_section TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS attendance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id INTEGER NOT NULL,
                    attendance_date TEXT NOT NULL,
                    attendance_time TEXT NOT NULL,
                    status TEXT NOT NULL,
                    FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
                    UNIQUE(student_id, attendance_date)
                );
            ''')

    def get_student_by_roll(self, roll_number: str):
        with self.connection() as connection:
            return connection.execute('SELECT * FROM students WHERE roll_number = ?', (roll_number,)).fetchone()

    def add_student(self, name: str, roll_number: str, email: str, class_section: str = '') -> int:
        with self.connection() as connection:
            cursor = connection.execute(
                'INSERT INTO students(name, roll_number, email, class_section, created_at) VALUES (?, ?, ?, ?, ?)',
                (name, roll_number, email, class_section, datetime.now().isoformat(timespec='seconds')),
            )
            return int(cursor.lastrowid)

    def update_student(self, student_id: int, name: str, roll_number: str, email: str, class_section: str) -> None:
        with self.connection() as connection:
            connection.execute('UPDATE students SET name=?, roll_number=?, email=?, class_section=? WHERE id=?',
                               (name, roll_number, email, class_section, student_id))

    def delete_student(self, student_id: int) -> None:
        with self.connection() as connection:
            connection.execute('DELETE FROM students WHERE id = ?', (student_id,))

    def list_students(self, search: str = ''):
        with self.connection() as connection:
            term = f'%{search.strip()}%'
            return connection.execute('SELECT * FROM students WHERE name LIKE ? OR roll_number LIKE ? ORDER BY name',
                                      (term, term)).fetchall()

    def mark_attendance(self, student_id: int, date: str, time: str, status: str = 'Present') -> bool:
        with self.connection() as connection:
            cursor = connection.execute(
                'INSERT OR IGNORE INTO attendance(student_id, attendance_date, attendance_time, status) VALUES (?, ?, ?, ?)',
                (student_id, date, time, status),
            )
            return cursor.rowcount == 1

    def attendance_rows(self, date: str = '', search: str = ''):
        with self.connection() as connection:
            clauses = ['1=1']
            params: list[Any] = []
            if date.strip():
                clauses.append('a.attendance_date = ?'); params.append(date.strip())
            if search.strip():
                clauses.append('(s.name LIKE ? OR s.roll_number LIKE ?)'); params.extend([f'%{search.strip()}%', f'%{search.strip()}%'])
            return connection.execute('''SELECT a.id, a.student_id, s.name, s.roll_number, s.email,
                s.class_section, a.attendance_date, a.attendance_time, a.status
                FROM attendance a JOIN students s ON s.id=a.student_id WHERE ''' + ' AND '.join(clauses) +
                ' ORDER BY a.attendance_date DESC, a.attendance_time DESC', params).fetchall()

    def dashboard_stats(self, today: str):
        with self.connection() as connection:
            total = connection.execute('SELECT COUNT(*) FROM students').fetchone()[0]
            present = connection.execute('SELECT COUNT(*) FROM attendance WHERE attendance_date=? AND status=?', (today, 'Present')).fetchone()[0]
            return {'total': total, 'today': present, 'present': present, 'percentage': (present / total * 100 if total else 0)}

    def student_attendance_summary(self, student_id: int):
        with self.connection() as connection:
            total_days = connection.execute('SELECT COUNT(DISTINCT attendance_date) FROM attendance').fetchone()[0]
            present = connection.execute('SELECT COUNT(*) FROM attendance WHERE student_id=? AND status=?', (student_id, 'Present')).fetchone()[0]
            return present, total_days, (present / total_days * 100 if total_days else 0)
