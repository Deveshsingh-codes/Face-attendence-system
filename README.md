# Face Recognition Student Attendance System

A modular desktop attendance application built for Python 3.14 with Tkinter, SQLite, OpenCV, pandas, and SMTP email notifications.

## Features

- Student registration with automatic multi-sample webcam capture
- OpenCV Haar face detection and local face matching
- Optional LBPH support when OpenCV contrib exposes `cv2.face`
- One Present record per student per day using a SQLite UNIQUE constraint
- Email notification after successful attendance, without blocking attendance when SMTP is unavailable
- Student search and deletion with face-data cleanup
- Filterable attendance report with CSV and Excel export
- Automatic creation of data, reports, and logs directories

## Requirements

- Python 3.14
- Webcam and camera permission
- Windows: Tkinter is included with the standard Python installer. macOS/Linux users need a Tk-enabled Python build.

## Installation

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python main.py
```

Windows Command Prompt uses `.venv\\Scripts\\activate.bat` for activation. On macOS/Linux use `source .venv/bin/activate`.

## Email configuration

Copy `.env.example` to `.env`, then set `SMTP_SERVER`, `SMTP_PORT`, `SMTP_SENDER`, and `SMTP_APP_PASSWORD`. Gmail requires an App Password with SMTP enabled. Settings can also be entered in the in-app Settings screen. Credentials are not logged.

## Camera and recognition

The default camera is index 0. Set `CAMERA_INDEX` in `.env` if another camera is required. `FACE_THRESHOLD` controls the fallback template matcher; lower values are stricter. Registration requires one visible face and captures 12 samples. OpenCV contrib is preferred because it provides LBPH, but the application remains defensive when only standard OpenCV is installed.

## Structure

- `main.py`: Tkinter dashboard and screens
- `database.py`: SQLite schema and queries
- `face_engine.py`: detection, sample storage, and recognition
- `registration.py`: camera sample capture
- `attendance.py`: duplicate-safe attendance and email orchestration
- `reports.py`: pandas CSV/Excel export
- `data/`: database and face samples
- `reports/`: generated exports
- `logs/app.log`: application log

## Troubleshooting

- Camera errors: grant OS camera permission, close other camera apps, and check `CAMERA_INDEX`.
- No face detected: improve lighting, keep exactly one face in frame, and look toward the camera.
- Unknown Face: register more consistent samples or lower `FACE_THRESHOLD` for stricter matching; never lower it blindly in a shared environment.
- Email errors: attendance is still saved. Check SMTP host, port, sender, and App Password.
- Excel errors: reinstall `openpyxl` inside the active virtual environment.
- Review `logs/app.log` for diagnostic details; passwords are intentionally omitted.
