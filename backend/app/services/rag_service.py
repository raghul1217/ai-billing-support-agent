"""RAG document ingestion, splitting, embedding, and ChromaDB retrieval service."""

import hashlib
import logging
import math
import re
from dataclasses import dataclass
from pathlib import Path

import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import get_settings

logger = logging.getLogger(__name__)

COLLECTION_NAME = "billing_policy_docs"


class DeterministicBillingEmbedding(EmbeddingFunction[Documents]):
    """Lightweight deterministic 256-d normalized embedding for offline/test RAG.

    Combines unigram, bigram, and character-trigram hashed features with L2
    normalization so ChromaDB cosine similarity works reliably without network calls.
    """

    DIM = 256

    def __init__(self) -> None:
        pass

    @staticmethod
    def name() -> str:
        return "deterministic_billing_embedding"

    def __call__(self, input: Documents) -> Embeddings:
        return [self._embed_text(doc) for doc in input]

    @classmethod
    def _embed_text(cls, text: str) -> list[float]:
        vec = [0.0] * cls.DIM
        cleaned = re.sub(r"[^a-z0-9\s]", " ", text.lower())
        tokens = [t for t in cleaned.split() if len(t) > 1]

        for tok in tokens:
            idx = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16) % cls.DIM
            vec[idx] += 2.0
            # Character trigrams for partial morphological matching
            for i in range(max(0, len(tok) - 2)):
                tri = tok[i : i + 3]
                t_idx = int(hashlib.md5(tri.encode("utf-8")).hexdigest(), 16) % cls.DIM
                vec[t_idx] += 0.5

        for i in range(len(tokens) - 1):
            bigram = f"{tokens[i]}_{tokens[i + 1]}"
            b_idx = int(hashlib.md5(bigram.encode("utf-8")).hexdigest(), 16) % cls.DIM
            vec[b_idx] += 1.5

        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


@dataclass
class RetrievedChunk:
    document: str
    content: str
    relevance_score: float
    chunk_index: int


class RAGService:
    """Manages policy document ingestion and semantic retrieval via ChromaDB."""

    def __init__(self, persist_dir: str | None = None, docs_dir: str | None = None) -> None:
        settings = get_settings()
        self.docs_dir = Path(docs_dir or settings.docs_dir)
        self.persist_dir = persist_dir or settings.chroma_persist_dir
        self._embedding_fn = DeterministicBillingEmbedding()

        if self.persist_dir == ":memory:":
            self._client = chromadb.EphemeralClient()
        else:
            Path(self.persist_dir).mkdir(parents=True, exist_ok=True)
            self._client = chromadb.PersistentClient(path=self.persist_dir)

        self._collection = self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            embedding_function=self._embedding_fn,
            metadata={"hnsw:space": "cosine"},
        )

    def list_documents(self) -> list[dict]:
        """List policy markdown files and their ingestion status."""
        if not self.docs_dir.exists():
            return []

        existing_meta = self._collection.get(include=["metadatas"]).get("metadatas") or []
        counts_by_doc: dict[str, int] = {}
        for meta in existing_meta:
            if meta and "document" in meta:
                doc_name = str(meta["document"])
                counts_by_doc[doc_name] = counts_by_doc.get(doc_name, 0) + 1

        docs = []
        for path in sorted(self.docs_dir.glob("*.md")):
            first_line = path.read_text(encoding="utf-8").splitlines()[0] if path.stat().st_size > 0 else path.stem
            title = first_line.lstrip("# ").strip() or path.stem
            chunk_count = counts_by_doc.get(path.name, 0)
            docs.append(
                {
                    "filename": path.name,
                    "title": title,
                    "size_bytes": path.stat().st_size,
                    "chunk_count": chunk_count,
                    "ingested": chunk_count > 0,
                }
            )
        return docs

    def ingest_documents(self, reset: bool = True) -> int:
        """Load markdown policy documents, split into chunks, and index in ChromaDB."""
        if reset:
            try:
                self._client.delete_collection(COLLECTION_NAME)
            except Exception:
                pass
            self._collection = self._client.get_or_create_collection(
                name=COLLECTION_NAME,
                embedding_function=self._embedding_fn,
                metadata={"hnsw:space": "cosine"},
            )

        if not self.docs_dir.exists():
            logger.warning("Docs directory %s does not exist.", self.docs_dir)
            return 0

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=450,
            chunk_overlap=60,
            separators=["\n## ", "\n### ", "\n\n", "\n", " "],
        )

        ids: list[str] = []
        documents: list[str] = []
        metadatas: list[dict] = []

        for path in sorted(self.docs_dir.glob("*.md")):
            text = path.read_text(encoding="utf-8").strip()
            if not text:
                continue
            chunks = splitter.split_text(text)
            for idx, chunk in enumerate(chunks):
                ids.append(f"{path.name}::chunk_{idx}")
                documents.append(chunk)
                metadatas.append({"document": path.name, "chunk_index": idx})

        if ids:
            self._collection.upsert(ids=ids, documents=documents, metadatas=metadatas)

        logger.info("Indexed %d policy chunks into ChromaDB.", len(ids))
        return len(ids)

    def count_chunks(self) -> int:
        """Return total number of indexed chunks in ChromaDB."""
        return self._collection.count()

    def retrieve(self, query: str, top_k: int = 3) -> list[RetrievedChunk]:
        """Retrieve top-k relevant policy chunks with similarity scores."""
        if not query or not query.strip():
            return []
        if self._collection.count() == 0:
            self.ingest_documents(reset=False)
        if self._collection.count() == 0:
            return []

        n_results = min(top_k, self._collection.count())
        result = self._collection.query(
            query_texts=[query],
            n_results=n_results,
            include=["documents", "metadatas", "distances"],
        )

        docs = (result.get("documents") or [[]])[0]
        metas = (result.get("metadatas") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]

        chunks: list[RetrievedChunk] = []
        for doc_text, meta, dist in zip(docs, metas, distances):
            # Chroma cosine distance is in [0, 2]; convert to [0, 1] similarity
            score = round(max(0.0, min(1.0, 1.0 - float(dist))), 4)
            chunks.append(
                RetrievedChunk(
                    document=str(meta.get("document", "unknown")),
                    content=doc_text,
                    relevance_score=score,
                    chunk_index=int(meta.get("chunk_index", 0)),
                )
            )
        return chunks


_rag_service: RAGService | None = None


def get_rag_service() -> RAGService:
    """Return singleton RAGService instance, ensuring documents are indexed."""
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
        if _rag_service.count_chunks() == 0:
            _rag_service.ingest_documents(reset=False)
    return _rag_service
