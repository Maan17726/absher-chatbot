# rag_engine.py
import os
import glob
import numpy as np
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Any

EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"

class RAGEngine:
    """
    Government Knowledge Engine
    - Maps user questions to Absher services
    - Extracts rules, requirements, steps
    """

    def __init__(self, docs_root: str = "gov_docs"):
        self.docs_root = docs_root
        self.model = SentenceTransformer(EMBED_MODEL)
        self.chunks: List[str] = []
        self.meta: List[Dict[str, Any]] = []
        self.embeddings = None

    # ----------------------------------
    # Load Knowledge Base
    # ----------------------------------
    def load_corpus(self):
        files = glob.glob(
            os.path.join(self.docs_root, "**", "*.txt"),
            recursive=True
        )

        for file_path in files:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            service_name = self._extract_service_name(content)

            sections = [
                s.strip() for s in content.split("\n\n") if len(s.strip()) > 40
            ]

            for section in sections:
                self.chunks.append(section)
                self.meta.append({
                    "service": service_name,
                    "source": os.path.basename(file_path)
                })

        if self.chunks:
            self.embeddings = self.model.encode(
                self.chunks,
                convert_to_numpy=True,
                normalize_embeddings=True
            )
        else:
            self.embeddings = np.zeros((0, 768), dtype="float32")

    # ----------------------------------
    # Semantic Retrieval
    # ----------------------------------
    def retrieve(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        if self.embeddings is None or len(self.embeddings) == 0:
            return []

        q_emb = self.model.encode(
            query,
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        scores = np.dot(self.embeddings, q_emb)
        idxs = np.argsort(scores)[::-1][:top_k]

        results = []
        for i in idxs:
            results.append({
                "score": float(scores[i]),
                "text": self.chunks[i],
                "service": self.meta[i]["service"],
                "source": self.meta[i]["source"]
            })

        return results

    # ----------------------------------
    # Helpers
    # ----------------------------------
    def _extract_service_name(self, content: str) -> str:
        """
        Try to detect service name from the document
        """
        for line in content.splitlines():
            l = line.strip()
            if l.startswith("#"):
                return l.replace("#", "").strip()
            if "عنوان الخدمة" in l:
                return l.split(":", 1)[-1].strip()

        return "خدمة أبشر غير معروفة"
