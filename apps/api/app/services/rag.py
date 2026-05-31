import time

from app.core.config import Settings
from app.models import Citation, DebugTrace, QuestionResponse
from app.services.embeddings import HashingEmbeddingProvider
from app.services.llm import build_prompt, get_llm_provider
from app.services.retrieval import HybridRetriever
from app.services.storage import Storage


def build_citations(chunks) -> list[Citation]:
    """Convert retrieved chunks into UI-facing citation cards."""
    citations: list[Citation] = []
    for idx, chunk in enumerate(chunks, start=1):
        citations.append(
            Citation(
                id=f"c{idx}",
                chunk_id=chunk.chunk_id,
                page_start=chunk.page_start,
                page_end=chunk.page_end,
                score=chunk.combined_score,
                source=f"p. {chunk.page_start}",
                snippet=chunk.text[:700],
            )
        )
    return citations


def format_context(chunks) -> str:
    """Pack retrieved chunks into the text block given to the answer provider."""
    blocks = []
    for chunk in chunks:
        blocks.append(f"SOURCE: p. {chunk.page_start}\nCHUNK_ID: {chunk.chunk_id}\n{chunk.text}")
    return "\n\n---\n\n".join(blocks)


async def answer_question(storage: Storage, settings: Settings, book_id: str, question: str) -> QuestionResponse:
    """Run the scaffold RAG pipeline for one question.

    This function is the main deterministic orchestrator:
    1. load chunks from local storage
    2. rank chunks with hybrid retrieval
    3. build citations and context
    4. call the configured answer provider
    5. return answer plus a debug trace
    """
    started = time.perf_counter()
    chunks_started = time.perf_counter()
    rows = storage.get_chunks(book_id)
    load_ms = (time.perf_counter() - chunks_started) * 1000

    retrieve_started = time.perf_counter()
    retriever = HybridRetriever(HashingEmbeddingProvider())
    retrieved = retriever.retrieve(question, rows)
    retrieve_ms = (time.perf_counter() - retrieve_started) * 1000

    context = format_context(retrieved)
    citations = build_citations(retrieved)
    provider = get_llm_provider(settings)

    generate_started = time.perf_counter()
    answer_parts = []
    async for delta in provider.stream_answer(question, context, citations):
        answer_parts.append(delta)
    generate_ms = (time.perf_counter() - generate_started) * 1000

    trace = DebugTrace(
        provider=provider.name,
        model=provider.model,
        timings_ms={
            "load_chunks": load_ms,
            "retrieve": retrieve_ms,
            "generate": generate_ms,
            "total": (time.perf_counter() - started) * 1000,
        },
        retrieved_chunks=retrieved,
        prompt_preview=build_prompt(question, context)[:4000],
        extra={"embedding_provider": HashingEmbeddingProvider.name},
    )
    return QuestionResponse(answer="".join(answer_parts).strip(), citations=citations, trace=trace)
