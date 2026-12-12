from fastapi import FastAPI, Depends, HTTPException, status, Header
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import os
import secrets

from backend import models, schemas, crud, database

# ==========================================
# CONFIGURATION (read from .env, see .env.example)
# ==========================================
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    # No key configured: use a random one so the app still runs locally.
    # Everyone gets logged out when the server restarts. Set SECRET_KEY in .env.
    SECRET_KEY = secrets.token_urlsafe(32)
    print("WARNING: SECRET_KEY not set in .env, using a temporary random key.")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "600"))
LIVE_BUS_TIMEOUT_SECONDS = 60  # hide a bus if its driver hasn't sent GPS for this long

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Create Database Tables
models.Base.metadata.create_all(bind=database.engine)

# Initialize FastAPI
app = FastAPI(title="JU Transport Management System")

# CORS Configuration - Allow all origins and credentials for testing
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==========================================
# JWT TOKEN UTILITIES
# ==========================================
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_current_user(authorization: Optional[str] = Header(None), db: Session = Depends(database.get_db)):
    """Dependency to verify JWT token and get current user"""
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )
    
    try:
        # Split "Bearer {token}" format - split by space
        parts = authorization.split(" ", 1)  # Split on first space only
        if len(parts) != 2:
            raise ValueError("Invalid format")
        
        scheme, token = parts
        if scheme.lower() != "bearer":
            raise ValueError(f"Invalid scheme: {scheme}")
    except ValueError as e:
        print(f"Authorization header parsing error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format"
        )
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id_str: str = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
        user_id: int = int(user_id_str)  # Convert string back to int
    except JWTError as e:
        print(f"JWT decode error: {e}")
        raise credentials_exception
    
    user = crud.get_user_by_id(db, user_id=user_id)
    if user is None:
        raise credentials_exception
    return user

# ==========================================
# AUTHENTICATION ENDPOINTS
# ==========================================
@app.post("/api/auth/signup", response_model=schemas.TokenResponse)
def signup(user: schemas.UserSignup, db: Session = Depends(database.get_db)):
    """Register a new student account (admins and drivers are created by an admin)"""
    # Check if user already exists
    existing_user = crud.get_user_by_email(db, user.email)
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user (always a student)
    new_user = crud.create_user(db, user)
    
    # Create token (convert user_id to string for JWT)
    access_token = create_access_token(data={"sub": str(new_user.id)})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": new_user
    }

@app.post("/api/auth/login", response_model=schemas.TokenResponse)
def login(credentials: schemas.UserLogin, db: Session = Depends(database.get_db)):
    """Login user with email and password"""
    user = crud.get_user_by_email(db, credentials.email)
    if not user or not crud.verify_password(credentials.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Create token (convert user_id to string for JWT)
    access_token = create_access_token(data={"sub": str(user.id)})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }

# ==========================================
# BUS SCHEDULE ENDPOINTS
# ==========================================
@app.get("/api/schedule")
def get_all_schedules(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """Get all bus schedules with driver info (logged-in students only)"""
    schedules = db.query(models.BusSchedule).all()
    
    result = []
    for schedule in schedules:
        schedule_dict = {
            "id": schedule.id,
            "type": schedule.type,
            "destination": schedule.destination,
            "departure_time": schedule.departure_time,
            "details": schedule.details,
            "driver_name": schedule.staff.name if schedule.staff else "Not assigned",
            "driver_mobile": schedule.staff.mobile_number if schedule.staff else "N/A"
        }
        result.append(schedule_dict)
    
    return result

@app.get("/api/schedule/search")
def search_schedules(
    dest: str = "",
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """Search schedules by destination with driver info"""
    if not dest.strip():
        raise HTTPException(status_code=400, detail="Destination required")
    
    schedules = crud.get_schedule_with_staff(db, dest)
    
    result = []
    for schedule, staff in schedules:
        schedule_dict = {
            "id": schedule.id,
            "type": schedule.type,
            "destination": schedule.destination,
            "departure_time": schedule.departure_time,
            "details": schedule.details,
            "driver_name": staff.name if staff else "Not assigned",
            "driver_mobile": staff.mobile_number if staff else "N/A"
        }
        result.append(schedule_dict)
    
    return result

@app.get("/api/schedule/type/student")
def get_student_schedules(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """Get student bus schedules"""
    schedules = crud.get_schedules_by_type(db, "student")
    
    result = []
    for schedule in schedules:
        schedule_dict = {
            "id": schedule.id,
            "type": schedule.type,
            "destination": schedule.destination,
            "departure_time": schedule.departure_time,
            "details": schedule.details,
            "driver_name": schedule.staff.name if schedule.staff else "Not assigned",
            "driver_mobile": schedule.staff.mobile_number if schedule.staff else "N/A"
        }
        result.append(schedule_dict)
    
    return result

@app.get("/api/schedule/type/teacher")
def get_teacher_schedules(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """Get teacher bus schedules"""
    schedules = crud.get_schedules_by_type(db, "teacher")
    
    result = []
    for schedule in schedules:
        schedule_dict = {
            "id": schedule.id,
            "type": schedule.type,
            "destination": schedule.destination,
            "departure_time": schedule.departure_time,
            "details": schedule.details,
            "driver_name": schedule.staff.name if schedule.staff else "Not assigned",
            "driver_mobile": schedule.staff.mobile_number if schedule.staff else "N/A"
        }
        result.append(schedule_dict)
    
    return result

# ==========================================
# STAFF ENDPOINTS
# ==========================================
@app.get("/api/staff")
def get_all_staff(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """Get all staff members"""
    return crud.get_all_staff(db)

# ==========================================
# ADMIN UPLOAD ENDPOINT
# ==========================================
@app.post("/api/admin/upload")
def admin_upload(
    schedule: schemas.BusScheduleCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """Upload bus schedule (ADMIN ONLY - requires @juniv.edu email)"""
    # Verify admin role and email
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if not current_user.email.endswith("@juniv.edu"):
        raise HTTPException(status_code=403, detail="Admin must have @juniv.edu email")
    
    return crud.create_bus_schedule(db, schedule)

# ==========================================
# COMPLAINT ENDPOINTS
# ==========================================
@app.post("/api/complaints")
def submit_complaint(
    complaint: schemas.ComplaintCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """Submit complaint (open to students)"""
    return crud.create_complaint(db, current_user.id, complaint)

@app.get("/api/complaints/my")
def get_my_complaints(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """Get user's own complaints"""
    return crud.get_complaints_by_student(db, current_user.id)

# ==========================================
# NOTIFICATION ENDPOINTS
# ==========================================
@app.get("/api/notifications")
def get_notifications(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """Get all notifications"""
    return crud.get_all_notifications(db)

@app.post("/api/admin/notifications")
def create_notification(
    notification: schemas.NotificationCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """Create notification (ADMIN ONLY)"""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if not current_user.email.endswith("@juniv.edu"):
        raise HTTPException(status_code=403, detail="Admin must have @juniv.edu email")
    
    return crud.create_notification(db, notification)

# ==========================================
# LIVE TRACKING ENDPOINTS
# ==========================================
def require_driver(current_user: models.User = Depends(get_current_user)):
    """Only driver accounts linked to a staff record may send GPS"""
    if current_user.role != "driver" or current_user.staff_id is None:
        raise HTTPException(status_code=403, detail="Driver access required")
    return current_user

def require_admin(current_user: models.User = Depends(get_current_user)):
    if current_user.role != "admin" or not current_user.email.endswith("@juniv.edu"):
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user

@app.get("/api/me", response_model=schemas.UserResponse)
def get_me(current_user: models.User = Depends(get_current_user)):
    """Who is logged in (used by the frontend to show role-specific tabs)"""
    return current_user

@app.get("/api/driver/me")
def driver_me(driver: models.User = Depends(require_driver)):
    """The bus/route this driver is assigned to"""
    staff = driver.staff
    return {
        "staff_id": staff.id,
        "name": staff.name,
        "route_destination": staff.route_destination,
    }

@app.post("/api/driver/location")
def update_location(
    loc: schemas.LocationUpdate,
    driver: models.User = Depends(require_driver),
    db: Session = Depends(database.get_db)
):
    """Driver's phone sends its current GPS position"""
    row = crud.upsert_bus_location(db, driver.staff_id, loc)
    return {"ok": True, "updated_at": row.updated_at}

@app.post("/api/driver/stop")
def stop_sharing(
    driver: models.User = Depends(require_driver),
    db: Session = Depends(database.get_db)
):
    """Driver stops sharing: the bus disappears from the map"""
    crud.stop_bus_location(db, driver.staff_id)
    return {"ok": True}

@app.get("/api/live/buses", response_model=List[schemas.LiveBusResponse])
def live_buses(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """Every bus currently sharing its location (for the live map)"""
    now = datetime.now(timezone.utc)
    result = []
    for row, updated in crud.get_live_buses(db, LIVE_BUS_TIMEOUT_SECONDS):
        result.append({
            "staff_id": row.staff_id,
            "driver_name": row.staff.name if row.staff else "Unknown",
            "route_destination": row.staff.route_destination if row.staff else "",
            "latitude": row.latitude,
            "longitude": row.longitude,
            "speed_kmh": row.speed_kmh,
            "heading": row.heading,
            "accuracy_m": row.accuracy_m,
            "updated_at": updated,
            "seconds_ago": int((now - updated).total_seconds()),
        })
    return result

@app.post("/api/admin/drivers", response_model=schemas.UserResponse)
def create_driver(
    data: schemas.DriverCreate,
    admin: models.User = Depends(require_admin),
    db: Session = Depends(database.get_db)
):
    """Create a driver login for an existing staff member (ADMIN ONLY)"""
    if crud.get_user_by_email(db, data.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    if not crud.get_staff_by_id(db, data.staff_id):
        raise HTTPException(status_code=404, detail="Staff member not found")
    return crud.create_driver_user(db, data.email, data.password, data.staff_id)

# ==========================================
# HEALTH CHECK
# ==========================================
@app.get("/api/health")
def health_check():
    """Health check endpoint"""
    return {"status": "ok", "message": "JU Transport API is running"}

# ==========================================
# SERVE THE FRONTEND
# ==========================================
# Open http://127.0.0.1:8000/ to use the app. Serving the pages from the same
# server means one HTTPS tunnel is enough for phones (GPS needs HTTPS).
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
