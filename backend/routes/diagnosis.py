"""Diagnosis prediction and history routes"""
import os
from flask import request, jsonify, current_app, send_file
from datetime import datetime
from . import diagnosis_bp
from ..models import db, Patient, Diagnosis
from ..ml_engine import get_engine
from ..rag_integration import generate_clinical_report, generate_clinical_report_info

TREATMENTS = {
    "Malaria": {"treatment": "Immediate antimalarial therapy", "medication": "Artemisinin-based combination therapy (ACT)"},
    "Typhoid": {"treatment": "Antibiotic treatment and hydration", "medication": "Ciprofloxacin or Azithromycin"},
    "Flu": {"treatment": "Rest and fluids", "medication": "Paracetamol and antiviral medication"},
    "Pneumonia": {"treatment": "Hospital evaluation and antibiotics", "medication": "Amoxicillin or Azithromycin"},
    "Healthy": {"treatment": "No treatment needed", "medication": "None"},
}

@diagnosis_bp.route('/predict', methods=['POST'])
def predict_diagnosis():
    """Predict diagnosis from symptoms - returns top 5 predictions"""
    try:
        data = request.get_json()
        
        # Validate input
        if not data.get('registration_id'):
            return jsonify({'error': 'Registration ID is required'}), 400
        
        if not data.get('symptoms'):
            return jsonify({'error': 'Symptoms are required'}), 400
        
        # Get patient
        patient = Patient.query.get(data['registration_id'])
        if not patient:
            return jsonify({'error': 'Patient not found'}), 404
        
        # Parse symptoms
        engine = get_engine()
        if not engine:
            return jsonify({'error': 'ML engine not initialized'}), 500
        
        # Convert symptoms text to dictionary
        symptoms_dict = engine.parse_symptoms_from_text(data['symptoms'])
        
        # Get top 5 predictions
        k = data.get('top_k', 5)  # Allow client to specify number of predictions
        top_predictions = engine.predict_top_k(symptoms_dict, k=k)
        
        if not top_predictions:
            return jsonify({'error': 'Could not generate predictions'}), 500
        
        # Use RAG to get detailed treatment info for the primary (top) diagnosis
        primary_diagnosis = top_predictions[0]
        disease = primary_diagnosis['disease']
        
        # Fetch detailed info from RAG
        rag_info = generate_clinical_report_info(disease)
        
        # Get treatment info (either from RAG or fallback to hardcoded)
        treatment_info = {
            "treatment": rag_info.get('treatment', TREATMENTS.get(disease, {}).get('treatment', 'Consult specialist')),
            "medication": rag_info.get('medication', TREATMENTS.get(disease, {}).get('medication', 'As prescribed'))
        }
        
        # Save top 3 diagnoses to database for history
        saved_records = []
        for i, pred in enumerate(top_predictions[:3]):
            diag_record = Diagnosis(
                registration_id=data['registration_id'],
                patient_name=patient.name,
                disease=pred['disease'],
                confidence=pred['confidence'],
                risk_level=pred['risk_level'],
                symptoms=data.get('symptoms'),
                treatment_recommendation=treatment_info.get('treatment') if i == 0 else "See primary diagnosis",
                medication=treatment_info.get('medication') if i == 0 else "See primary diagnosis",
                clinical_notes=data.get('clinical_notes'),
                diagnosis_date=datetime.utcnow()
            )
            db.session.add(diag_record)
            saved_records.append(diag_record)
            
        db.session.commit()
        
        # Return all top predictions to client
        return jsonify({
            'primary_diagnosis': primary_diagnosis,
            'differential_diagnoses': top_predictions[1:],  # All except the primary
            'all_predictions': top_predictions,  # All predictions
            'treatment': treatment_info,
            'rag_details': rag_info,
            'diagnosis_record': saved_records[0].to_dict(),
            'message': 'Diagnosis recorded successfully with RAG enhancement'
        }), 201
    
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Prediction error: {e}')
        return jsonify({'error': str(e)}), 500

@diagnosis_bp.route('/patient/<int:reg_id>', methods=['GET'])
def get_patient_diagnoses(reg_id):
    """Get all diagnoses for a patient"""
    try:
        patient = Patient.query.get(reg_id)
        
        if not patient:
            return jsonify({'error': 'Patient not found'}), 404
        
        diagnoses = Diagnosis.query.filter_by(registration_id=reg_id).order_by(Diagnosis.diagnosis_date.desc()).all()
        
        return jsonify({
            'patient_id': reg_id,
            'patient_name': patient.name,
            'diagnosis_count': len(diagnoses),
            'diagnoses': [d.to_dict() for d in diagnoses]
        }), 200
    
    except Exception as e:
        current_app.logger.error(f'Error retrieving diagnoses: {e}')
        return jsonify({'error': str(e)}), 500


@diagnosis_bp.route('/symptoms/search', methods=['GET'])
def search_symptoms():
    """Search for symptoms by text input (for autocomplete)"""
    try:
        query = request.args.get('q', '').strip().lower()
        
        if not query or len(query) < 2:
            return jsonify({'symptoms': []}), 200
        
        # Get the ML engine to access available symptoms
        engine = get_engine()
        if not engine:
            return jsonify({'error': 'ML engine not initialized'}), 500
        
        # Get all available symptoms
        all_symptoms = engine.get_symptoms()
        
        # Filter symptoms that match the query (case-insensitive substring match)
        matches = [s for s in all_symptoms if query in s.lower()]
        
        # Sort by relevance (symptoms starting with query first, then others)
        matches.sort(key=lambda s: (not s.lower().startswith(query), s))
        
        # Return top 10 matches
        return jsonify({
            'query': query,
            'symptoms': matches[:10],
            'total_matches': len(matches)
        }), 200
    
    except Exception as e:
        current_app.logger.error(f'Symptom search error: {e}')
        return jsonify({'error': str(e)}), 500

@diagnosis_bp.route('/<int:diag_id>', methods=['GET'])
def get_diagnosis(diag_id):
    """Get specific diagnosis record"""
    try:
        diagnosis = Diagnosis.query.get(diag_id)
        
        if not diagnosis:
            return jsonify({'error': 'Diagnosis record not found'}), 404
        
        return jsonify(diagnosis.to_dict()), 200
    
    except Exception as e:
        current_app.logger.error(f'Error retrieving diagnosis: {e}')
        return jsonify({'error': str(e)}), 500

def _group_analyses(rows):
    """Group diagnosis rows that were saved together by one analysis."""
    groups = []
    ordered = sorted(rows, key=lambda r: r.diagnosis_date or datetime.min)
    for row in ordered:
        if groups:
            group = groups[-1]
            last = group[-1]
            same_patient = row.registration_id == last.registration_id
            same_symptoms = (row.symptoms or '') == (last.symptoms or '')
            close_in_time = (
                row.diagnosis_date and last.diagnosis_date
                and abs((row.diagnosis_date - last.diagnosis_date).total_seconds()) <= 10
            )
            if same_patient and same_symptoms and close_in_time:
                group.append(row)
                continue
        groups.append([row])
    return groups


@diagnosis_bp.route('', methods=['GET'])
def list_diagnoses():
    """Get all diagnoses with pagination"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        paginated = Diagnosis.query.order_by(Diagnosis.diagnosis_date.desc()).paginate(page=page, per_page=per_page)

        # Summary counts across the full history (not only this page)
        all_rows = Diagnosis.query.all()
        analysis_total = len(_group_analyses(all_rows))
        critical_total = sum(
            1 for row in all_rows if (row.risk_level or '').upper() == 'CRITICAL'
        )
        
        return jsonify({
            'total': paginated.total,
            'pages': paginated.pages,
            'current_page': page,
            'diagnoses': [d.to_dict() for d in paginated.items],
            'analysis_total': analysis_total,
            'critical_total': critical_total
        }), 200
    
    except Exception as e:
        current_app.logger.error(f'Error listing diagnoses: {e}')
        return jsonify({'error': str(e)}), 500

@diagnosis_bp.route('/symptoms', methods=['GET'])
def get_symptoms():
    """Get available symptoms for prediction"""
    try:
        engine = get_engine()
        if not engine:
            return jsonify({'error': 'ML engine not initialized'}), 500
        
        symptoms = engine.get_symptoms()
        
        return jsonify({
            'total_symptoms': len(symptoms),
            'symptoms': symptoms
        }), 200
    
    except Exception as e:
        current_app.logger.error(f'Error retrieving symptoms: {e}')
        return jsonify({'error': str(e)}), 500


@diagnosis_bp.route('/generate-report', methods=['POST'])
def generate_report_pdf():
    """
    Generate a clinical PDF report for the top 3 predicted diseases.
    Queries the Medical RAG system for each disease and includes patient details.
    """
    try:
        data = request.get_json()
        
        if not data.get('registration_id'):
            return jsonify({'error': 'Registration ID is required'}), 400
        
        if not data.get('predicted_diseases') or len(data['predicted_diseases']) == 0:
            return jsonify({'error': 'At least one predicted disease is required'}), 400
        
        patient = Patient.query.get(data['registration_id'])
        if not patient:
            return jsonify({'error': 'Patient not found'}), 404
        
        predicted_diseases = data['predicted_diseases'][:3]
        
        patient_data = {
            "registration_id": patient.registration_id,
            "first_name": patient.name.split()[0] if patient.name and ' ' in patient.name else patient.name,
            "last_name": " ".join(patient.name.split()[1:]) if patient.name and ' ' in patient.name else "",
            "gender": patient.gender or "Not specified",
            "dob_display": patient.date_of_birth.strftime("%d %b %Y") if patient.date_of_birth else "",
            "age": patient.age,
            "nid": patient.nid or "N/A",
            "phone": patient.phone or "N/A",
            "email": patient.email or "N/A",
            "address": patient.address or "N/A",
            "emergency_contact": patient.emergency_contact or "N/A",
            "insurance": patient.insurance or "N/A",
            "blood_type": patient.blood_type or "N/A",
            "allergies": patient.allergies or "None recorded",
            "genetic_condition": patient.genetic_condition or "None recorded",
            "past_diagnosis": patient.past_diagnosis or "None recorded",
            "clinician": "AI Clinical Support",
            "department": "Diagnostic AI",
            "facility": data.get('facility', 'CDSS Platform'),
            "symptoms": data.get('symptoms', 'See clinical assessment'),
            "clinical_notes": data.get('clinical_notes', ''),
        }
        
        symptoms = data.get('symptoms', 'See clinical assessment')
        clinical_notes = data.get('clinical_notes', '')
        
        pdf_path = generate_clinical_report(
            patient_data=patient_data,
            predicted_diseases=predicted_diseases,
            symptoms=symptoms,
            clinical_notes=clinical_notes,
        )
        
        if not pdf_path or not os.path.exists(pdf_path):
            return jsonify({'error': 'Failed to generate report'}), 500
        
        return send_file(
            pdf_path,
            mimetype='application/pdf',
            as_attachment=False
        ), 200
    
    except Exception as e:
        current_app.logger.error(f'Report generation error: {e}')
        return jsonify({'error': str(e)}), 500
