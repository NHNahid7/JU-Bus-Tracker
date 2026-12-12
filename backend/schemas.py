from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime

# ==========================================
# USER SCHEMAS
# ==========================================
class UserSignup(BaseModel):
    # Public signup always creates a student account.
    # Admin and driver accounts are created by an admin (or seed.py).
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    email: str
    role: str
    staff_id: Optional[int] = None
    created_at: datetime
    class Config:
        from_attributes = True

# ==========================================
# STAFF SCHEMAS
# ==========================================
class StaffCreate(BaseModel):
    name: str
    mobile_number: str
    route_destination: str
    role: str = "driver"

class StaffResponse(BaseModel):
    id: int
    name: str
    mobile_number: str
    route_destination: str
    role: str
    class Config:
        from_attributes = True

# ==========================================
# BUS SCHEDULE SCHEMAS
# ==========================================
class BusScheduleCreate(BaseModel):
    type: str  # 'student' or 'teacher'
    destination: str
    departure_time: str
    details: str
    staff_id: Optional[int] = None

class BusScheduleResponse(BaseModel):
    id: int
    type: str
    destination: str
    departure_time: str
    details: str
    staff: Optional[StaffResponse] = None
    class Config:
        from_attributes = True

# ==========================================
# COMPLAINT SCHEMAS
# ==========================================
class ComplaintCreate(BaseModel):
    message: str

class ComplaintResponse(BaseModel):
    id: int
    student_id: int
    message: str
    status: str
    created_at: datetime
    class Config:
        from_attributes = True

# ==========================================
# NOTIFICATION SCHEMAS
# ==========================================
class NotificationCreate(BaseModel):
    title: str
    message: str

class NotificationResponse(BaseModel):
    id: int
    title: str
    message: str
    date: datetime
    class Config:
        from_attributes = True

# ==========================================
# AUTHENTICATION RESPONSE
# ==========================================
class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

# ==========================================
# LIVE TRACKING SCHEMAS
# ==========================================
class LocationUpdate(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    speed_kmh: Optional[float] = Field(None, ge=0, le=200)
    heading: Optional[float] = Field(None, ge=0, le=360)
    accuracy_m: Optional[float] = Field(None, ge=0)

class LiveBusResponse(BaseModel):
    staff_id: int
    driver_name: str
    route_destination: str
    latitude: float
    longitude: float
    speed_kmh: Optional[float] = None
    heading: Optional[float] = None
    accuracy_m: Optional[float] = None
    updated_at: datetime
    seconds_ago: int

class DriverCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    staff_id: int
