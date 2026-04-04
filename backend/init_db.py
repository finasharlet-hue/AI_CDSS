"""Initialize SQLite database with schema"""
import os
import sys
from pathlib import Path
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Float, Text
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime

# Create database path
db_path = os.path.join(os.path.dirname(__file__), '..', 'cdss.db')
db_url = f'sqlite:///{db_path}'

# Create base for declarative models
Base = declarative_base()

# Define models manually to avoid circular imports
class Patient(Base):
    __tablename__ = 'patient'
    
    id = Column(Integer, primary_key=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    age = Column(Integer)
    gender = Column(String(10))
    email = Column(String(120), unique=True)
    phone = Column(String(20))
    created_at = Column(DateTime, default=datetime.utcnow)

class Diagnosis(Base):
    __tablename__ = 'diagnosis'
    
    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, nullable=False)
    disease = Column(String(200), nullable=False)
    confidence = Column(Float)
    risk_level = Column(String(50))
    symptoms = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

def init_database():
    """Create database and tables"""
    try:
        # Create engine
        engine = create_engine(db_url, echo=False)
        
        # Drop all existing tables (start fresh)
        Base.metadata.drop_all(engine)
        
        # Create all tables
        Base.metadata.create_all(engine)
        
        print(f"Database initialized successfully!")
        print(f"Database location: {db_path}")
        print(f"Tables created: patient, diagnosis")
        
    except Exception as e:
        print(f"✗ Error initializing database: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    init_database()
