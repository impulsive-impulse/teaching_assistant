import re
from uuid import uuid4


def estimate_tokens(text: str) -> int:
    """Estimate token count cheaply for context-budget debugging."""
    return max(1, len(re.findall(r"\w+|[^\w\s]", text)) * 3 // 4)


def split_text(text: str, target_chars: int, overlap_chars: int) -> list[str]:
    """Split text into overlapping chunks while preferring paragraph breaks."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[str] = []
    current = ""

    for paragraph in paragraphs:
        if len(current) + len(paragraph) + 2 <= target_chars:
            current = f"{current}\n\n{paragraph}".strip()
            continue
        if current:
            chunks.append(current)
        current = paragraph

        while len(current) > target_chars:
            chunks.append(current[:target_chars])
            current = current[target_chars - overlap_chars :]

    if current:
        chunks.append(current)

    return chunks


def build_hierarchical_chunks(book_id: str, pages: list[dict]) -> list[dict]:
    """Create child chunks linked to page-level parent IDs.

    The first scaffold uses page parents. Later, parent windows can become
    section/chapter spans while preserving the same `parent_id` concept.
    """
    chunks: list[dict] = []

    for page in pages:
        page_number = page["page_number"]
        text = page["text"].strip()
        if not text:
            continue

        parent_id = f"{book_id}:p{page_number}:parent"
        child_texts = split_text(text, target_chars=1200, overlap_chars=180)

        for child_index, child_text in enumerate(child_texts, start=1):
            chunks.append(
                {
                    "id": f"{book_id}:p{page_number}:c{child_index}:{uuid4().hex[:8]}",
                    "parent_id": parent_id,
                    "page_start": page_number,
                    "page_end": page_number,
                    "text": child_text,
                    "token_estimate": estimate_tokens(child_text),
                    "metadata": {
                        "chunk_strategy": "page_child_v1",
                        "child_index": child_index,
                    },
                }
            )

    return chunks
