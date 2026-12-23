"""Routes package initialization"""
from flask import Blueprint

# Create blueprints
auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')
patients_bp = Blueprint('patients', __name__, url_prefix='/api/patients')
diagnosis_bp = Blueprint('diagnosis', __name__, url_prefix='/api/diagnosis')
reports_bp = Blueprint('reports', __name__, url_prefix='/api/reports')

# Import route handlers
from . import auth, patients, diagnosis, reports

__all__ = ['auth_bp', 'patients_bp', 'diagnosis_bp', 'reports_bp']
