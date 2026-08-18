from __future__ import annotations

import logging

from database import Database
from email_service import send_attendance_email
from utils import now_values

logger = logging.getLogger(__name__)


class AttendanceService:
    def __init__(self, database: Database):
        self.database = database

    def record(self, student_id: int) -> tuple[bool, str, str]:
        student = self.database.get_student_by_roll(self._roll_for_id(student_id))
        if student is None:
            return False, 'Student record was not found.', ''
        date, time = now_values()
        inserted = self.database.mark_attendance(student_id, date, time)
        if not inserted:
            return False, 'Attendance Already Marked Today', date
        sent, message = send_attendance_email(student['name'], student['roll_number'], student['email'], date, time, 'Present')
        logger.info('Attendance recorded for roll %s on %s', student['roll_number'], date)
        return True, message if sent else 'Attendance Marked Successfully. ' + message, date

    def _roll_for_id(self, student_id: int) -> str:
        with self.database.connection() as connection:
            row = connection.execute('SELECT roll_number FROM students WHERE id=?', (student_id,)).fetchone()
            return row['roll_number'] if row else ''
