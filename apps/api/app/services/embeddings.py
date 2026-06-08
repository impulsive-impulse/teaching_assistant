import hashlib
import re

import numpy as np


class EmbeddingProvider:
    """Interface for any local/API embedding implementation."""

    name = "base"
    dimension = 0

    def embed(self, texts: list[str]) -> np.ndarray:
        """Return one vector per input text."""
        raise NotImplementedError


class HashingEmbeddingProvider(EmbeddingProvider):
    """Local deterministic bootstrap embedding provider.

    This keeps the scaffold runnable without sending book text to an API. It is not the final
    semantic model; the provider boundary lets us replace it with an ONNX sentence embedding model.
    """

    name = "local-hashing-bootstrap"
    dimension = 384

    def embed(self, texts: list[str]) -> np.ndarray:
        """Embed texts with a deterministic hashing trick.

        This is good enough to test retrieval plumbing and exact-term behavior,
        but it is not a semantic embedding model.
        """
        matrix = np.zeros((len(texts), self.dimension), dtype=np.float32)
        for row, text in enumerate(texts):
            for token in re.findall(r"\w+", text.lower()):
                digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
                bucket = int.from_bytes(digest[:4], "little") % self.dimension
                sign = 1.0 if digest[4] % 2 == 0 else -1.0
                matrix[row, bucket] += sign
            norm = np.linalg.norm(matrix[row])
            if norm > 0:
                matrix[row] /= norm
        return matrix
