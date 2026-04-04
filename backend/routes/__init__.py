"""Routes package initialization"""
from flask import Blueprint

# Create blueprints
patients_bp = Blueprint('patients', __name__, url_prefix='/api/patients')
diagnosis_bp = Blueprint('diagnosis', __name__, url_prefix='/api/diagnosis')

# Import route handlers
from . import patients, diagnosis

__all__ = ['patients_bp', 'diagnosis_bp']
