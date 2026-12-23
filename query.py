import os
import re
import json
import logging
import requests
from dotenv import load_dotenv

logger = logging.getLogger(__name__)
load_dotenv('.env')

COLLECTION_NAME = "statpearls"
DB_PATH = "textbooks/medical_qdrant.db"
MODEL_NAME = "all-MiniLM-L6-v2"
FASTEMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
TOP_K = 15

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free")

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
_disease_catalogue = None
_CATALOGUE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "statpearls_diseases.json")


def get_openrouter_key():
    """Return the OpenRouter API key from the environment."""
    return os.getenv("OPEN_ROUTER") or os.getenv("OPENROUTER_API_KEY")


def get_rag_resources():
    """Lazy load and return RAG resources"""
    global _embedder, _qdrant

    if _embedder is None:
        from fastembed import TextEmbedding
        logger.info(f"Loading fastembed model: {FASTEMBED_MODEL}")
        _embedder = TextEmbedding(
            model_name=FASTEMBED_MODEL,
            threads=int(os.getenv("FASTEMBED_THREADS", "2")),
        )

    if _qdrant is None:
        from qdrant_client import QdrantClient
        logger.info(f"Connecting to Qdrant: {DB_PATH}")
        _qdrant = QdrantClient(path=DB_PATH)

    if not get_openrouter_key():
        logger.error("OPEN_ROUTER not set in environment")

    return _embedder, _qdrant


def _embed_text(embedder, text: str) -> list:
    """Return one embedding vector for the text."""
    return next(iter(embedder.embed([text]))).tolist()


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
    embedder, qdrant = get_rag_resources()

    api_key = get_openrouter_key()
    if not api_key:
        raise ValueError("OPEN_ROUTER not set in environment")

    # Use the disease name directly for the most flexible vector match
    logger.info(f"Encoding query: {question}")
    query_vector = _embed_text(embedder, question)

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

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
    ]

    response = requests.post(
        OPENROUTER_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": os.getenv("OPENROUTER_MODEL", OPENROUTER_MODEL),
            "messages": messages,
            "temperature": 0.2,
        },
        timeout=120,
    )
    response.raise_for_status()
    data = response.json()

    if data.get("error"):
        raise RuntimeError(f"OpenRouter error: {data['error'].get('message', data['error'])}")

    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError("OpenRouter returned no answer")

    return choices[0]["message"]["content"]


def _load_disease_catalogue() -> dict:
    """Load the StatPearls source entries keyed by lower-case title."""
    global _disease_catalogue
    if _disease_catalogue is None:
        try:
            with open(_CATALOGUE_PATH, encoding="utf-8") as f:
                entries = json.load(f)
            _disease_catalogue = {
                str(e.get("title", "")).strip().lower(): e for e in entries
                if e.get("title")
            }
        except Exception as e:
            logger.error(f"Could not load StatPearls catalogue: {e}")
            _disease_catalogue = {}
    return _disease_catalogue

_PDF_CHAR_MAP = {
    ord("\u03b1"): "alpha", ord("\u03b2"): "beta", ord("\u03b3"): "gamma",
    ord("\u03b4"): "delta", ord("\u03bc"): "micro", ord("\u00b5"): "micro",
    ord("\u03a9"): "Omega", ord("\u2265"): ">=", ord("\u2264"): "<=",
    ord("\u2192"): "->", ord("\u2190"): "<-", ord("\u2013"): "-",
    ord("\u2014"): "-", ord("\u2018"): "'", ord("\u2019"): "'",
    ord("\u201c"): '"', ord("\u201d"): '"', ord("\u2022"): "-",
    ord("\u2026"): "...",
}

def _clean_plain(value) -> str:
    """Turn a JSON field into clean plain text."""
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        value = " ".join(str(v) for v in value)
    text = str(value)
    text = re.sub(r"\[\d+(?:[,\-\u2013]\s*\d+)*\]", "", text)  # drop citation markers
    # Make text safe for standard PDF fonts (Latin-1 only)
    text = text.translate(_PDF_CHAR_MAP)
    text = text.encode("latin-1", "replace").decode("latin-1")
    text = re.sub(r"\s+", " ", text)
    return text.strip()

def _trim_sentences(text: str, limit: int) -> str:
    """Keep full sentences up to about `limit` characters."""
    if len(text) <= limit:
        return text
    cut = text[:limit]
    mark = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
    if mark > limit * 0.5:
        return cut[:mark + 1]
    return cut.rstrip() + "..."

def retrieve_disease_report(question: str, top_k: int = 15) -> str:
    """
    Build a structured clinical report from the local StatPearls database
    without calling an LLM. Fast and grounded in the indexed source text.
    """
    embedder, qdrant = get_rag_resources()

    logger.info(f"Encoding report query: {question}")
    query_vector = _embed_text(embedder, question)
    hits = qdrant.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=top_k,
    ).points

    # Pick the disease title that best matches the query (score weighted)
    scores = {}
    for hit in hits:
        title = hit.payload.get("disease_title", "").strip()
        if title:
            scores[title] = scores.get(title, 0.0) + max(0.0, float(hit.score))
    if not scores:
        return f"No relevant information found in the database for {question}."

    best_title = max(scores, key=scores.get)
    entry = _load_disease_catalogue().get(best_title.lower())
    if not entry:
        # Fall back to the best retrieved chunks when the full entry is missing
        chunks = []
        seen = set()
        for hit in hits:
            if hit.payload.get("disease_title") != best_title:
                continue
            section = hit.payload.get("section_name", "")
            if section in seen:
                continue
            seen.add(section)
            chunks.append((section, _clean_plain(hit.payload.get("raw_content", ""))))
        entry_text = " ".join(c[1] for c in chunks)
        return (
            f"Disease: {best_title}\n"
            f"Introduction & Pathophysiology: {_trim_sentences(entry_text, 1400)}\n"
        )

    lines = [f"Disease: {_clean_plain(entry.get('title')) or best_title}"]

    introduction = _clean_plain(entry.get("introduction"))
    if introduction:
        lines.append(
            "Introduction & Pathophysiology: "
            + _trim_sentences(introduction, 1200))

    etiology = _clean_plain(entry.get("etiology"))
    if etiology:
        lines.append("Etiology: " + _trim_sentences(etiology, 800))

    diagnosis = _clean_plain(entry.get("diagnosis"))
    if diagnosis:
        lines.append("Clinical Diagnosis: " + _trim_sentences(diagnosis, 1300))

    treatment = _clean_plain(entry.get("treatment"))
    if treatment:
        lines.append(
            "Comprehensive Treatment Strategy: "
            + _trim_sentences(treatment, 1700))

    drugs = entry.get("drugs_all") or []
    if isinstance(drugs, str):
        drugs = [d.strip() for d in re.split(r"[,\n;]", drugs) if d.strip()]
    drugs = [_clean_plain(d) for d in drugs if _clean_plain(d)]
    lines.append("Pharmacotherapy & Drugs:")
    if drugs:
        for drug in drugs[:14]:
            lines.append(f"- {drug}")
    else:
        lines.append("- No specific medications listed in the source material")

    lines.append(
        "Differential Consideration: "
        f"{best_title} was selected from the clinical knowledge base as the "
        f"closest match for '{question}'. Compare with other ranked conditions "
        "and confirm with the patient's clinical findings.")

    report = "\n".join(lines)
    logger.info(
        f"Built retrieval report for '{question}' from '{best_title}' "
        f"({len(report)} chars)")
    return report


if __name__ == "__main__":
    import sys
    question = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else input("Enter query: ")
    print(query(question))
