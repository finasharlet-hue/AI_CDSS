import os
from openai import OpenAI
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from dotenv import load_dotenv

load_dotenv('.env')

COLLECTION_NAME = "statpearls"
DB_PATH = "textbooks/medical_qdrant.db"
MODEL_NAME = "all-MiniLM-L6-v2"
TOP_K = 8

SAMBA_BASE_URL = "https://api.sambanova.ai/v1"
SAMBA_MODEL = "Meta-Llama-3.1-8B-Instruct"

SYSTEM_PROMPT = """You are a clinical medical assistant. You answer questions about diseases using only the context provided.

For each disease relevant to the query, structure your response as:
- Disease: <name>
- Introduction: <brief summary>
- Diagnosis: <how it is diagnosed>
- Treatment: <how it is treated>
- Drugs: <relevant drugs if any>

If the context does not contain enough information to answer, say so clearly. Do not invent information."""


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
    api_key = os.getenv("SAMBA_API_KEY")
    if not api_key:
        raise ValueError("SAMBA_API_KEY not set in environment")

    embedder = SentenceTransformer(MODEL_NAME)
    qdrant = QdrantClient(path=db_path)
    samba = OpenAI(base_url=SAMBA_BASE_URL, api_key=api_key)

    query_vector = embedder.encode(question).tolist()

    hits = qdrant.search(
        collection_name=collection_name,
        query_vector=query_vector,
        limit=top_k,
    )

    context = build_context(hits)

    if not context.strip():
        return "No relevant information found in the database for that query."

    response = samba.chat.completions.create(
        model=SAMBA_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ],
    )

    return response.choices[0].message.content


if __name__ == "__main__":
    import sys
    question = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else input("Enter query: ")
    print(query(question))