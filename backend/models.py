"""SQLAlchemy ORM models for CDSS"""
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
import uuid
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

def calculate_age(dob):
    """Calculate age from date of birth"""
    if not dob:
        return None
    today = datetime.today().date()
    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    return age

class Patient(db.Model):
    """Patient model"""
    __tablename__ = 'patients'
    
    registration_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(255), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(50), nullable=True)
    nid = db.Column(db.String(100), nullable=True, unique=True)
    phone = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(120), nullable=True)
    address = db.Column(db.String(255), nullable=True)
    emergency_contact = db.Column(db.String(255), nullable=True)
    insurance = db.Column(db.String(100), nullable=True)
    blood_type = db.Column(db.String(10), nullable=True)
    allergies = db.Column(db.Text, nullable=True)
    genetic_condition = db.Column(db.Text, nullable=True)
    past_diagnosis = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), nullable=True)
    registered_date = db.Column(db.DateTime, default=datetime.utcnow)
    updated_date = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    diagnoses = db.relationship('Diagnosis', backref='patient', lazy=True, cascade='all, delete-orphan')
    
    @property
    def age(self):
        """Calculate age from DOB"""
        return calculate_age(self.date_of_birth)
    
    def to_dict(self, include_diagnoses=False):
        """Convert to dictionary"""
        data = {
            'registration_id': self.registration_id,
            'name': self.name,
            'date_of_birth': self.date_of_birth.isoformat() if self.date_of_birth else None,
            'age': self.age,
            'gender': self.gender,
            'nid': self.nid,
            'phone': self.phone,
            'email': self.email,
            'address': self.address,
            'emergency_contact': self.emergency_contact,
            'insurance': self.insurance,
            'blood_type': self.blood_type,
            'allergies': self.allergies,
            'genetic_condition': self.genetic_condition,
            'past_diagnosis': self.past_diagnosis,
            'status': self.status,
            'registered_date': self.registered_date.isoformat() if self.registered_date else None,
        }
        if include_diagnoses:
            data['diagnoses'] = [d.to_dict() for d in self.diagnoses]
        return data


class Diagnosis(db.Model):
    """Diagnosis history model"""
    __tablename__ = 'diagnosis_history'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    registration_id = db.Column(db.Integer, db.ForeignKey('patients.registration_id'), nullable=False)
    patient_name = db.Column(db.String(255), nullable=True)
    disease = db.Column(db.String(255), nullable=False)
    confidence = db.Column(db.Float, nullable=False)
    risk_level = db.Column(db.String(50), nullable=True)
    symptoms = db.Column(db.Text, nullable=True)  # comma-separated or JSON
    treatment_recommendation = db.Column(db.Text, nullable=True)
    medication = db.Column(db.Text, nullable=True)
    clinical_notes = db.Column(db.Text, nullable=True)
    diagnosis_date = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'registration_id': self.registration_id,
            'patient_name': self.patient_name,
            'disease': self.disease,
            'confidence': self.confidence,
            'risk_level': self.risk_level,
            'symptoms': self.symptoms,
            'treatment_recommendation': self.treatment_recommendation,
            'medication': self.medication,
            'clinical_notes': self.clinical_notes,
            'diagnosis_date': self.diagnosis_date.isoformat() if self.diagnosis_date else None,
        }


class Treatment(db.Model):
    """Treatment guidelines database model"""
    __tablename__ = 'treatments'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    disease_name = db.Column(db.String(255), nullable=False, unique=True)
    description = db.Column(db.Text, nullable=True)
    treatment_recommendation = db.Column(db.Text, nullable=False)
    medications = db.Column(db.Text, nullable=False)  # JSON or comma-separated
    dosage = db.Column(db.Text, nullable=True)
    duration = db.Column(db.String(100), nullable=True)
    precautions = db.Column(db.Text, nullable=True)
    follow_up = db.Column(db.Text, nullable=True)
    risk_level = db.Column(db.String(50), nullable=True)  # LOW, MEDIUM, HIGH, CRITICAL
    created_date = db.Column(db.DateTime, default=datetime.utcnow)
    updated_date = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'disease_name': self.disease_name,
            'description': self.description,
            'treatment_recommendation': self.treatment_recommendation,
            'medications': self.medications,
            'dosage': self.dosage,
            'duration': self.duration,
            'precautions': self.precautions,
            'follow_up': self.follow_up,
            'risk_level': self.risk_level,
        }


class User(db.Model):
    """User authentication model"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False, default='clinical')  # 'admin' or 'clinical'
    full_name = db.Column(db.String(255), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_date = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime, nullable=True)
    
    def set_password(self, password):
        """Hash and set password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Verify password"""
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'full_name': self.full_name,
            'is_active': self.is_active,
            'created_date': self.created_date.isoformat() if self.created_date else None,
            'last_login': self.last_login.isoformat() if self.last_login else None,
        }
