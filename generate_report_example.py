"""
Integration example: Using Random Forest predictions to generate Medical RAG reports

This script demonstrates the complete workflow:
1. Get top 3 disease predictions from Random Forest
2. Query Medical RAG for each disease
3. Generate comprehensive PDF report with patient info
"""

import sys
from pathlib import Path
from datetime import datetime

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from query import query as rag_query
from Generate_PDF_REport import generate_report


def generate_medical_report_from_predictions(
    patient_id,
    patient_name,
    gender,
    dob,
    country,
    top_3_diseases,
    symptoms,
    clinical_notes="",
):
    """
    Main function to generate a medical report from Random Forest predictions.
    
    Args:
        patient_id: Patient registration ID
        patient_name: Patient full name
        gender: Patient gender
        dob: Patient date of birth (as string)
        country: Patient country
        top_3_diseases: List of 3 disease names from Random Forest
        symptoms: Patient symptoms description
        clinical_notes: Additional clinical notes (optional)
    
    Returns:
        Path to generated PDF report
    """
    
    rag_outputs = []
    print(f"Processing {len(top_3_diseases)} diseases through Medical RAG...")
    
    for i, disease in enumerate(top_3_diseases, 1):
        print(f"  [{i}/3] Querying RAG for: {disease}")
        try:
            rag_output = rag_query(disease)
            rag_outputs.append(rag_output)
            print(f"        Successfully retrieved RAG output for {disease}")
        except Exception as e:
            print(f"        Warning: Error querying RAG for {disease}: {str(e)}")
            rag_outputs.append(f"Error: Could not retrieve information for {disease}")
    
    patient_info = {
        "family_name": patient_name.split()[-1] if patient_name else "",
        "given_names": " ".join(patient_name.split()[:-1]) if patient_name else "",
        "gender": gender,
        "dob": dob,
        "country": country,
        "patient_ref": f"PT{patient_id}",
        "clinician": "AI Clinical Support",
        "department": "Diagnostic AI",
        "facility": "CDSS Platform",
        "visit_date": datetime.now().strftime("%d %b %Y"),
        "date": datetime.now().strftime("%d %b %Y, %H:%M"),
    }
    
    output_filename = f"clinical_report_PT{patient_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    output_path = output_filename
    
    print(f"\nGenerating PDF report: {output_path}")
    pdf_path = generate_report(
        disease_outputs=rag_outputs,
        output_path=output_path,
        patient_info=patient_info,
    )
    
    print(f"Report generated successfully: {pdf_path}")
    return pdf_path


if __name__ == "__main__":
    example_top_3 = [
        "Type 2 Diabetes Mellitus",
        "Hypertension",
        "Obesity"
    ]
    
    patient_example = {
        "patient_id": 2026001,
        "patient_name": "John M. Smith",
        "gender": "Male",
        "dob": "15 Jan 1980",
        "country": "Kenya",
        "symptoms": "Fatigue, increased thirst, frequent urination, weight gain",
        "clinical_notes": "Patient reports recent sedentary lifestyle and family history of diabetes",
    }
    
    pdf_file = generate_medical_report_from_predictions(
        patient_id=patient_example["patient_id"],
        patient_name=patient_example["patient_name"],
        gender=patient_example["gender"],
        dob=patient_example["dob"],
        country=patient_example["country"],
        top_3_diseases=example_top_3,
        symptoms=patient_example["symptoms"],
        clinical_notes=patient_example["clinical_notes"],
    )
