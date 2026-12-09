
import json
from pathlib import Path

from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer, CrossEncoder
from sklearn.metrics.pairwise import cosine_similarity


ROOT = Path(__file__).resolve().parents[2]
INDEX_PATH = ROOT / "results" / "indexed_chunks.json"

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

TOP_K = 20
FINAL_TOP_K = 5
RRF_K = 60


class HybridSearch:
    def __init__(self):
        self.chunks = self._load_chunks()

        if not self.chunks:
            raise ValueError(
                "No indexed chunks found. Run ingestion first."
            )

        self.texts = [chunk["text"] for chunk in self.chunks]

        # BM25 keyword index.
        tokenized_corpus = [
            text.lower().split() for text in self.texts
        ]
        self.bm25 = BM25Okapi(tokenized_corpus)

        # Vector embedding index.
        self.embedding_model = SentenceTransformer(
            EMBEDDING_MODEL
        )

        self.embeddings = self.embedding_model.encode(
            self.texts,
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        # Cross-encoder reranker.
        self.reranker = CrossEncoder(RERANKER_MODEL)

    def _load_chunks(self):
        if not INDEX_PATH.exists():
            raise FileNotFoundError(
                f"Index file not found: {INDEX_PATH}"
            )

        with open(INDEX_PATH, "r", encoding="utf-8") as file:
            documents = json.load(file)

        chunks = []

        for document_chunks in documents.values():
            chunks.extend(document_chunks)

        return chunks

    def _result(self, index, score, method):
        chunk = self.chunks[index]

        return {
            "text": chunk["text"],
            "metadata": chunk["metadata"],
            "score": float(score),
            "method": method
        }

    def bm25_search(self, query, top_k=TOP_K):
        scores = self.bm25.get_scores(
            query.lower().split()
        )

        ranked = sorted(
            enumerate(scores),
            key=lambda item: item[1],
            reverse=True
        )[:top_k]

        return [
            self._result(index, score, "bm25")
            for index, score in ranked
            if score > 0
        ]

    def vector_search(self, query, top_k=TOP_K):
        query_embedding = self.embedding_model.encode(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        scores = cosine_similarity(
            query_embedding,
            self.embeddings
        )[0]

        ranked = sorted(
            enumerate(scores),
            key=lambda item: item[1],
            reverse=True
        )[:top_k]

        return [
            self._result(index, score, "vector")
            for index, score in ranked
        ]

    def hybrid_search(self, query, top_k=TOP_K):
        """Combine BM25 and vector rankings using RRF with unique chunk IDs."""
        bm25_results = self.bm25_search(query, top_k)
        vector_results = self.vector_search(query, top_k)

        # Map each result to its original chunk using its unique text + metadata.
        chunk_lookup = {
            (
                chunk["text"],
                chunk["metadata"].get("source"),
                chunk["metadata"].get("page_or_section"),
                chunk["metadata"].get("chunk_number"),
            ): index
            for index, chunk in enumerate(self.chunks)
        }

        rrf_scores = {}

        for rank, result in enumerate(bm25_results, start=1):
            key = (
                result["text"],
                result["metadata"].get("source"),
                result["metadata"].get("page_or_section"),
                result["metadata"].get("chunk_number"),
            )
            rrf_scores[key] = rrf_scores.get(key, 0) + (
                1 / (RRF_K + rank)
            )

        for rank, result in enumerate(vector_results, start=1):
            key = (
                result["text"],
                result["metadata"].get("source"),
                result["metadata"].get("page_or_section"),
                result["metadata"].get("chunk_number"),
            )
            rrf_scores[key] = rrf_scores.get(key, 0) + (
                1 / (RRF_K + rank)
            )

        ranked = sorted(
            rrf_scores.items(),
            key=lambda item: item[1],
            reverse=True
        )

        return [
            self._result(
                chunk_lookup[key],
                score,
                "hybrid_rrf"
            )
            for key, score in ranked[:top_k]
            if key in chunk_lookup
        ]

    def rerank(self, query, results, top_k=FINAL_TOP_K):
        """Rerank hybrid results with a cross-encoder."""
        if not results:
            return []

        pairs = [
            [query, result["text"]]
            for result in results
        ]

        scores = self.reranker.predict(pairs)

        reranked = []

        for result, score in zip(results, scores):
            updated = result.copy()
            updated["score"] = float(score)
            updated["method"] = "hybrid_rrf_reranked"
            reranked.append(updated)

        reranked.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        return reranked[:top_k]

    def search(self, query):
        """Return final hybrid and reranked search results."""
        candidates = self.hybrid_search(
            query,
            top_k=TOP_K
        )

        return self.rerank(
            query,
            candidates,
            top_k=FINAL_TOP_K
        )


if __name__ == "__main__":
    search_engine = HybridSearch()

    question = "What is the annual leave policy?"

    print("\nQUESTION:", question)

    print("\nBM25 RESULTS")
    for result in search_engine.bm25_search(question, top_k=3):
        print(result["metadata"]["source"], result["score"])

    print("\nVECTOR RESULTS")
    for result in search_engine.vector_search(question, top_k=3):
        print(result["metadata"]["source"], result["score"])

    print("\nHYBRID + RERANKER RESULTS")
    for result in search_engine.search(question):
        print(
            result["metadata"]["source"],
            result["metadata"]["page_or_section"],
            result["score"]
        )
        print(result["text"][:250])
        print("-" * 50)
