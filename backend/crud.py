from sqlalchemy.orm import Session
from sqlalchemy import func
from backend import models, schemas
from passlib.context import CryptContext
from datetime import datetime, timedelta, timezone

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ==========================================
# USER OPERATIONS
# ==========================================
def get_user_by_email(db: Session, email: str):
    """Get user by email address"""
    return db.query(models.User).filter(models.User.email == email).first()

def get_user_by_id(db: Session, user_id: int):
    """Get user by ID"""
    return db.query(models.User).filter(models.User.id == user_id).first()

def create_user(db: Session, user: schemas.UserSignup):
    """Create a new user with hashed password"""
    hashed_password = pwd_context.hash(user.password)
    db_user = models.User(
        email=user.email,
        password_hash=hashed_password,
        role="student"
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def verify_password(plain_password: str, hashed_password: str):
    """Verify password"""
    return pwd_context.verify(plain_password, hashed_password)

# ==========================================
# STAFF OPERATIONS
# ==========================================
def get_all_staff(db: Session):
    """Get all staff members"""
    return db.query(models.Staff).all()

def get_staff_by_id(db: Session, staff_id: int):
    """Get staff by ID"""
    return db.query(models.Staff).filter(models.Staff.id == staff_id).first()

def create_staff(db: Session, staff: schemas.StaffCreate):
    """Create new staff member"""
    db_staff = models.Staff(**staff.model_dump())
    db.add(db_staff)
    db.commit()
    db.refresh(db_staff)
    return db_staff

# ==========================================
# BUS SCHEDULE OPERATIONS
# ==========================================
def get_schedules_by_type(db: Session, schedule_type: str):
    """Get all schedules of a specific type (student/teacher)"""
    return db.query(models.BusSchedule).filter(
        func.lower(models.BusSchedule.type) == schedule_type.lower()
    ).all()

def get_schedules_by_destination(db: Session, destination: str):
    """Get schedules by destination with case-insensitive search"""
    return db.query(models.BusSchedule).filter(
        func.lower(models.BusSchedule.destination).contains(destination.lower())
    ).all()

def get_schedule_with_staff(db: Session, destination: str):
    """Get schedules with staff details (join query)"""
    return db.query(models.BusSchedule, models.Staff).outerjoin(
        models.Staff, models.BusSchedule.staff_id == models.Staff.id
    ).filter(
        func.lower(models.BusSchedule.destination).contains(destination.lower())
    ).all()

def create_bus_schedule(db: Session, schedule: schemas.BusScheduleCreate):
    """Create new bus schedule"""
    db_schedule = models.BusSchedule(**schedule.model_dump())
    db.add(db_schedule)
    db.commit()
    db.refresh(db_schedule)
    return db_schedule

# ==========================================
# COMPLAINT OPERATIONS
# ==========================================
def create_complaint(db: Session, student_id: int, complaint: schemas.ComplaintCreate):
    """Create new complaint"""
    db_complaint = models.Complaint(
        student_id=student_id,
        message=complaint.message,
        status="open"
    )
    db.add(db_complaint)
    db.commit()
    db.refresh(db_complaint)
    return db_complaint

def get_all_complaints(db: Session):
    """Get all complaints (admin only)"""
    return db.query(models.Complaint).all()

def get_complaints_by_student(db: Session, student_id: int):
    """Get complaints by student"""
    return db.query(models.Complaint).filter(
        models.Complaint.student_id == student_id
    ).all()

# ==========================================
# NOTIFICATION OPERATIONS
# ==========================================
def get_all_notifications(db: Session):
    """Get all notifications"""
    return db.query(models.Notification).order_by(
        models.Notification.date.desc()
    ).all()

def create_notification(db: Session, notification: schemas.NotificationCreate):
    """Create new notification (admin only)"""
    db_notification = models.Notification(
        title=notification.title,
        message=notification.message
    )
    db.add(db_notification)
    db.commit()
    db.refresh(db_notification)
    return db_notification

def delete_staff_record(db: Session, mobile_id: str):
    """
    Remove a staff member from the database.
    """
    db_staff = db.query(models.StaffRecord).filter(models.StaffRecord.mobile_id == mobile_id).first()
    if db_staff:
        db.delete(db_staff)
        db.commit()
        return True
    return False

# ==========================================
# DRIVER ACCOUNTS & LIVE LOCATION
# ==========================================
def create_driver_user(db: Session, email: str, password: str, staff_id: int):
    """Create a driver login linked to a staff (driver) record"""
    db_user = models.User(
        email=email,
        password_hash=pwd_context.hash(password),
        role="driver",
        staff_id=staff_id,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def upsert_bus_location(db: Session, staff_id: int, loc: schemas.LocationUpdate):
    """Save the driver's latest position (overwrites the previous one)"""
    row = db.get(models.BusLocation, staff_id)
    if row is None:
        row = models.BusLocation(staff_id=staff_id)
        db.add(row)
    row.latitude = loc.latitude
    row.longitude = loc.longitude
    row.speed_kmh = loc.speed_kmh
    row.heading = loc.heading
    row.accuracy_m = loc.accuracy_m
    row.is_active = True
    row.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(row)
    return row

def stop_bus_location(db: Session, staff_id: int):
    """Driver stopped sharing: hide the bus from the map"""
    row = db.get(models.BusLocation, staff_id)
    if row:
        row.is_active = False
        db.commit()

def get_live_buses(db: Session, max_age_seconds: int):
    """Buses that are sharing and have sent an update recently"""
    cutoff = datetime.now(timezone.utc) - timedelta(seconds=max_age_seconds)
    rows = db.query(models.BusLocation).filter(models.BusLocation.is_active.is_(True)).all()
    live = []
    for row in rows:
        updated = row.updated_at
        if updated.tzinfo is None:  # MySQL/SQLite return naive datetimes (stored as UTC)
            updated = updated.replace(tzinfo=timezone.utc)
        if updated >= cutoff:
            live.append((row, updated))
    return live
