from __future__ import annotations

import logging
import os
import smtplib
from email.message import EmailMessage

logger = logging.getLogger(__name__)


def send_attendance_email(name: str, roll_number: str, recipient: str, date: str, time: str, status: str) -> tuple[bool, str]:
    host = os.getenv('SMTP_SERVER', '')
    port_value = os.getenv('SMTP_PORT', '587')
    sender = os.getenv('SMTP_SENDER', '')
    password = os.getenv('SMTP_APP_PASSWORD', '')
    if not all((host, sender, password)):
        return False, 'Email settings are not configured.'
    try:
        port = int(port_value)
        message = EmailMessage()
        message['Subject'] = f'Attendance recorded: {name}'
        message['From'] = sender
        message['To'] = recipient
        message.set_content(f'Student: {name}\nRoll Number: {roll_number}\nDate: {date}\nTime: {time}\nStatus: {status}')
        with smtplib.SMTP(host, port, timeout=15) as smtp:
            smtp.starttls()
            smtp.login(sender, password)
            smtp.send_message(message)
        return True, 'Email notification sent.'
    except (OSError, ValueError, smtplib.SMTPException) as exc:
        logger.error('Email delivery failed for roll %s: %s', roll_number, exc)
        return False, 'Email could not be sent; attendance was still saved.'
