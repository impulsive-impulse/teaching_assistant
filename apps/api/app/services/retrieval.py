import math
import re
from collections import Counter

import numpy as np

from app.models import RetrievedChunk
from app.services.embeddings import EmbeddingProvider


def tokenize(text: str) -> list[str]:
    """Normalize text for the simple BM25 implementation."""
    return re.findall(r"\w+", text.lower())


class HybridRetriever:
    """Rank chunks by combining vector similarity and BM25 keyword scores."""

    def __init__(self, embedding_provider: EmbeddingProvider):
        self.embedding_provider = embedding_provider

    def retrieve(self, question: str, rows: list, top_k: int = 6) -> list[RetrievedChunk]:
        """Return the top chunks for a question with score breakdowns for debugging."""
        if not rows:
            return []

        texts = [row["text"] for row in rows]
        doc_vectors = self.embedding_provider.embed(texts)
        query_vector = self.embedding_provider.embed([question])[0]
        vector_scores = doc_vectors @ query_vector
        keyword_scores = self._bm25(question, texts)

        if keyword_scores.max(initial=0) > 0:
            keyword_scores = keyword_scores / keyword_scores.max()

        combined = (0.68 * vector_scores) + (0.32 * keyword_scores)
        order = np.argsort(-combined)[:top_k]

        results: list[RetrievedChunk] = []
        for idx in order:
            row = rows[int(idx)]
            results.append(
                RetrievedChunk(
                    chunk_id=row["id"],
                    parent_id=row["parent_id"],
                    page_start=row["page_start"],
                    page_end=row["page_end"],
                    vector_score=float(vector_scores[idx]),
                    keyword_score=float(keyword_scores[idx]),
                    combined_score=float(combined[idx]),
                    text=row["text"],
                )
            )
        return results

    def _bm25(self, question: str, texts: list[str]) -> np.ndarray:
        """Compute BM25 scores locally without introducing another dependency."""
        query_terms = tokenize(question)
        doc_terms = [tokenize(text) for text in texts]
        doc_count = len(doc_terms)
        avgdl = sum(len(terms) for terms in doc_terms) / max(1, doc_count)
        dfs = Counter(term for terms in doc_terms for term in set(terms))
        scores = np.zeros(doc_count, dtype=np.float32)
        k1 = 1.5
        b = 0.75

        for i, terms in enumerate(doc_terms):
            freqs = Counter(terms)
            doc_len = len(terms)
            for term in query_terms:
                if term not in freqs:
                    continue
                df = dfs[term]
                idf = math.log(1 + ((doc_count - df + 0.5) / (df + 0.5)))
                tf = freqs[term]
                denom = tf + k1 * (1 - b + b * doc_len / max(avgdl, 1))
                scores[i] += idf * ((tf * (k1 + 1)) / denom)

        return scores
