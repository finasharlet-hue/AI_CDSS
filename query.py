import os
from google import genai
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from dotenv import load_dotenv
import logging

logger = logging.getLogger(__name__)
load_dotenv('.env')

COLLECTION_NAME = "statpearls"
DB_PATH = "textbooks/medical_qdrant.db"
MODEL_NAME = "all-MiniLM-L6-v2"
TOP_K = 15

GEMINI_MODEL = "gemini-flash-latest"

SYSTEM_PROMPT = """You are a highly experienced senior clinical medical consultant. Your goal is to provide a comprehensive, detailed, and evidence-based clinical summary for a physician.

Use the provided medical context to give an in-depth explanation. For each disease relevant to the query, structure your response with these detailed sections:

- Disease: <Full Medical Name>
- Introduction & Pathophysiology: <A detailed summary of the condition, including the underlying biological mechanisms and clinical presentation.>
- Clinical Diagnosis: <Comprehensive details on how it is diagnosed, including physical exam findings, specific diagnostic criteria, gold-standard tests, imaging requirements, and laboratory markers.>
- Comprehensive Treatment Strategy: <Step-by-step management approach, including non-pharmacological interventions, surgical options if applicable, and specific goals of therapy.>
- Pharmacotherapy & Drugs: <Detailed list of relevant medications, including drug classes, specific agents, common dosages, and critical contraindications or side effects.>
- Differential Consideration: <Briefly mention why this condition matches the symptoms vs other similar conditions.>

Maintain a professional, academic tone. If the context is limited, provide the most useful clinical guidance possible from the information available. Do not invent facts not supported by medical consensus."""

# Global instances for model and client to be reused
_embedder = None
_qdrant = None
_gemini_client = None

def get_rag_resources():
    """Lazy load and return RAG resources"""
    global _embedder, _qdrant, _gemini_client

    if _embedder is None:
        logger.info(f"Loading SentenceTransformer: {MODEL_NAME}")
        _embedder = SentenceTransformer(MODEL_NAME)

    if _qdrant is None:
        logger.info(f"Connecting to Qdrant: {DB_PATH}")
        _qdrant = QdrantClient(path=DB_PATH)

    if _gemini_client is None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            logger.error("GEMINI_API_KEY not set in environment")
            # We'll raise error only when query is called
        else:
            _gemini_client = genai.Client(api_key=api_key)

    return _embedder, _qdrant, _gemini_client

def build_context(results: list) -> str:
    seen = set()
    sections = []

    for hit in results:
        payload = hit.payload
        disease = payload.get("disease_title", "Unknown")
        section = payload.get("section_name", "")
        content = payload.get("raw_content", "")

        key = (disease, section)
        if key in seen:
            continue
        seen.add(key)

        sections.append(f"[{disease} | {section}]\n{content}")

    return "\n\n".join(sections)


def query(
    question: str,
    top_k: int = TOP_K,
    db_path: str = DB_PATH,
    collection_name: str = COLLECTION_NAME,
) -> str:
    embedder, qdrant, client = get_rag_resources()

    if not client:
        raise ValueError("GEMINI_API_KEY not set in environment")

    # Use the disease name directly for the most flexible vector match
    logger.info(f"Encoding query: {question}")
    query_vector = embedder.encode(question).tolist()

    hits = qdrant.query_points(
        collection_name=collection_name,
        query=query_vector,
        limit=top_k,
    ).points

    # Log hits for debugging
    logger.info(f"Found {len(hits)} hits in Qdrant for '{question}'")
    for i, hit in enumerate(hits[:3]):
        logger.info(f"  Hit {i+1}: {hit.payload.get('disease_title')} | {hit.payload.get('section_name')} (Score: {hit.score:.4f})")

    context = build_context(hits)
    if not context.strip():
        return "No relevant information found in the database for that query."

    prompt = f"System: {SYSTEM_PROMPT}\n\nContext:\n{context}\n\nQuestion: {question}"
    
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt
    )

    return response.text


if __name__ == "__main__":
    import sys
    question = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else input("Enter query: ")
    print(query(question))