"""
CLINICAL AI REPORT GENERATION - API INTEGRATION GUIDE

This document explains how to integrate the Medical RAG report generation
into your Flask backend and use it from the frontend.

## WORKFLOW

1. Patient Registration (existing)
   - User registers patient and gets registration_id

2. Symptom Assessment (existing)
   - User inputs symptoms
   - Random Forest predicts top 5 diseases (or you select top 3)

3. GENERATE REPORT (NEW)
   - Frontend sends top 3 diseases to new endpoint
   - Backend queries Medical RAG for each disease
   - Backend generates PDF with patient info + RAG outputs
   - PDF returned to frontend for download


## API ENDPOINT

POST /api/diagnosis/generate-report

Request Body:
{
    "registration_id": 2026001,
    "predicted_diseases": [
        "Type 2 Diabetes Mellitus",
        "Hypertension", 
        "Obesity"
    ],
    "symptoms": "Fatigue, increased thirst, frequent urination, weight gain",
    "clinical_notes": "Family history of diabetes. Recent weight gain.",
    "facility": "Nairobi General Hospital"  (optional)
}

Response:
- Success (200): PDF file download
- Error (400): {error: "..."}
- Error (404): {error: "Patient not found"}
- Error (500): {error: "..."}


## INTEGRATION WITH RANDOM FOREST PREDICTIONS

After your Random Forest model predicts diseases, extract the top 3:

```python
from backend.routes.diagnosis import predict_diagnosis

response = predict_diagnosis()
data = response.get_json()

top_3_diseases = [d['disease'] for d in data['all_predictions'][:3]]

report_request = {
    'registration_id': patient_id,
    'predicted_diseases': top_3_diseases,
    'symptoms': symptom_text,
    'clinical_notes': notes
}

# Send to generate-report endpoint
```


## FRONTEND IMPLEMENTATION

JavaScript example to generate and download report:

```javascript
async function generateReport(patientId, predictedDiseases, symptoms, notes) {
    try {
        const response = await fetch('/api/diagnosis/generate-report', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                registration_id: patientId,
                predicted_diseases: predictedDiseases,
                symptoms: symptoms,
                clinical_notes: notes,
            })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error);
        }
        
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `clinical_report_${patientId}.pdf`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        a.remove();
        
    } catch (error) {
        console.error('Report generation failed:', error);
    }
}
```


## PYTHON USAGE (FOR TESTING)

from backend.rag_integration import generate_clinical_report

patient_data = {
    'registration_id': 2026001,
    'first_name': 'John',
    'last_name': 'Smith',
    'gender': 'Male',
    'dob_display': '15 Jan 1980',
    'country': 'Kenya',
}

pdf_path = generate_clinical_report(
    patient_data=patient_data,
    predicted_diseases=['Type 2 Diabetes', 'Hypertension', 'Obesity'],
    symptoms='Fatigue, increased thirst, frequent urination',
    clinical_notes='Family history of diabetes'
)

print(f"Report saved to: {pdf_path}")


## FILE STRUCTURE

Backend:
- backend/rag_integration.py (querying RAG + generating PDF)
- backend/routes/diagnosis.py (new endpoint /api/diagnosis/generate-report)
- Generate_PDF_REport.py (template - uses patient_info and disease_outputs)
- query.py (Medical RAG - queries Qdrant vector database)

Output:
- reports/ folder (created automatically)
- PDF files: clinical_report_PT{id}_{timestamp}.pdf


## WHAT THE REPORT INCLUDES

1. HEADER SECTION
   - Patient details (name, gender, DOB, country, registration ID)
   - Visit date and report generation time
   - Barcode with patient reference

2. CONDITION INDEX
   - Table of contents listing all 3 predicted conditions

3. CONDITION PAGES (one per disease)
   For each of the 3 diseases:
   - Disease name and condition number
   - Introduction: Overview of the disease
   - Diagnosis: How it is diagnosed
   - Treatment: Treatment recommendations
   - Pharmacotherapy: Drugs and medications

4. FOOTER
   - Confidentiality notice
   - Page numbers
   - Watermark with hospital branding


## ERROR HANDLING

The system handles:
- Missing patient registration
- Invalid disease names (RAG gracefully handles)
- Missing API key for RAG (should be set in .env)
- File system errors (reports/ directory auto-created)
- RAG connectivity issues (returns error message)

All errors are logged to Flask logger.


## PERFORMANCE NOTES

- RAG querying takes 5-30 seconds per disease (depends on vector search + LLM)
- Total report generation time: 20-90 seconds for 3 diseases
- PDF generation: <5 seconds
- Network optimal: 20-60 MB/s to avoid slowness

For production, consider:
- Async task queue (Celery) for long-running RAG queries
- Caching frequent disease queries
- Batch processing multiple reports


## CUSTOMIZATION

To modify report output:
1. Edit Generate_PDF_REport.py for styling/layout
2. Edit rag_integration.py to change how RAG results are formatted
3. Edit query.py if you want to change RAG prompts

Do NOT use:
- Decorative lines (------, _______, ======)
- Emojis
- Excessive whitespace/newlines

Keep the report clean and professional.


## TESTING

Run the example script:
python generate_report_example.py

This will:
1. Query RAG for each of 3 example diseases
2. Generate a sample PDF with dummy patient data
3. Save to: clinical_report_PT2026001_{timestamp}.pdf
"""
