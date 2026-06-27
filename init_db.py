import os
from database import engine, Base
from database.models import Applicant, Email, Reply, Decision

def init_database():
    """Create all tables in the SQLite database."""
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully!")

if __name__ == "__main__":
    init_database()
