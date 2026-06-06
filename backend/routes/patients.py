"""Patient registration and management routes"""
from flask import request, jsonify, current_app
from datetime import datetime
from . import patients_bp
from ..models import db, Patient, User
from .auth import get_token_from_request, verify_token

@patients_bp.route('', methods=['POST'])
def register_patient():
    """Register a new patient (clinical staff only)"""
    try:
        # Check authorization - clinical staff can register patients
        token = get_token_from_request()
        if not token:
            return jsonify({'error': 'No token provided'}), 401
        
        payload = verify_token(token)
        if not payload or payload.get('role') != 'clinical':
            return jsonify({'error': 'Unauthorized: Clinical staff access required'}), 403
        
        data = request.get_json()
        
        # Validation
        if not data.get('name'):
            return jsonify({'error': 'Patient name is required'}), 400
        
        if not data.get('date_of_birth'):
            return jsonify({'error': 'Date of birth is required'}), 400
        
        # Parse date
        try:
            dob = datetime.strptime(data['date_of_birth'], '%Y-%m-%d').date()
        except:
            return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
        
        # Check for duplicate NID
        if data.get('nid'):
            existing = Patient.query.filter_by(nid=data['nid']).first()
            if existing:
                return jsonify({'error': 'Patient with this NID already exists'}), 400
        
        # Create patient
        patient = Patient(
            name=data['name'],
            date_of_birth=dob,
            gender=data.get('gender'),
            nid=data.get('nid'),
            phone=data.get('phone'),
            email=data.get('email'),
            address=data.get('address'),
            emergency_contact=data.get('emergency_contact'),
            insurance=data.get('insurance'),
            blood_type=data.get('blood_type'),
            allergies=data.get('allergies'),
            genetic_condition=data.get('genetic_condition'),
            past_diagnosis=data.get('past_diagnosis'),
            status=data.get('status', 'Outpatient')
        )
        
        db.session.add(patient)
        db.session.commit()
        
        return jsonify({
            'message': 'Patient registered successfully',
            'patient': patient.to_dict()
        }), 201
    
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Patient registration error: {e}')
        return jsonify({'error': str(e)}), 500

@patients_bp.route('/<int:reg_id>', methods=['GET'])
def get_patient(reg_id):
    """Get patient by registration ID (clinical staff only - confidential)"""
    try:
        # Check authorization - ONLY clinical staff can view patient records
        token = get_token_from_request()
        if not token:
            return jsonify({'error': 'No token provided'}), 401
        
        payload = verify_token(token)
        if not payload or payload.get('role') != 'clinical':
            return jsonify({'error': 'Unauthorized: Clinical staff access required. Patient records are confidential'}), 403
        
        patient = Patient.query.get(reg_id)
        
        if not patient:
            return jsonify({'error': 'Patient not found'}), 404
        
        return jsonify(patient.to_dict(include_diagnoses=True)), 200
    
    except Exception as e:
        current_app.logger.error(f'Error retrieving patient: {e}')
        return jsonify({'error': str(e)}), 500

@patients_bp.route('', methods=['GET'])
def list_patients():
    """Get all patients with pagination (clinical staff only - confidential)"""
    try:
        # Check authorization - ONLY clinical staff can view patient lists
        token = get_token_from_request()
        if not token:
            return jsonify({'error': 'No token provided'}), 401
        
        payload = verify_token(token)
        if not payload or payload.get('role') != 'clinical':
            return jsonify({'error': 'Unauthorized: Clinical staff access required. Patient records are confidential'}), 403
        
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        paginated = Patient.query.paginate(page=page, per_page=per_page)
        
        return jsonify({
            'total': paginated.total,
            'pages': paginated.pages,
            'current_page': page,
            'patients': [p.to_dict() for p in paginated.items]
        }), 200
    
    except Exception as e:
        current_app.logger.error(f'Error listing patients: {e}')
        return jsonify({'error': str(e)}), 500

@patients_bp.route('/<int:reg_id>', methods=['PUT'])
def update_patient(reg_id):
    """Update patient information"""
    try:
        patient = Patient.query.get(reg_id)
        
        if not patient:
            return jsonify({'error': 'Patient not found'}), 404
        
        data = request.get_json()
        
        # Update fields
        if 'name' in data:
            patient.name = data['name']
        if 'phone' in data:
            patient.phone = data['phone']
        if 'email' in data:
            patient.email = data['email']
        if 'address' in data:
            patient.address = data['address']
        if 'emergency_contact' in data:
            patient.emergency_contact = data['emergency_contact']
        if 'allergies' in data:
            patient.allergies = data['allergies']
        if 'genetic_condition' in data:
            patient.genetic_condition = data['genetic_condition']
        if 'status' in data:
            patient.status = data['status']
        
        db.session.commit()
        
        return jsonify({
            'message': 'Patient updated successfully',
            'patient': patient.to_dict()
        }), 200
    
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Patient update error: {e}')
        return jsonify({'error': str(e)}), 500

@patients_bp.route('/search/by-name', methods=['GET'])
def search_patients_by_name():
    """Search patients by name (clinical staff only - confidential)"""
    try:
        # Check authorization
        token = get_token_from_request()
        if not token:
            return jsonify({'error': 'No token provided'}), 401
        
        payload = verify_token(token)
        if not payload or payload.get('role') != 'clinical':
            return jsonify({'error': 'Unauthorized: Clinical staff access required'}), 403
        
        query_str = request.args.get('q', '').strip()
        if not query_str or len(query_str) < 2:
            return jsonify({
                'patients': [],
                'message': 'Query must be at least 2 characters'
            }), 200
        
        # Case-insensitive search by patient name
        patients = Patient.query.filter(
            Patient.name.ilike(f'%{query_str}%')
        ).limit(10).all()
        
        current_app.logger.info(f'Search for "{query_str}" returned {len(patients)} results')
        
        return jsonify({
            'patients': [p.to_dict() for p in patients],
            'total': len(patients),
            'query': query_str  # Debug: show what we searched for
        }), 200
    
    except Exception as e:
        current_app.logger.error(f'Error searching patients by name: {e}')
        return jsonify({'error': str(e)}), 500

@patients_bp.route('/<int:reg_id>', methods=['DELETE'])
def delete_patient(reg_id):
    """Delete a patient"""
    try:
        patient = Patient.query.get(reg_id)
        
        if not patient:
            return jsonify({'error': 'Patient not found'}), 404
        
        db.session.delete(patient)
        db.session.commit()
        
        return jsonify({'message': 'Patient deleted successfully'}), 200
    
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Patient deletion error: {e}')
        return jsonify({'error': str(e)}), 500
