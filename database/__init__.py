from sqlalchemy.orm import declarative_base
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os
import sys

# Append root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config import config

# We use the default development config to get the database url
db_url = config['default'].DATABASE_URL

# Create the engine
engine = create_engine(db_url, echo=False)

# Create a configured "Session" class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create a Base class for our classes definitions
Base = declarative_base()

def get_db():
    """Utility function to get a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
