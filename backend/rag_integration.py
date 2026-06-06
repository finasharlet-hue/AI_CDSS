"""Integration module for Medical RAG and PDF report generation"""
import os
import sys
import subprocess
from datetime import datetime
from pathlib import Path
import tempfile
import json
import logging
import time

# Add project root to path for imports
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from query import query, get_rag_resources

logger = logging.getLogger(__name__)

def warmup_rag():
    """Warm up RAG resources by loading models"""
    try:
        logger.info("Warming up RAG resources...")
        get_rag_resources()
        logger.info("RAG resources warmed up successfully.")
    except Exception as e:
        logger.error(f"Error warming up RAG: {e}")

def get_rag_output_for_disease(disease_name: str) -> str:
    """
    Query the Medical RAG system for a specific disease.
    Uses the query module directly for efficiency.
    """
    try:
        logger.info(f"Querying RAG for: {disease_name}")
        # Use the query module directly with retry logic
        attempt = 0
        max_attempts = 3
        base_delay = 4  # Start with 4 seconds between retries
        while attempt < max_attempts:
            try:
                result = query(disease_name)
                if result:
                    return result
            except Exception as e:
                attempt += 1
                if attempt < max_attempts:
                    delay = base_delay * (attempt)  # 4s, 8s, 12s
                    logger.warning(f"RAG query attempt {attempt} failed: {e}. Retrying in {delay}s...")
                    time.sleep(delay)
                else:
                    raise
        return f"Could not retrieve information for {disease_name}"
    except Exception as e:
        logger.error(f"Error querying RAG for {disease_name}: {str(e)}")
        return f"Error querying RAG for {disease_name}: {str(e)}"


def generate_clinical_report_info(disease_name: str) -> dict:
    """
    Get structured information for a disease using RAG.
    Parses the structured output from query.py.
    """
    rag_text = get_rag_output_for_disease(disease_name)
    
    info = {
        "disease": disease_name,
        "introduction": "",
        "diagnosis": "",
        "treatment": "",
        "medication": "",
        "raw_text": rag_text
    }
    
    if "Error" in rag_text or "No relevant information" in rag_text:
        return info
        
    # Simple parsing of the structured response
    current_section = None
    for line in rag_text.split('\n'):
        line = line.strip()
        if not line: continue
        
        # Strip markdown symbols like # or *
        clean_line = line.replace("#", "").replace("*", "").strip()
        
        if clean_line.lower().startswith("disease:"):
            info["disease"] = clean_line.split(":", 1)[1].strip()
        elif "introduction" in clean_line.lower() and "pathophysiology" in clean_line.lower():
            current_section = "introduction"
            info["introduction"] = clean_line.split(":", 1)[1].strip() if ":" in clean_line else ""
        elif "diagnosis" in clean_line.lower():
            current_section = "diagnosis"
            info["diagnosis"] = clean_line.split(":", 1)[1].strip() if ":" in clean_line else ""
        elif "treatment" in clean_line.lower():
            current_section = "treatment"
            info["treatment"] = clean_line.split(":", 1)[1].strip() if ":" in clean_line else ""
        elif "medication" in clean_line.lower() or "drugs" in clean_line.lower():
            current_section = "medication"
            info["medication"] = clean_line.split(":", 1)[1].strip() if ":" in clean_line else ""
        elif clean_line.startswith("-") and current_section:
            # Append to current section if it's a list item
            info[current_section] += "\n" + clean_line
        elif current_section:
            # Append to current section if it's a continuation line
            info[current_section] += " " + clean_line

    return info


def generate_clinical_report(
    patient_data: dict,
    predicted_diseases: list,
    symptoms: str,
    clinical_notes: str = "",
) -> str:
    """
    Generate a comprehensive clinical PDF report for predicted diseases.
    Runs the PDF generation as a subprocess to avoid import issues.
    """
    rag_outputs = []
    for i, disease in enumerate(predicted_diseases):
        if i > 0:
            # Delay between queries to respect rate limits
            logger.info(f"Delaying before querying {disease} (query {i+1}/{len(predicted_diseases)})...")
            time.sleep(5)  # Increased from 2 to 5 seconds
        
        logger.info(f"Querying RAG for disease {i+1}/{len(predicted_diseases)}: {disease}")
        rag_output = get_rag_output_for_disease(disease)
        if rag_output:
            rag_outputs.append(rag_output)
            logger.info(f"Successfully retrieved {len(rag_output)} characters for {disease}")
        else:
            logger.warning(f"Empty output for {disease}")
            rag_outputs.append(f"Limited information available for {disease}")
    
    patient_info = {
        "last_name": patient_data.get("last_name", ""),
        "first_name": patient_data.get("first_name", ""),
        "gender": patient_data.get("gender", ""),
        "dob": patient_data.get("dob_display", ""),
        "age": patient_data.get("age", ""),
        "nid": patient_data.get("nid", ""),
        "phone": patient_data.get("phone", ""),
        "email": patient_data.get("email", ""),
        "address": patient_data.get("address", ""),
        "emergency_contact": patient_data.get("emergency_contact", ""),
        "insurance": patient_data.get("insurance", ""),
        "blood_type": patient_data.get("blood_type", ""),
        "allergies": patient_data.get("allergies", ""),
        "genetic_condition": patient_data.get("genetic_condition", ""),
        "past_diagnosis": patient_data.get("past_diagnosis", ""),
        "patient_ref": f"PT{patient_data.get('registration_id', '0000')}",
        "clinician": patient_data.get("clinician", "AI System"),
        "department": patient_data.get("department", "Clinical AI"),
        "facility": patient_data.get("facility", "CDSS Platform"),
        "visit_date": datetime.now().strftime("%d %b %Y"),
        "date": datetime.now().strftime("%d %b %Y, %H:%M"),
    }
    
    reports_dir = project_root / "reports"
    os.makedirs(str(reports_dir), exist_ok=True)
    
    output_filename = f"cdss_report_PT{patient_data.get('registration_id', 'draft')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    output_path = str(reports_dir / output_filename)
    
    generation_script = project_root / "generate_pdf_subprocess.py"
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump({
            'disease_outputs': rag_outputs,
            'disease_names': predicted_diseases,
            'output_path': output_path,
            'patient_info': patient_info,
        }, f)
        temp_file = f.name
    
    try:
        logger.info(f"Starting PDF generation subprocess for {output_filename}")
        result = subprocess.run(
            [sys.executable, str(generation_script), temp_file],
            capture_output=True,
            text=True,
            timeout=300,
            cwd=str(project_root)
        )
        
        if result.returncode == 0 and os.path.exists(output_path):
            logger.info(f"PDF successfully generated: {output_path}")
            return output_path
        else:
            logger.error(f"PDF generation failed: {result.stderr}")
            raise Exception(f"PDF generation failed: {result.stderr}")
    except subprocess.TimeoutExpired:
        logger.error("PDF generation subprocess timed out")
        raise Exception("PDF generation timed out")
    finally:
        if os.path.exists(temp_file):
            os.remove(temp_file)