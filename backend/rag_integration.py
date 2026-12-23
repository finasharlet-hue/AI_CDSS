"""Integration module for Medical RAG and PDF report generation"""
import os
import sys
import subprocess
from datetime import datetime
from pathlib import Path
import tempfile
import json
import logging
import re
import time

# Add project root to path for imports
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from query import query, get_rag_resources, retrieve_disease_report

logger = logging.getLogger(__name__)

# Cache LLM answers so repeated analyses of the same disease are instant
_LLM_CACHE = {}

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
    Uses the query module directly for efficiency and caches the answer.
    """
    cache_key = disease_name.strip().lower()
    if cache_key in _LLM_CACHE:
        logger.info(f"RAG cache hit for: {disease_name}")
        return _LLM_CACHE[cache_key]

    try:
        # Use the fast local StatPearls report unless the LLM is enabled
        if os.environ.get("ENABLE_LLM_RAG", "0") != "1":
            logger.info(f"Building local retrieval report for: {disease_name}")
            result = retrieve_disease_report(disease_name)
            if result:
                _LLM_CACHE[cache_key] = result
                return result

        logger.info(f"Querying RAG for: {disease_name}")
        # Use the query module directly with retry logic
        attempt = 0
        max_attempts = 3
        base_delay = 4  # Start with 4 seconds between retries
        while attempt < max_attempts:
            try:
                result = query(disease_name)
                if result:
                    _LLM_CACHE[cache_key] = result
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
        
    info["differential"] = ""

    # Section headers from the system prompt. Match them only at the start of
    # a line so ordinary sentences that mention a word like "diagnosis" or
    # "treatment" do not start a new section.
    header_patterns = (
        ("disease", re.compile(r"^disease\s*[:\-]\s*(.*)$", re.I)),
        ("introduction", re.compile(r"^introduction(?:\s*(?:&|and)\s*pathophysiology)?\s*[:\-]\s*(.*)$", re.I)),
        ("diagnosis", re.compile(r"^(?:clinical\s+)?diagnosis\s*[:\-]\s*(.*)$", re.I)),
        ("treatment", re.compile(r"^(?:comprehensive\s+)?treatment(?:\s+strategy)?\s*[:\-]\s*(.*)$", re.I)),
        ("medication", re.compile(r"^(?:pharmacotherapy(?:\s*(?:&|and)\s*drugs)?|medication|drugs)\s*[:\-]\s*(.*)$", re.I)),
        ("differential", re.compile(r"^differential\s+consideration\s*[:|\-]?\s*(.*)$", re.I)),
    )
    ignored_headers = re.compile(
        r"^(?:etiology|causes|risk\s+factors|pathophysiology|complications|prognosis|references?|epidemiology)\s*[:\-]",
        re.I,
    )

    def _strip_md(text):
        text = text.replace("**", "").replace("__", "").replace("`", "")
        text = re.sub(r"^[#*\s>]+", "", text)
        return text.strip()

    current_section = None
    for raw_line in rag_text.split('\n'):
        line = raw_line.strip()
        if not line:
            continue

        clean_line = _strip_md(line)
        if not clean_line:
            continue

        # Skip markdown table separator rows (|---|---|)
        if re.fullmatch(r"[\s\-|:]+", clean_line):
            continue

        matched_header = False
        for section, pattern in header_patterns:
            m = pattern.match(clean_line)
            if m:
                current_section = section
                rest = m.group(1).strip()
                # Drop a trailing markdown rule left over from table output
                rest = re.sub(r"^-+\s*", "", rest)
                info[section] = rest
                matched_header = True
                break
        if matched_header:
            continue

        if ignored_headers.match(clean_line):
            current_section = None
            continue

        if not current_section:
            continue

        # Convert pipe-separated table rows into plain readable text
        if clean_line.count("|") >= 2:
            cells = [c.strip() for c in clean_line.strip("|").split("|") if c.strip()]
            if cells:
                clean_line = " - ".join(cells)

        is_bullet = bool(re.match(r"^(?:[-*\u2022]\s+|\d+[.)]\s+)", clean_line))
        if is_bullet:
            # Normalise the bullet marker to a plain hyphen
            clean_line = "- " + re.sub(r"^(?:[-*\u2022]\s+|\d+[.)]\s+)", "", clean_line).strip()
            info[current_section] += "\n" + clean_line
        elif info[current_section]:
            info[current_section] += " " + clean_line
        else:
            info[current_section] = clean_line

    # Tidy whitespace in the final section text
    for key in ("introduction", "diagnosis", "treatment", "medication", "differential"):
        value = info.get(key, "")
        lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in value.split("\n")]
        info[key] = "\n".join(ln for ln in lines if ln)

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
        logger.info(f"Building clinical report content for {disease} ({i+1}/{len(predicted_diseases)})")
        try:
            rag_output = retrieve_disease_report(disease)
        except Exception as e:
            logger.error(f"Retrieval report failed for {disease}: {e}")
            rag_output = f"Limited information available for {disease}"
        if rag_output:
            rag_outputs.append(rag_output)
            logger.info(f"Prepared {len(rag_output)} characters for {disease}")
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
        "symptoms": patient_data.get("symptoms", ""),
        "clinical_notes": patient_data.get("clinical_notes", ""),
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
            timeout=120,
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