import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Tuple


def tokenize_code(text: str) -> List[str]:
    """Splits identifiers by camelCase, snake_case, and non-alphanumeric boundaries."""
    # Split camelCase and PascalCase into separate words
    s1 = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    tokens = re.findall(r"[A-Za-z0-9_]{2,}", s1)
    results = []
    for t in tokens:
        results.append(t.lower())
        # Also preserve original snake_case or specific terms
        parts = t.split("_")
        if len(parts) > 1:
            for p in parts:
                if len(p) >= 2:
                    results.append(p.lower())
    return results


@dataclass
class SearchResult:
    file_path: str
    score: float
    matched_terms: List[str]


class BM25CodeSearch:
    """Lightweight in-memory BM25 indexer for codebase token lookup."""

    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.doc_lengths: Dict[str, int] = {}
        self.doc_term_freqs: Dict[str, Counter[str]] = {}
        self.doc_count: int = 0
        self.avg_doc_length: float = 0.0
        self.inverted_index: Dict[str, List[str]] = {}

    def index_document(self, file_path: str, content: str) -> None:
        tokens = tokenize_code(content)
        length = len(tokens)
        self.doc_lengths[file_path] = length
        term_freqs = Counter(tokens)
        self.doc_term_freqs[file_path] = term_freqs

        for term in term_freqs:
            if term not in self.inverted_index:
                self.inverted_index[term] = []
            self.inverted_index[term].append(file_path)

        self.doc_count = len(self.doc_lengths)
        self.avg_doc_length = (
            sum(self.doc_lengths.values()) / self.doc_count if self.doc_count > 0 else 0.0
        )

    def search(self, query: str, top_k: int = 5) -> List[SearchResult]:
        query_tokens = tokenize_code(query)
        if not query_tokens or self.doc_count == 0:
            return []

        scores: Dict[str, float] = {}
        matched_terms: Dict[str, List[str]] = {}

        for term in set(query_tokens):
            if term not in self.inverted_index:
                continue

            matching_docs = self.inverted_index[term]
            df = len(matching_docs)
            idf = math.log(1 + (self.doc_count - df + 0.5) / (df + 0.5))

            for doc in matching_docs:
                tf = self.doc_term_freqs[doc][term]
                doc_len = self.doc_lengths[doc]
                numerator = tf * (self.k1 + 1)
                denominator = tf + self.k1 * (1 - self.b + self.b * (doc_len / self.avg_doc_length))
                term_score = idf * (numerator / denominator)

                scores[doc] = scores.get(doc, 0.0) + term_score
                if doc not in matched_terms:
                    matched_terms[doc] = []
                matched_terms[doc].append(term)

        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)[:top_k]
        return [
            SearchResult(
                file_path=doc,
                score=score,
                matched_terms=matched_terms.get(doc, []),
            )
            for doc, score in ranked
        ]