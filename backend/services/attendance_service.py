"""
Mock attendance service for admin dashboard.
Provides placeholder implementations for attendance-related analytics and utilities.
"""

def get_live_school_status(db):
    """Return mock live school status."""
    return {
        "total_students": 450,
        "present_today": 420,
        "absent_today": 30,
        "attendance_rate": 93.3,
        "active_sessions": 12
    }

def get_subject_performance(db):
    """Return mock subject performance statistics."""
    return [
        {"subject": "Mathematics", "avg_attendance": 92.5, "trend": "up"},
        {"subject": "Science", "avg_attendance": 88.3, "trend": "stable"},
        {"subject": "English", "avg_attendance": 95.1, "trend": "up"},
        {"subject": "History", "avg_attendance": 85.7, "trend": "down"}
    ]

def get_dashboard_alerts(db):
    """Return mock dashboard alerts."""
    return [
        {
            "msg": "Low attendance in Grade 10B - Math class",
            "time": "2 hours ago",
            "severity": "warning"
        },
        {
            "msg": "Perfect attendance streak: Grade 12A",
            "time": "Today",
            "severity": "info"
        }
    ]

def get_subject_history(db, subject_name):
    """Return mock subject attendance history."""
    return {
        "subject": subject_name,
        "weekly_data": [
            {"week": "Week 1", "attendance": 92},
            {"week": "Week 2", "attendance": 89},
            {"week": "Week 3", "attendance": 94},
            {"week": "Week 4", "attendance": 91}
        ]
    }

def generate_student_qr(student_id, db):
    """Generate a mock QR code for student attendance."""
    try:
        import qrcode
        import io
        import base64
        
        qr = qrcode.QRCode(version=1, box_size=10, border=4)
        qr.add_data(f"STUDENT:{student_id}")
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        buffer.seek(0)
        
        return base64.b64encode(buffer.getvalue()).decode()
    except ImportError:
        # Return a placeholder if qrcode library is not available
        return "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
