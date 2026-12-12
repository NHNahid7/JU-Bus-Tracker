from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from backend.database import Base

# ==========================================
# USER MODEL (Student & Admin Authentication)
# ==========================================
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True)
    password_hash = Column(String(255))
    role = Column(String(50), default="student")  # 'student', 'admin' or 'driver'
    # For driver accounts: which staff record (driver) this login belongs to
    staff_id = Column(Integer, ForeignKey("staff.id"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    complaints = relationship("Complaint", back_populates="student")
    staff = relationship("Staff")

# ==========================================
# STAFF MODEL (Drivers & Transport Staff)
# ==========================================
class Staff(Base):
    __tablename__ = "staff"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), index=True)
    mobile_number = Column(String(20), unique=True, index=True)
    route_destination = Column(String(100))
    role = Column(String(50), default="driver")
    
    bus_schedules = relationship("BusSchedule", back_populates="staff")

# ==========================================
# BUS SCHEDULE MODEL
# ==========================================
class BusSchedule(Base):
    __tablename__ = "bus_schedules"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(String(50))  # 'student' or 'teacher'
    destination = Column(String(100))
    departure_time = Column(String(100))
    details = Column(Text)
    staff_id = Column(Integer, ForeignKey("staff.id"), nullable=True)
    
    staff = relationship("Staff", back_populates="bus_schedules")

# ==========================================
# COMPLAINT MODEL
# ==========================================
class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("users.id"))
    message = Column(Text)
    status = Column(String(50), default="open") 
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    student = relationship("User", back_populates="complaints")

# ==========================================
# NOTIFICATION MODEL
# ==========================================
class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200))
    message = Column(Text)
    date = Column(DateTime, default=lambda: datetime.now(timezone.utc))

# ==========================================
# LIVE BUS LOCATION (one row per driver)
# ==========================================
# Only the latest position is kept; it is overwritten on every update, and
# students only see it while the driver has sharing switched on.
class BusLocation(Base):
    __tablename__ = "bus_locations"

    staff_id = Column(Integer, ForeignKey("staff.id"), primary_key=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    speed_kmh = Column(Float, nullable=True)
    heading = Column(Float, nullable=True)
    accuracy_m = Column(Float, nullable=True)
    is_active = Column(Boolean, default=True)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    staff = relationship("Staff")
