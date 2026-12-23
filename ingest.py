"""Build the StatPearls Qdrant vector database from statpearls_diseases.json."""
import json
import os
import re
import uuid
from pathlib import Path

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).parent
SOURCE_FILE = ROOT / "statpearls_diseases.json"
DB_PATH = str(ROOT / "textbooks" / "medical_qdrant.db")
COLLECTION_NAME = "statpearls"
MODEL_NAME = "all-MiniLM-L6-v2"

# Sections to index from each disease entry
SECTIONS = [
    ("introduction", "Introduction & Pathophysiology"),
    ("etiology", "Etiology"),
    ("symptoms", "Symptoms & Clinical Presentation"),
    ("diagnosis", "Clinical Diagnosis"),
    ("treatment", "Treatment"),
    ("drugs_all", "Pharmacotherapy & Drugs"),
]

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200


def clean_text(value) -> str:
    """Turn a field value into clean plain text."""
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        value = " ".join(str(v) for v in value)
    text = str(value)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list:
    """Split long text into overlapping chunks on sentence boundaries when possible."""
    if len(text) <= size:
        return [text] if text else []
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            # Try to end at the last sentence boundary in the window
            window = text[start:end]
            cut = max(window.rfind(". "), window.rfind("; "), window.rfind("\n"))
            if cut > size // 2:
                end = start + cut + 1
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = end - overlap
    return [c for c in chunks if c]


def load_documents() -> list:
    """Read the JSON file and return a list of chunks with payloads."""
    with open(SOURCE_FILE, encoding="utf-8") as f:
        data = json.load(f)

    docs = []
    for entry in data:
        title = clean_text(entry.get("title"))
        if not title:
            continue
        for field, section_name in SECTIONS:
            text = clean_text(entry.get(field))
            if not text:
                continue
            for chunk in chunk_text(text):
                docs.append({
                    "disease_title": title,
                    "section_name": section_name,
                    "raw_content": chunk,
                })
    return docs


def main():
    print(f"Loading source: {SOURCE_FILE}")
    docs = load_documents()
    print(f"Prepared {len(docs)} chunks from StatPearls data")

    print(f"Loading embedding model: {MODEL_NAME}")
    embedder = SentenceTransformer(MODEL_NAME)
    dim = embedder.get_sentence_embedding_dimension()

    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    client = QdrantClient(path=DB_PATH)

    # Recreate the collection from scratch
    if client.collection_exists(COLLECTION_NAME):
        client.delete_collection(COLLECTION_NAME)
    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
    )

    texts = [d["raw_content"] for d in docs]
    batch_size = 64
    for start in range(0, len(texts), batch_size):
        batch = texts[start:start + batch_size]
        vectors = embedder.encode(batch, show_progress_bar=False).tolist()
        points = []
        for offset, vector in enumerate(vectors):
            doc = docs[start + offset]
            points.append(PointStruct(
                id=str(uuid.uuid4()),
                vector=vector,
                payload=doc,
            ))
        client.upsert(collection_name=COLLECTION_NAME, points=points)
        print(f"Embedded {min(start + batch_size, len(texts))}/{len(texts)} chunks", flush=True)

    count = client.count(collection_name=COLLECTION_NAME).count
    client.close()
    print(f"Done. Collection '{COLLECTION_NAME}' has {count} points at {DB_PATH}")


if __name__ == "__main__":
    main()
