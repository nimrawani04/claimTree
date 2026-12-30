from __future__ import annotations

import logging
import math
import threading
from typing import Any, Iterable, Optional

from ..config import (
    NLI_BATCH_SIZE,
    NLI_DEVICE,
    NLI_ENABLED,
    NLI_MAX_LENGTH,
    NLI_MODEL_NAME,
    NLI_NUM_THREADS,
)

logger = logging.getLogger(__name__)

# The model card documents this fallback order for checkpoints whose config
# still exposes generic LABEL_0/LABEL_1/LABEL_2 names.
MODEL_CARD_LABEL_ORDER = ("contradiction", "entailment", "neutral")

_MODEL: Any = None
_TOKENIZER: Any = None
_TORCH: Any = None
_DEVICE: Optional[str] = None
_LABEL_INDICES: Optional[dict[str, int]] = None
_LOAD_ERROR: Optional[str] = None
_MODEL_LOCK = threading.RLock()


def label_indices_from_config(id2label: dict[Any, str] | None) -> dict[str, int]:
    """Resolve class indexes from model metadata, with the model-card order as fallback."""
    resolved: dict[str, int] = {}
    for raw_index, raw_label in (id2label or {}).items():
        label = str(raw_label).strip().lower().replace("_", " ").replace("-", " ")
        index = int(raw_index)
        if "contrad" in label:
            resolved["contradiction"] = index
        elif "entail" in label:
            resolved["entailment"] = index
        elif "neutral" in label:
            resolved["neutral"] = index

    if set(resolved) == {"contradiction", "entailment", "neutral"}:
        return resolved

    return {label: index for index, label in enumerate(MODEL_CARD_LABEL_ORDER)}


def probabilities_from_logits(
    logits: Iterable[float],
    id2label: dict[Any, str] | None = None,
) -> dict[str, float]:
    """Apply a numerically stable softmax and name the three NLI classes."""
    values = [float(value) for value in logits]
    if len(values) != 3:
        raise ValueError(f"Expected exactly 3 NLI logits, received {len(values)}.")

    maximum = max(values)
    exponentials = [math.exp(value - maximum) for value in values]
    denominator = sum(exponentials)
    probabilities = [value / denominator for value in exponentials]
    indices = label_indices_from_config(id2label)
    return {
        label: round(probabilities[index], 6)
        for label, index in indices.items()
    }


def aggregate_passage_scores(
    scores: list[dict[str, float]],
    weights: list[float] | None = None,
) -> dict[str, float] | None:
    """Combine passage-level NLI distributions using retrieval relevance as a weight."""
    if not scores:
        return None
    if weights is None:
        weights = [1.0] * len(scores)
    if len(weights) != len(scores):
        raise ValueError("The number of NLI scores and weights must match.")

    labels = ("entailment", "contradiction", "neutral")
    safe_weights = [max(0.0, float(weight)) for weight in weights]
    total_weight = sum(safe_weights)
    if total_weight == 0:
        safe_weights = [1.0] * len(scores)
        total_weight = float(len(scores))

    aggregated = {
        label: sum(
            float(score.get(label, 0.0)) * weight
            for score, weight in zip(scores, safe_weights)
        ) / total_weight
        for label in labels
    }
    total = sum(aggregated.values())
    if total <= 0:
        return None
    return {label: round(value / total, 6) for label, value in aggregated.items()}


def _load_model() -> tuple[Any, Any, Any, str, dict[str, int]]:
    global _MODEL, _TOKENIZER, _TORCH, _DEVICE, _LABEL_INDICES, _LOAD_ERROR
    with _MODEL_LOCK:
        if _MODEL is not None:
            return _TOKENIZER, _MODEL, _TORCH, str(_DEVICE), dict(_LABEL_INDICES or {})
        if _LOAD_ERROR:
            raise RuntimeError(_LOAD_ERROR)

        try:
            import torch
            from transformers import AutoModelForSequenceClassification, AutoTokenizer

            requested_device = NLI_DEVICE
            if requested_device == "auto":
                device = "cuda" if torch.cuda.is_available() else "cpu"
            elif requested_device.startswith("cuda") and not torch.cuda.is_available():
                raise RuntimeError(
                    "CLAIMTRACE_NLI_DEVICE requests CUDA, but CUDA is not available. "
                    "Set it to cpu or auto."
                )
            elif requested_device == "mps" and not getattr(torch.backends, "mps", None):
                raise RuntimeError("CLAIMTRACE_NLI_DEVICE=mps is not supported by this PyTorch build.")
            else:
                device = requested_device

            if device == "mps" and not torch.backends.mps.is_available():
                raise RuntimeError("CLAIMTRACE_NLI_DEVICE=mps was requested, but MPS is unavailable.")

            tokenizer = AutoTokenizer.from_pretrained(NLI_MODEL_NAME)
            model = AutoModelForSequenceClassification.from_pretrained(NLI_MODEL_NAME)
            model.to(device)
            model.eval()
            torch.set_num_threads(max(1, NLI_NUM_THREADS))

            indices = label_indices_from_config(getattr(model.config, "id2label", None))
            num_labels = int(getattr(model.config, "num_labels", 3))
            if num_labels != 3 or set(indices.values()) != {0, 1, 2}:
                raise RuntimeError(
                    "The configured NLI model must expose exactly three classes "
                    "with indexes 0, 1, and 2 (contradiction, entailment, neutral)."
                )

            _TOKENIZER, _MODEL, _TORCH = tokenizer, model, torch
            _DEVICE, _LABEL_INDICES = device, indices
            return tokenizer, model, torch, device, indices
        except Exception as exc:
            _LOAD_ERROR = (
                f"Could not load optional NLI model '{NLI_MODEL_NAME}': {exc}. "
                "Install backend/requirements-nli.txt, check model access, or disable CLAIMTRACE_NLI_ENABLED."
            )
            raise RuntimeError(_LOAD_ERROR) from exc


def predict_nli_pairs(
    premise_hypothesis_pairs: list[tuple[str, str]],
) -> list[dict[str, float]] | None:
    """Run batched NLI. Premise is the retrieved passage; hypothesis is the claim."""
    if not NLI_ENABLED or not premise_hypothesis_pairs:
        return None

    try:
        # Avoid retrying and re-logging a permanent load failure for every claim.
        with _MODEL_LOCK:
            if _LOAD_ERROR:
                return None
        tokenizer, model, torch, device, indices = _load_model()
        output: list[dict[str, float]] = []
        for start in range(0, len(premise_hypothesis_pairs), max(1, NLI_BATCH_SIZE)):
            batch = premise_hypothesis_pairs[start : start + max(1, NLI_BATCH_SIZE)]
            premises = [premise for premise, _ in batch]
            hypotheses = [hypothesis for _, hypothesis in batch]
            # The tokenizer and model are shared by concurrent FastAPI requests.
            # Guard both encoding and inference so shared mutable state is never
            # accessed concurrently.
            with _MODEL_LOCK:
                encoded = tokenizer(
                    premises,
                    hypotheses,
                    padding=True,
                    truncation=True,
                    max_length=NLI_MAX_LENGTH,
                    return_tensors="pt",
                )
                encoded = {key: value.to(device) for key, value in encoded.items()}
                with torch.inference_mode():
                    logits = model(**encoded).logits.detach().cpu().tolist()
            output.extend(
                probabilities_from_logits(row, {index: label for label, index in indices.items()})
                for row in logits
            )
        return output
    except Exception:
        logger.exception("NLI inference failed; the verifier will use its safe heuristic fallback.")
        return None


def predict_claim_against_passages(
    claim_text: str,
    passages: list[Any],
) -> dict[str, float] | None:
    """Compare a claim hypothesis with every retrieved evidence premise."""
    if not NLI_ENABLED or not passages:
        return None
    pairs = [(passage.text, claim_text) for passage in passages]
    passage_scores = predict_nli_pairs(pairs)
    if passage_scores is None:
        return None
    weights = [max(float(getattr(passage, "retrieval_score", 0.0)), 0.05) for passage in passages]
    return aggregate_passage_scores(passage_scores, weights)


def nli_runtime_info() -> dict[str, Any]:
    with _MODEL_LOCK:
        return {
            "enabled": NLI_ENABLED,
            "model": NLI_MODEL_NAME,
            "device": _DEVICE or NLI_DEVICE,
            "loaded": _MODEL is not None,
            "load_error": _LOAD_ERROR,
        }
