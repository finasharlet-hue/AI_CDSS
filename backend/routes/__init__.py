"""Routes package initialization"""
from flask import Blueprint

# Create blueprints
auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')
patients_bp = Blueprint('patients', __name__, url_prefix='/api/patients')
diagnosis_bp = Blueprint('diagnosis', __name__, url_prefix='/api/diagnosis')

# Import route handlers
from . import auth, patients, diagnosis

__all__ = ['auth_bp', 'patients_bp', 'diagnosis_bp']
