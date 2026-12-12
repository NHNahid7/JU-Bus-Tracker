import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Read settings from a local .env file (never commit .env — see .env.example)
load_dotenv()

# Format: mysql+pymysql://USER:PASSWORD@HOST/DB_NAME
SQLALCHEMY_DATABASE_URL = os.getenv(
    "DATABASE_URL", "mysql+pymysql://root@localhost/ju_transport"
)

engine_kwargs = {"echo": False}
if SQLALCHEMY_DATABASE_URL.startswith("sqlite"):
    # Lets the dev server use SQLite from multiple threads (handy for quick tests)
    engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    engine_kwargs["pool_recycle"] = 3600

engine = create_engine(SQLALCHEMY_DATABASE_URL, **engine_kwargs)

# Create a SessionLocal class for database operations
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for our models to inherit from
Base = declarative_base()


# Dependency to get the DB session for each request
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
