![Python](https://img.shields.io/badge/python-3.9+-blue)
![Flask](https://img.shields.io/badge/flask-2.3.3-lightgrey)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.3.1-orange)
![Status](https://img.shields.io/badge/status-academic%20project-orange)

# AI Clinical Decision Support System (AI-CDSS)

**Academic Project** - 4th Year Capstone. This is a research and educational implementation demonstrating ML diagnostics combined with RAG for evidence-based clinical recommendations. Not intended for real clinical use.

A proof-of-concept clinical decision support system that combines machine learning predictions with evidence-based medical recommendations. Input symptoms, get a ranked list of likely diagnoses with treatment protocols grounded in peer-reviewed medical literature.

## What It Does

1. Doctor (or evaluator) inputs patient symptoms via web interface
2. System narrows 727 possible diseases down to top 5 predictions using Random Forest ML model
3. For the primary diagnosis, retrieves evidence-based treatment from medical literature via semantic search
4. Generates a PDF clinical report demonstrating the full pipeline

**Academic Objective:** Demonstrate integration of ML diagnosis prediction with RAG for evidence-based clinical synthesis, eliminating hallucinations in AI medical recommendations.

---

## Quick Look

![Dashboard](frontend/Assets/System%20architecture.png)

![Clinical Report Output](frontend/Assets/PDF%20scceenshot%201.png)

![Report Generation](frontend/Assets/PDF%20Screenshot%202%20.png)

![Report Details](frontend/Assets/pdf%20screenshot%203.png)

---

## How It Works: Two Engines

### Engine 1: ML Diagnosis Prediction

Symptom input → Binary feature vector → Random Forest classifier → Top 5 predictions

![Random Forest](frontend/Assets/Random%20Forest%20Architecture.png)

- **What it does:** Maps 378+ clinical symptoms to 727 diseases using 100 decision trees
- **Input:** Doctor types symptoms in natural language (fuzzy-matched to medical terms)
- **Output:** Disease name, confidence %, risk level (LOW/MEDIUM/HIGH)
- **Training data:** 377 symptoms across 727 conditions

### Engine 2: Medical RAG

Disease prediction → Semantic search → Evidence retrieval → LLM synthesis → Clinical summary

![Medical RAG](frontend/Assets/rag%20architecture.png)

- **What it does:** Ensures treatment recommendations cite actual medical sources (no AI hallucinations)
- **Process:**
  1. Embed disease name into semantic vector
  2. Search Qdrant vector DB for top 15 relevant passages from StatPearls/medical textbooks
  3. OpenRouter LLM synthesizes passages into: diagnosis criteria, treatment strategy, medications, differential notes
- **Output:** Evidence-based clinical summary with source grounding

---

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | Flask 2.3.3, SQLAlchemy 2.0 |
| ML | scikit-learn (MLP classifier) |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) |
| Vector DB | Qdrant |
| LLM | OpenRouter (default: openrouter/free) |
| Frontend | HTML5, CSS3, Vanilla JavaScript |
| PDF Generation | ReportLab |
| Deployment | Docker, Gunicorn |

---

## Setup & Evaluation

### Prerequisites
- Python 3.9+
- Docker & Docker Compose (optional, for containerized deployment)
- OpenRouter API key (free at [openrouter.ai](https://openrouter.ai/keys)) for RAG functionality

### Local Setup

1. Clone the repository:
```bash
git clone https://github.com/your-org/AI_CDSS.git
cd AI_CDSS
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your OPEN_ROUTER key and other config
```

5. Initialize database and train model:
```bash
python train_model.py              # Trains Random Forest (one-time setup)
python -m backend.init_db          # Creates database + default users (admin/admin123, doctor/doctor123)
```

6. Start the server:
```bash
python -m flask --app backend.app run
```

Access at `http://localhost:5000`. Log in with `admin` / `admin123` (admin) or `doctor` / `doctor123` (clinical).

### Docker Setup

```bash
docker-compose up --build
```

---

## Environment Variables

See [.env.example](.env.example) for all required variables:

| Variable | Required | Purpose |
|----------|----------|---------|
| `OPEN_ROUTER` | Yes | OpenRouter API key for RAG (`OPENROUTER_API_KEY` also works) |
| `OPENROUTER_MODEL` | No | OpenRouter model ID (defaults to `openrouter/free`) |
| `FLASK_ENV` | No | `development` or `production` |
| `SECRET_KEY` | Yes | Flask session encryption key |
| `SQLALCHEMY_DATABASE_URI` | No | Database URL (defaults to SQLite) |
| `SKIP_ML_INIT` | No | Set to `true` to skip model loading on startup |

---

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user (admin only)
- `POST /api/auth/login` - User login
- `POST /api/auth/logout` - User logout

### Patient Management
- `POST /api/patients` - Register new patient
- `GET /api/patients/<reg_id>` - Get patient details
- `GET /api/patients/search?q=<name>` - Search patients
- `PUT /api/patients/<reg_id>` - Update patient info

### Diagnosis
- `POST /api/diagnosis/predict` - Predict diagnosis from symptoms
  ```json
  {
    "registration_id": 1,
    "symptoms": "fever, cough, fatigue",
    "clinical_notes": "Patient presents with acute onset",
    "top_k": 5
  }
  ```
  **Response:**
  ```json
  {
    "primary_diagnosis": {
      "disease": "Pneumonia",
      "confidence": 0.87,
      "risk_level": "HIGH"
    },
    "differential_diagnoses": [...],
    "treatment": {
      "treatment": "Antibiotic therapy + hospitalization",
      "medication": "Amoxicillin 500mg TID"
    },
    "rag_details": {...}
  }
  ```

- `GET /api/diagnosis/patient/<reg_id>` - Get diagnosis history
- `POST /api/diagnosis/<id>/report` - Generate PDF report

---

## Project Structure

```
AI_CDSS/
├── backend/                    # Flask application
│   ├── app.py                 # Application factory
│   ├── ml_engine.py           # Random Forest prediction
│   ├── rag_integration.py     # RAG pipeline coordinator
│   ├── models.py              # Database ORM models
│   ├── config.py              # Configuration management
│   ├── routes/                # API endpoints
│   └── instance/              # Database files
│
├── frontend/                   # Web UI
│   ├── index.html             # Main dashboard
│   ├── login.html             # Authentication page
│   ├── admin.html             # Admin panel
│   ├── js/app.js              # Client-side logic
│   ├── css/style.css          # Styling
│   └── Assets/                # Architecture diagrams + screenshots
│
├── dataset/                    # Training data
│   ├── cleaned_data.csv       # 377 symptoms × 727 diseases
│   └── diseases.txt           # Disease reference list
│
├── textbooks/                 # Medical knowledge base
│   └── medical_qdrant.db      # Vector embeddings + passages
│
├── query.py                   # RAG engine (semantic search + OpenRouter)
├── train_model.py             # Random Forest training
├── requirements.txt           # Python dependencies
├── Dockerfile                 # Container configuration
├── docker-compose.yml         # Multi-container setup
├── .env.example               # Environment template
└── README.md
```

---

## Database Schema

The system uses three main tables:

**Patients:** Biographical data (name, DOB, NID), medical history (allergies, past diagnoses), insurance info. Linked to all diagnoses via registration_id.

**Diagnosis:** Each prediction record stores symptoms input, top 3 predictions with confidence scores, treatment recommendations, and timestamp for audit trail.

**Users:** Authentication credentials (hashed passwords), role-based access control (admin, clinical_staff).

Database follows 3rd Normal Form (3NF) to prevent data anomalies and ensure consistency.

---

## Development

### Retrain ML model after data updates:
```bash
python train_model.py
```

### Rebuild vector database if knowledge base changes:
```bash
python query.py  # Rebuilds Qdrant from textbooks/
```

### Test a diagnosis prediction locally:
```bash
python -c "
from backend.ml_engine import get_engine
engine = get_engine()
symptoms = {'fever': 1, 'cough': 1, 'fatigue': 1}
print(engine.predict_top_k(symptoms, k=5))
"
```

---

## Known Limitations

- **Educational scope:** Dataset limited to 727 conditions for research purposes
- **Internet required:** OpenRouter API calls require connectivity (free models are rate-limited)
- **Knowledge base:** Medical content sourced from StatPearls and educational textbooks
- **Model accuracy:** Random Forest achieves reasonable performance on training data but should not be used for real diagnosis
- **Single language:** English only

---

## Contributing

This is a 4th year academic capstone project. It is not open for external contributions.


---

## Academic Status & Disclaimer

This is a 4th year university capstone project for educational purposes. It is a research prototype and **not intended for clinical use**. 

The system is designed to demonstrate:
- Machine learning for disease prediction
- Retrieval-augmented generation for evidence grounding
- Integration of RAG with diagnostic workflows

Any medical information provided is for educational demonstration only and should not be relied upon for actual medical diagnosis or treatment decisions.

**Project Status:** Completed as capstone submission. Not under active development.

---

## Acknowledgments

**Project Lead:** [finasharlet-hue](https://github.com/finasharlet-hue)

**Contributors:**
- [kiptoorono](https://github.com/kiptoorono) - ML engine
- StatPearls database for medical knowledge foundation
- OpenRouter for LLM integration
- Qdrant for vector search infrastructure
- scikit-learn and Flask communities
