import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session, declarative_base
from dotenv import load_dotenv

load_dotenv()

# Database setup
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///instance/clausewise.db")
if DATABASE_URL.startswith("sqlite:///"):
    # Ensure instance folder exists for sqlite
    os.makedirs("instance", exist_ok=True)

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {})
db_session = scoped_session(sessionmaker(autocommit=False, autoflush=False, bind=engine))

Base = declarative_base()
Base.query = db_session.query_property()

def init_db():
    # Import models here to ensure they are registered with Base
    import models
    Base.metadata.create_all(bind=engine)
