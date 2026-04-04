"""Integration module for Medical RAG and PDF report generation"""
import os
import sys
import subprocess
from datetime import datetime
from pathlib import Path
import tempfile
import json

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


def get_rag_output_for_disease(disease_name: str) -> str:
    """
    Query the Medical RAG system for a specific disease.
    Runs query.py as a subprocess to avoid import issues.
    Returns the structured RAG output.
    """
    try:
        query_script = project_root / "query.py"
        result = subprocess.run(
            [sys.executable, str(query_script), disease_name],
            capture_output=True,
            text=True,
            timeout=120,
            cwd=str(project_root)
        )
        
        if result.returncode == 0:
            return result.stdout.strip()
        else:
            return f"Error querying RAG for {disease_name}: {result.stderr}"
    except subprocess.TimeoutExpired:
        return f"RAG query timeout for {disease_name}"
    except Exception as e:
        return f"Error querying RAG for {disease_name}: {str(e)}"


def generate_clinical_report(
    patient_data: dict,
    predicted_diseases: list,
    symptoms: str,
    clinical_notes: str = "",
) -> str:
    """
    Generate a comprehensive clinical PDF report for predicted diseases.
    Runs the PDF generation as a subprocess to avoid import issues.
    
    Args:
        patient_data: Dictionary with patient registration info
        predicted_diseases: List of top 3 disease predictions (disease names)
        symptoms: Patient symptoms description
        clinical_notes: Additional clinical notes
    
    Returns:
        Path to generated PDF file
    """
    
    rag_outputs = []
    for disease in predicted_diseases:
        rag_output = get_rag_output_for_disease(disease)
        rag_outputs.append(rag_output)
    
    patient_info = {
        "family_name": patient_data.get("last_name", ""),
        "given_names": patient_data.get("first_name", ""),
        "gender": patient_data.get("gender", ""),
        "dob": patient_data.get("dob_display", ""),
        "country": patient_data.get("country", ""),
        "patient_ref": f"PT{patient_data.get('registration_id', '0000')}",
        "clinician": patient_data.get("clinician", "AI System"),
        "department": patient_data.get("department", "Clinical AI"),
        "facility": patient_data.get("facility", "CDSS Platform"),
        "visit_date": datetime.now().strftime("%d %b %Y"),
        "date": datetime.now().strftime("%d %b %Y, %H:%M"),
    }
    
    output_filename = f"cdss_report_PT{patient_data.get('registration_id', 'draft')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    output_path = os.path.join("reports", output_filename)
    
    os.makedirs("reports", exist_ok=True)
    
    generation_script = project_root / "generate_pdf_subprocess.py"
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump({
            'disease_outputs': rag_outputs,
            'output_path': output_path,
            'patient_info': patient_info,
        }, f)
        temp_file = f.name
    
    try:
        result = subprocess.run(
            [sys.executable, str(generation_script), temp_file],
            capture_output=True,
            text=True,
            timeout=300,
            cwd=str(project_root)
        )
        
        if result.returncode == 0 and os.path.exists(output_path):
            return output_path
        else:
            raise Exception(f"PDF generation failed: {result.stderr}")
    finally:
        if os.path.exists(temp_file):
            os.remove(temp_file)
