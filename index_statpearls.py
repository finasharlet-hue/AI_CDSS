import json
import uuid
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from tqdm import tqdm

BATCH_SIZE = 256
MAX_CHARS = 1200
OVERLAP = 200
VECTOR_SIZE = 384
FIELDS_TO_INDEX = ["introduction", "diagnosis", "treatment", "drugs_inline"]


def chunk_field(title: str, section: str, content: str) -> list[dict]:
    if isinstance(content, list):
        content = ", ".join(content)

    if not content or len(content.strip()) < 10:
        return []

    chunks = []

    if len(content) <= MAX_CHARS:
        chunks.append({
            "text": f"Title: {title} | Section: {section} | Content: {content}",
            "metadata": {
                "disease_title": title,
                "section_name": section,
                "raw_content": content,
            },
        })
    else:
        start = 0
        while start < len(content):
            end = start + MAX_CHARS
            window = content[start:end]
            chunks.append({
                "text": f"Title: {title} | Section: {section} | Content: {window}",
                "metadata": {
                    "disease_title": title,
                    "section_name": section,
                    "raw_content": window,
                    "is_subchunk": True,
                },
            })
            if end >= len(content):
                break
            start += MAX_CHARS - OVERLAP

    return chunks


def build_all_chunks(data: list[dict]) -> list[dict]:
    all_chunks = []
    for entry in data:
        if entry.get("error"):
            continue
        title = entry.get("title", "")
        url = entry.get("url", "")
        drugs = entry.get("drugs_all", [])

        for field in FIELDS_TO_INDEX:
            content = entry.get(field, "")
            for chunk in chunk_field(title, field, content):
                chunk["metadata"]["url"] = url
                chunk["metadata"]["drugs"] = drugs
                all_chunks.append(chunk)

    return all_chunks


def index(
    file_path: str = "statpearls_diseases.json",
    model_name: str = "all-MiniLM-L6-v2",
    collection_name: str = "statpearls",
    db_path: str = "textbooks/medical_qdrant.db",
) -> None:
    print(f"Loading model: {model_name}")
    model = SentenceTransformer(model_name)

    client = QdrantClient(path=db_path)

    if not client.collection_exists(collection_name):
        print(f"Creating collection: {collection_name}")
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
        )

    print(f"Reading: {file_path}")
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    print("Building chunks...")
    chunks = build_all_chunks(data)
    print(f"Total chunks: {len(chunks)}")

    texts = [c["text"] for c in chunks]

    print("Embedding in batches...")
    all_points = []
    for batch_start in tqdm(range(0, len(texts), BATCH_SIZE)):
        batch_texts = texts[batch_start : batch_start + BATCH_SIZE]
        # encode() accepts a list -> runs on GPU/CPU in one shot
        vectors = model.encode(batch_texts, batch_size=BATCH_SIZE, show_progress_bar=False)

        batch_points = []
        for i, vector in enumerate(vectors):
            chunk = chunks[batch_start + i]
            batch_points.append(
                PointStruct(
                    id=str(uuid.uuid4()),  # Qdrant accepts UUID strings
                    vector=vector.tolist(),
                    payload=chunk["metadata"],
                )
            )

        client.upsert(collection_name=collection_name, points=batch_points)

    print(f"Done. Collection '{collection_name}' indexed {len(chunks)} chunks.")


if __name__ == "__main__":
    index()