"""ChromaDB retriever using Qwen3-Embedding-0.6B (needs the `rag` extra)."""

import logging

from sql_antacid.exceptions import ModelLoadError
from sql_antacid.rag.base import Example

logger = logging.getLogger(__name__)


class ChromaRetriever:
    def __init__(self, *, embed_model: str, db_path: str, collection: str, top_k: int = 1) -> None:
        try:
            import chromadb
            from sentence_transformers import SentenceTransformer

            self._embedder = SentenceTransformer(embed_model, trust_remote_code=True)
            self._collection = chromadb.PersistentClient(path=db_path).get_collection(collection)
        except Exception as e:
            raise ModelLoadError(f"Failed to initialise RAG retriever: {e}") from e
        self._top_k = top_k

    def retrieve(self, question: str) -> list[Example]:
        """Return up to top_k examples. Retrieval failure degrades to no examples."""
        try:
            # Embedding settings must match how the knowledge base was built
            # (prototype: no query prompt, normalised vectors).
            vector = self._embedder.encode([question], normalize_embeddings=True).tolist()
            result = self._collection.query(
                query_embeddings=vector, n_results=self._top_k, include=["metadatas"]
            )
        except Exception:
            logger.exception("RAG retrieval failed; continuing without examples")
            return []

        examples: list[Example] = []
        seen: set[str] = set()
        for meta in (result.get("metadatas") or [[]])[0]:
            source_id = meta.get("source_id", "")
            if source_id in seen or not (meta.get("question") and meta.get("sql")):
                continue
            seen.add(source_id)
            examples.append(Example(meta["question"], meta["sql"]))
        return examples
