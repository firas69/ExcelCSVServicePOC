"""Fetch one pinned CPU model and measure an offline bilingual smoke trial."""

import argparse
import hashlib
import json
import os
import platform
import shutil
import tempfile
import time
import urllib.request
from importlib.metadata import version
from pathlib import Path

MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
FILES = ("README.md", "config.json", "modules.json", "config_sentence_transformers.json",
         "sentence_bert_config.json", "1_Pooling/config.json", "tokenizer_config.json",
         "tokenizer.json", "special_tokens_map.json", "sentencepiece.bpe.model", "model.safetensors")
TEXTS = ["Bicycle bell", "Sonnette de vélo", "Rain jacket"]


def fetch(directory: Path) -> dict:
    """Install verified files from a single Hub commit. Return byte counts per fetch."""
    tree_url = f"https://huggingface.co/api/models/{MODEL}/tree/{REVISION}?recursive=true"
    with urllib.request.urlopen(tree_url, timeout=60) as response:
        tree = {entry["path"]: entry for entry in json.load(response)}
    downloaded = 0
    for name in FILES:
        meta = tree[name]
        size = meta["size"]
        target = directory / name
        target.parent.mkdir(parents=True, exist_ok=True)
        expected = meta["lfs"]["oid"] if "lfs" in meta else meta["oid"]

        def digest(path: Path) -> str:
            if "lfs" in meta:
                with path.open("rb") as source:
                    return hashlib.file_digest(source, "sha256").hexdigest()
            return hashlib.sha1(f"blob {size}\0".encode() + path.read_bytes()).hexdigest()

        if target.is_file() and target.stat().st_size == size and digest(target) == expected:
            continue
        partial = target.with_suffix(target.suffix + ".part")
        url = f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}"
        with urllib.request.urlopen(url, timeout=120) as source, partial.open("wb") as output:
            shutil.copyfileobj(source, output)
        if partial.stat().st_size != size or digest(partial) != expected:
            raise ValueError(f"Incomplete or mismatched model file: {name}")
        partial.replace(target)
        downloaded += size
    return {"revision": REVISION, "downloaded_payload_bytes": downloaded,
            "artifact_bytes": sum(tree[name]["size"] for name in FILES)}


def trial(directory: Path) -> dict:
    """Load local weights on CPU and time first/repeated encoding in this process."""
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    started = time.perf_counter()
    import numpy as np
    import psutil
    import torch
    from rapidfuzz import fuzz
    from sentence_transformers import SentenceTransformer

    torch.set_num_threads(min(os.cpu_count() or 1, 4))
    model = SentenceTransformer(str(directory.resolve()), device="cpu", local_files_only=True)
    loaded = time.perf_counter()
    first = model.encode(TEXTS, normalize_embeddings=True, show_progress_bar=False)
    encoded = time.perf_counter()
    second = model.encode(TEXTS, normalize_embeddings=True, show_progress_bar=False)
    warm = time.perf_counter() - encoded
    if (first.shape != (len(TEXTS), 384) or not np.isfinite(first).all()
            or not np.allclose(np.linalg.norm(first, axis=1), 1) or not np.allclose(first, second)):
        raise ValueError("Unexpected shape, normalization, or nondeterministic CPU result")
    cap_start = time.perf_counter()
    # Exercise the planned CPU ceiling with disposable texts separate from all labels.
    left = [f"Bicycle bell batch {i}" for i in range(500)]
    right = [f"Sonnette de vélo lot {i}" for i in range(500)]
    vectors = model.encode(left + right, normalize_embeddings=True, batch_size=32, show_progress_bar=False)
    scores = vectors[:500] @ vectors[500:].T
    if scores.shape != (500, 500) or not np.isfinite(scores).all():
        raise ValueError("Invalid capped cosine matrix")
    cap_seconds = time.perf_counter() - cap_start
    memory = psutil.Process().memory_info()
    # Windows peak working set includes native tensor allocations.
    peak = getattr(memory, "peak_wset", None)
    if peak is None:
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        if platform.system() != "Darwin":
            peak *= 1024
    with tempfile.TemporaryDirectory() as empty:
        try:
            SentenceTransformer(MODEL, revision=REVISION, cache_folder=empty, device="cpu",
                                local_files_only=True)
        except OSError as error:
            missing = type(error).__name__
            lexical = [fuzz.token_sort_ratio(TEXTS[0].casefold(), text.casefold()) for text in TEXTS[1:]]
        else:
            raise RuntimeError("Missing-weights probe unexpectedly loaded a model")
    return {"model": MODEL, "revision": REVISION, "device": "cpu", "offline": True,
            "python": platform.python_version(), "cpu": platform.processor(),
            "packages": {name: version(name) for name in ("sentence-transformers", "torch", "numpy", "psutil", "RapidFuzz")},
            "texts": TEXTS, "shape": list(first.shape), "cosines_to_first": (first @ first[0]).tolist(),
            "import_and_load_seconds": loaded - started, "first_encode_seconds": encoded - loaded,
            "warm_encode_seconds": warm, "peak_process_rss_bytes": peak,
            "cpu_threads": torch.get_num_threads(), "batch_size": 32,
            "cap_matrix_shape": list(scores.shape), "cap_encode_and_cosine_seconds": cap_seconds,
            "missing_weights_exception": missing, "trial_mode_on_missing_weights": "lexical_fallback",
            "fallback_token_sort_scores_0_to_100": lexical}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["fetch", "trial"])
    parser.add_argument("directory", type=Path, help="Model directory for this pinned revision")
    args = parser.parse_args()
    result = fetch(args.directory) if args.operation == "fetch" else trial(args.directory)
    print(json.dumps(result, indent=2))
