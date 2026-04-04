"""
INTEGRATION CHECKLIST - RANDOM FOREST TO CLINICAL REPORT

Complete this checklist to fully integrate the report generation system:

BACKEND SETUP (DONE)
[X] Created backend/rag_integration.py
    - Function: get_rag_output_for_disease(disease_name)
    - Function: generate_clinical_report(patient_data, diseases, symptoms, notes)

[X] Updated backend/routes/diagnosis.py
    - Added imports: send_file, generate_clinical_report
    - Added import: os
    - New endpoint: POST /api/diagnosis/generate-report
    - Extracts top 3 diseases from predictions
    - Calls RAG integration
    - Returns PDF file

[X] Query Integration
    - query.py already configured with SAMBA_API_KEY from .env
    - query.py uses Medical RAG from Qdrant vector database
    - Supports any disease name as input


ENVIRONMENT SETUP
[X] .env file has SAMBA_API_KEY
[X] .env has FLASK_ENV and other configs
[X] Python packages installed:
    - openai (for RAG)
    - sentence-transformers (for embeddings)
    - qdrant-client (for vector search)
    - reportlab (for PDF generation)
    - flask, flask-cors (backend)


FRONTEND INTEGRATION (TODO)
[ ] Add button in Diagnosis Results page: "Generate Clinical Report"
[ ] Button should collect:
    - Patient registration_id (from session)
    - Top 3 disease names (from prediction results)
    - Patient symptoms (from form)
    - Clinical notes (if available)
    
[ ] JavaScript function to POST to /api/diagnosis/generate-report
    See: REPORT_GENERATION_API.md for example code
    
[ ] Handle API response:
    - On success: Download PDF file
    - On error: Show error message to user
    
[ ] Optional: Show progress indicator while generating report
    (Will take 20-90 seconds with RAG queries)


EXAMPLE FLOW IN FRONTEND

1. User completes diagnosis prediction
   -> Gets results with top 5 diseases
   -> Selects/confirms top 3

2. User clicks "Generate Clinical Report" button
   -> System calls POST /api/diagnosis/generate-report
   -> Request includes patient ID + 3 diseases

3. Backend processes:
   -> Loads patient info from database
   -> Queries RAG for each disease (RAG queries Qdrant + calls SambaNova)
   -> Generates multi-page PDF with:
      * Patient demographics
      * Index of conditions
      * Detailed page for each disease:
        - Introduction
        - Diagnosis
        - Treatment
        - Medications

4. PDF returned to browser
   -> User can download or print
   -> Contains disclaimer about AI assistance


TO TEST MANUALLY

From command line:
python generate_report_example.py

This generates a sample report without needing the Flask app running.
Output: clinical_report_PT2026001_{timestamp}.pdf


EXPECTED OUTPUT FILES

After running report generation, you'll see:
- reports/ directory created in project root
- PDF files like: clinical_report_PT2026001_20260404_143022.pdf


INTEGRATION WITH EXISTING DIAGNOSIS ROUTE

Your existing /api/diagnosis/predict endpoint returns:
{
    'primary_diagnosis': {...},
    'differential_diagnoses': [...],
    'all_predictions': [
        {'disease': 'Disease1', 'confidence': 0.85, ...},
        {'disease': 'Disease2', 'confidence': 0.72, ...},
        {'disease': 'Disease3', 'confidence': 0.65, ...},
        ...
    ],
    'treatment': {...}
}

Extract top 3 like this:
const top3 = response.all_predictions.slice(0, 3).map(d => d.disease);

Then pass to new endpoint:
POST /api/diagnosis/generate-report
{
    'registration_id': patientId,
    'predicted_diseases': top3,
    'symptoms': symptomText,
    'clinical_notes': notes
}


DEBUGGING

If report generation fails:

1. Check logs:
   - Flask logs should show errors
   - Check console for Python exceptions

2. Verify prerequisites:
   - Patient exists in database
   - SAMBA_API_KEY is set
   - Qdrant database exists at textbooks/medical_qdrant.db
   - reports/ directory has write permissions

3. Test RAG separately:
   python query.py "Type 2 Diabetes"
   
4. Test PDF generation standalone:
   python generate_report_example.py


ARCHITECTURE SUMMARY

User Interface
    |
    v
POST /api/diagnosis/generate-report
    |
    v
diagnosis.py route handler
    |
    v
rag_integration.py
    ├─> query.py (queries RAG via OpenAI + Qdrant)
    |
    └─> Generate_PDF_REport.py (creates PDF)
         |
         └─> reports/clinical_report_*.pdf
         |
         └─> returned to user as download


FILE LOCATIONS

Core files:
- backend/rag_integration.py (new)
- backend/routes/diagnosis.py (updated)
- query.py (existing, already working)
- Generate_PDF_REport.py (template, no changes needed)

Config:
- .env (has SAMBA_API_KEY)
- backend/config.py (Flask config)

Data:
- reports/ (output directory, created automatically)
- textbooks/medical_qdrant.db (vector database)


KEY FUNCTIONS TO UNDERSTAND

rag_integration.py:
- get_rag_output_for_disease(disease_name)
  Returns: Structured text with disease info from RAG
  
- generate_clinical_report(patient_data, diseases, symptoms, notes)
  Returns: Path to generated PDF file

diagnosis.py:
- @diagnosis_bp.route('/generate-report', methods=['POST'])
  Endpoint: POST /api/diagnosis/generate-report
  Request: {registration_id, predicted_diseases, symptoms, clinical_notes}
  Response: PDF file or error JSON


NO CHANGES TO FRONTEND YET

The backend is ready. Next step is to update your frontend JavaScript:
1. Add button to trigger report generation
2. Collect the required data
3. POST to /api/diagnosis/generate-report
4. Handle the PDF download response

See REPORT_GENERATION_API.md for exact JavaScript code.
"""
