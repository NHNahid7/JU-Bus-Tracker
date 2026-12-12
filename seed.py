from backend.database import SessionLocal, engine
from backend.models import Base, User, Staff, BusSchedule, Notification
from backend.crud import pwd_context
from datetime import datetime, timezone

# ==========================================
# 0. RESET DATABASE SCHEMA
# ==========================================
print("⏳ Dropping old tables to fix schema mismatches...")
Base.metadata.drop_all(bind=engine)

print("⏳ Creating fresh tables with the latest models...")
Base.metadata.create_all(bind=engine)

db = SessionLocal()
print("✅ Database reset complete!\n")

# ==========================================
# 1. CREATE SAMPLE USERS
# ==========================================
users = [
    {
        "email": "student1@juniv.edu",
        "password": "password123",
        "role": "student"
    },
    {
        "email": "student2@juniv.edu",
        "password": "password123",
        "role": "student"
    },
    {
        "email": "admin@juniv.edu",
        "password": "admin123",
        "role": "admin"
    }
]

user_objects = []
for user_data in users:
    user = User(
        email=user_data["email"],
        password_hash=pwd_context.hash(user_data["password"]),
        role=user_data["role"]
    )
    db.add(user)
    user_objects.append(user)

db.commit()
print("✅ Created 3 sample users (2 students + 1 admin)...")

# ==========================================
# 2. CREATE STAFF MEMBERS
# ==========================================
staff_members = [
    {"name": "Ahmed Khan", "mobile_number": "01712345671", "route_destination": "Uttara"},
    {"name": "Fatima Rahman", "mobile_number": "01712345672", "route_destination": "Mirpur"},
    {"name": "Muhammad Ali", "mobile_number": "01712345673", "route_destination": "Bangobazar"},
    {"name": "Zainab Hassan", "mobile_number": "01712345674", "route_destination": "Chandra"}
]

staff_objects = []
for staff_data in staff_members:
    staff = Staff(
        name=staff_data["name"],
        mobile_number=staff_data["mobile_number"],
        route_destination=staff_data["route_destination"],
        role="driver"
    )
    db.add(staff)
    staff_objects.append(staff)

db.commit()
print("✅ Created 4 staff members...")

# ==========================================
# 2b. CREATE DRIVER LOGINS (one per staff member)
# ==========================================
driver_logins = [
    ("driver.uttara@juniv.edu", staff_objects[0]),
    ("driver.mirpur@juniv.edu", staff_objects[1]),
    ("driver.bangobazar@juniv.edu", staff_objects[2]),
    ("driver.chandra@juniv.edu", staff_objects[3]),
]
for email, staff in driver_logins:
    db.add(User(
        email=email,
        password_hash=pwd_context.hash("driver123"),
        role="driver",
        staff_id=staff.id,
    ))
db.commit()
print("✅ Created 4 driver logins...")

# ==========================================
# 3. CREATE BUS SCHEDULES
# ==========================================
schedules = [
    # Uttara Routes (Student)
    {
        "type": "student",
        "destination": "Uttara",
        "departure_time": "5:00 PM",
        "details": "Auditorium to Uttara Sheora Bridge via Nabinagar",
        "staff_id": staff_objects[0].id  # Ahmed Khan
    },
    {
        "type": "student",
        "destination": "Uttara",
        "departure_time": "7:30 AM",
        "details": "Uttara Sheora Bridge to Campus via Nabinagar",
        "staff_id": staff_objects[0].id
    },
    
    # Mirpur Routes
    {
        "type": "student",
        "destination": "Mirpur",
        "departure_time": "4:30 PM",
        "details": "Transport Chottor to Mirpur via Gabtoli",
        "staff_id": staff_objects[1].id  # Fatima Rahman
    },
    {
        "type": "student",
        "destination": "Mirpur",
        "departure_time": "8:00 AM",
        "details": "Mirpur to Campus via Gabtoli",
        "staff_id": staff_objects[1].id
    },
    
    # Bangobazar Routes
    {
        "type": "student",
        "destination": "Bangobazar",
        "departure_time": "3:05 PM",
        "details": "Transport Chottor to Bangobazar via Science Lab",
        "staff_id": staff_objects[2].id  # Muhammad Ali
    },
    {
        "type": "teacher",
        "destination": "Bangobazar",
        "departure_time": "7:00 AM",
        "details": "Bangobazar to Campus via Shahbagh",
        "staff_id": staff_objects[2].id
    },
    
    # Chandra Routes
    {
        "type": "student",
        "destination": "Chandra",
        "departure_time": "3:05 PM",
        "details": "Auditorium to Chandra via Nabinagar",
        "staff_id": staff_objects[3].id  # Zainab Hassan
    },
    {
        "type": "teacher",
        "destination": "Chandra",
        "departure_time": "7:45 AM",
        "details": "Chandra to Campus via Nabinagar",
        "staff_id": staff_objects[3].id
    }
]

for schedule_data in schedules:
    schedule = BusSchedule(**schedule_data)
    db.add(schedule)

db.commit()
print("✅ Created 8 bus schedules...")

# ==========================================
# 4. CREATE SAMPLE NOTIFICATIONS
# ==========================================
notifications = [
    {
        "title": "Bus Schedule Update",
        "message": "The bus to Uttara has been rescheduled to 5:30 PM due to traffic conditions."
    },
    {
        "title": "Maintenance Notice",
        "message": "Bus service to Mirpur will be temporarily suspended on Friday for maintenance."
    },
    {
        "title": "New Route Available",
        "message": "A new express route to Bangobazar is now available on weekends."
    }
]

for notif_data in notifications:
    notif = Notification(
        title=notif_data["title"],
        message=notif_data["message"],
        date=datetime.now(timezone.utc)
    )
    db.add(notif)

db.commit()
print("✅ Created 3 sample notifications...")

db.close()
print("\n" + "="*50)
print("✅ DATABASE SEEDING COMPLETED SUCCESSFULLY!")
print("="*50)
print("\nSample Credentials:")
print("  Student: student1@juniv.edu / password123")
print("  Admin:   admin@juniv.edu / admin123")
print("  Driver:  driver.uttara@juniv.edu / driver123  (also .mirpur, .bangobazar, .chandra)")
print("\nRoutes Available: Uttara | Mirpur | Bangobazar | Chandra")
print("="*50)
