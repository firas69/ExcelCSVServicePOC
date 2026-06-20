"""Session-local lexical and semantic proposals with deterministic identity gates."""
from dataclasses import dataclass, replace
from hashlib import sha256
from types import MappingProxyType
import os
from pathlib import Path
import unicodedata

import numpy as np
from rapidfuzz.fuzz import token_sort_ratio

from .attributes import SIZE, PACK
from .matcher import conflicts

MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
NORMALIZER_VERSION = "identity-text-v1"


@dataclass(frozen=True)
class MatchConfig:
    search_depth: int = 10
    display_depth: int = 3
    blocked_depth: int = 2
    ambiguity_gap: float = 0.05
    max_pool: int = 500


@dataclass(frozen=True)
class Candidate:
    internal_id: str
    supplier_id: str
    lexical_score: float
    cosine_score: float | None
    rank_score: float
    lexical_top10: bool
    semantic_top10: bool
    shown_rank: int | None
    identity_gate: str
    attribute_evidence: tuple
    conflicts: tuple[str, ...]


@dataclass(frozen=True)
class RetrievalResult:
    run_id: str
    revision: int
    mode: str
    model_revision: str | None
    candidates_by_internal_id: object
    blocked_evidence_by_internal_id: object
    union_by_internal_id: object
    ambiguous_by_internal_id: object
    degraded_reason: str | None


def normalized_text(product):
    attributes = product.attributes
    tokens = []
    for key in ("brand", "model", "manufacturer_ref", "capacity", "pack_quantity"):
        tokens.extend(sorted(attributes.values(key)))
    name = str(product.row.fields.get("product_name") or "")
    # Parsed units and pack counts already occur in canonical form above.
    name = PACK.sub(" ", SIZE.sub(" ", name))
    tokens.extend((name, str(product.row.fields.get("category") or "")))
    return " ".join(unicodedata.normalize("NFKC", " ".join(tokens)).casefold().split())


class LocalEmbedder:
    """Lazy CPU loading. The directory must be the verified M01 pinned artifact."""
    revision = REVISION

    def __init__(self, directory):
        self.directory = str(Path(directory).resolve())
        self.model = None

    def encode(self, texts):
        if self.model is None:
            os.environ["HF_HUB_OFFLINE"] = "1"
            os.environ["TRANSFORMERS_OFFLINE"] = "1"
            import torch
            from sentence_transformers import SentenceTransformer
            torch.set_num_threads(4)
            self.model = SentenceTransformer(self.directory, device="cpu", local_files_only=True)
            self.model.max_seq_length = 128
        return self.model.encode(texts, batch_size=32, convert_to_numpy=True,
                                 normalize_embeddings=True, show_progress_bar=False)


class VectorCache:
    """Owned by one UI session. A new ledger clears all retained vectors."""
    def __init__(self):
        self.run_id = None
        self.vectors = {}

    def encode(self, texts, embedder, run_id):
        if self.run_id != run_id:
            self.vectors.clear()
            self.run_id = run_id
        if embedder.revision != REVISION:
            raise ValueError("model_revision_mismatch")
        keys = [(NORMALIZER_VERSION, REVISION, sha256(t.encode()).hexdigest()) for t in texts]
        missing = dict((k, t) for k, t in zip(keys, texts) if k not in self.vectors)
        if missing:
            vectors = validate_vectors(embedder.encode(list(missing.values())), len(missing))
            self.vectors.update(zip(missing, vectors))
        return validate_vectors([self.vectors[k] for k in keys], len(keys))


def validate_vectors(values, count):
    vectors = np.asarray(values, dtype=np.float64)
    if vectors.shape != (count, 384) or not np.isfinite(vectors).all():
        raise ValueError("invalid_vector_shape_or_values")
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    if not np.isfinite(norms).all() or (norms == 0).any():
        raise ValueError("invalid_vector_norm")
    return vectors / norms


def retrieve_candidates(ledger, config=None, embedder=None, cache=None):
    config = config or MatchConfig()
    if config != MatchConfig():
        raise ValueError("P0 retrieval configuration is fixed.")
    run_id, revision, internal, supplier, rejected = ledger.retrieval_pool()
    if max(len(internal), len(supplier)) > config.max_pool:
        raise ValueError("Retrieval supports at most 500 unmatched valid rows per side.")
    left = list(internal.values())
    right = list(supplier.values())
    texts = [normalized_text(p) for p in left + right]
    cosine = None
    reason = "model_unavailable" if embedder is None else None
    if embedder is not None and left and right:
        try:
            vectors = (cache or VectorCache()).encode(texts, embedder, run_id)
            cosine = np.clip(vectors[:len(left)] @ vectors[len(left):].T, -1, 1)
        except Exception as error:
            # Avoid exposing source text or provider exception messages in UI/logs.
            reason = "semantic_failure_" + type(error).__name__
    mode = "hybrid" if cosine is not None else "lexical_fallback"
    if reason is None and cosine is None:
        reason = "empty_pool"
    proposals, blocked, unions, ambiguous = {}, {}, {}, {}
    for i, product in enumerate(left):
        iid = product.row.row_id
        scores = {j: token_sort_ratio(texts[i], texts[len(left) + j]) / 100
                  for j, other in enumerate(right) if (iid, other.row.row_id) not in rejected}
        lexical = sorted(scores, key=lambda j: (-scores[j], right[j].row.row_id))[:config.search_depth]
        semantic = []
        if cosine is not None:
            semantic = sorted(scores, key=lambda j: (-cosine[i, j], right[j].row.row_id))[:config.search_depth]
        candidates = []
        for j in set(lexical) | set(semantic):
            other = right[j]
            problems = conflicts(product, other)
            similarity = float(cosine[i, j]) if cosine is not None else None
            rank = scores[j] if similarity is None else 0.5 * scores[j] + 0.25 * (similarity + 1)
            candidates.append(Candidate(iid, other.row.row_id, scores[j], similarity, rank,
                                       j in lexical, j in semantic, None,
                                       "blocked" if problems else "eligible",
                                       (product.attributes.evidence, other.attributes.evidence), problems))
        candidates.sort(key=lambda c: (-c.rank_score, c.supplier_id))
        unions[iid] = tuple(candidates)
        eligible = [c for c in candidates if not c.conflicts][:config.display_depth]
        rejected_evidence = [c for c in candidates if c.conflicts][:config.blocked_depth]
        proposals[iid] = tuple(replace(c, shown_rank=k + 1) for k, c in enumerate(eligible))
        blocked[iid] = tuple(replace(c, shown_rank=k + 1) for k, c in enumerate(rejected_evidence))
        ambiguous[iid] = len(eligible) > 1 and eligible[0].rank_score - eligible[1].rank_score <= config.ambiguity_gap
    installed_revision = ledger.set_proposals(
        [(c.internal_id, c.supplier_id) for group in proposals.values() for c in group],
        run_id=run_id, expected_revision=revision)
    return RetrievalResult(run_id, installed_revision, mode, REVISION if cosine is not None else None,
                           MappingProxyType(proposals), MappingProxyType(blocked), MappingProxyType(unions),
                           MappingProxyType(ambiguous), reason)
