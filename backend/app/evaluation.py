from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
from typing import Any, Sequence

NLI_LABELS = ("entailment", "contradiction", "neutral")


def load_dataset(path: str | Path) -> list[dict[str, Any]]:
    """Load and validate the JSONL premise/hypothesis development set."""
    dataset_path = Path(path)
    if not dataset_path.is_file():
        raise FileNotFoundError(f"Evaluation dataset does not exist: {dataset_path}")

    records: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    with dataset_path.open("r", encoding="utf-8") as handle:
        for line_number, raw_line in enumerate(handle, start=1):
            if not raw_line.strip():
                continue
            try:
                record = json.loads(raw_line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON on line {line_number} of {dataset_path}: {exc.msg}"
                ) from exc
            if not isinstance(record, dict):
                raise ValueError(f"Line {line_number} must contain a JSON object.")

            for field in ("id", "premise", "hypothesis", "expected_label"):
                value = record.get(field)
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(
                        f"Line {line_number} must include a non-empty string '{field}'."
                    )
            if record["expected_label"] not in NLI_LABELS:
                raise ValueError(
                    f"Line {line_number} has unsupported expected_label "
                    f"{record['expected_label']!r}; choose one of {NLI_LABELS}."
                )
            if record["id"] in seen_ids:
                raise ValueError(f"Duplicate evaluation id on line {line_number}: {record['id']}")
            seen_ids.add(record["id"])
            records.append(record)

    if not records:
        raise ValueError(f"Evaluation dataset is empty: {dataset_path}")
    return records


def classification_metrics(
    gold_labels: Sequence[str],
    predicted_labels: Sequence[str],
) -> dict[str, Any]:
    """Calculate accuracy, per-class precision/recall/F1 and macro averages."""
    if len(gold_labels) != len(predicted_labels):
        raise ValueError("Gold and predicted label counts must match.")
    if not gold_labels:
        raise ValueError("At least one labelled example is required.")
    invalid = (set(gold_labels) | set(predicted_labels)) - set(NLI_LABELS)
    if invalid:
        raise ValueError(f"Unknown labels: {sorted(invalid)}")

    confusion = {
        actual: {predicted: 0 for predicted in NLI_LABELS}
        for actual in NLI_LABELS
    }
    for actual, predicted in zip(gold_labels, predicted_labels):
        confusion[actual][predicted] += 1

    per_class: dict[str, dict[str, float]] = {}
    for label in NLI_LABELS:
        true_positive = confusion[label][label]
        false_positive = sum(confusion[actual][label] for actual in NLI_LABELS if actual != label)
        false_negative = sum(confusion[label][predicted] for predicted in NLI_LABELS if predicted != label)
        precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
        recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if precision + recall else 0.0
        per_class[label] = {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "support": sum(confusion[label].values()),
        }

    macro_precision = sum(item["precision"] for item in per_class.values()) / len(NLI_LABELS)
    macro_recall = sum(item["recall"] for item in per_class.values()) / len(NLI_LABELS)
    macro_f1 = sum(item["f1"] for item in per_class.values()) / len(NLI_LABELS)
    accuracy = sum(
        confusion[label][label] for label in NLI_LABELS
    ) / len(gold_labels)

    return {
        "count": len(gold_labels),
        "accuracy": round(accuracy, 4),
        "macro_precision": round(macro_precision, 4),
        "macro_recall": round(macro_recall, 4),
        "macro_f1": round(macro_f1, 4),
        "per_class": per_class,
        "confusion_matrix": confusion,
    }


def build_evaluation_report(
    records: Sequence[dict[str, Any]],
    score_rows: Sequence[dict[str, float]],
    model_name: str,
) -> dict[str, Any]:
    """Turn model score rows into a transparent, reproducible evaluation report."""
    if len(records) != len(score_rows):
        raise ValueError("The number of model predictions must match the dataset size.")

    details: list[dict[str, Any]] = []
    gold_labels: list[str] = []
    predicted_labels: list[str] = []

    for record, scores in zip(records, score_rows):
        missing_labels = set(NLI_LABELS) - set(scores)
        if missing_labels:
            raise ValueError(
                f"Missing NLI scores for evaluation case {record['id']}: {sorted(missing_labels)}"
            )
        normalized: dict[str, float] = {}
        for label in NLI_LABELS:
            value = float(scores[label])
            if not math.isfinite(value) or value < 0.0 or value > 1.0:
                raise ValueError(f"Invalid {label} score for evaluation case {record['id']}.")
            normalized[label] = round(value, 6)

        predicted = max(NLI_LABELS, key=lambda label: normalized[label])
        expected = record["expected_label"]
        gold_labels.append(expected)
        predicted_labels.append(predicted)
        details.append({
            "id": record["id"],
            "paper_title": record.get("paper_title"),
            "source_url": record.get("source_url"),
            "premise": record["premise"],
            "hypothesis": record["hypothesis"],
            "expected": expected,
            "predicted": predicted,
            "correct": expected == predicted,
            "scores": normalized,
        })

    return {
        "model": model_name,
        "evaluation_scope": (
            "Three-way NLI on supplied evidence-premise and claim-hypothesis pairs only. "
            "This does not evaluate claim extraction, citation resolution, evidence retrieval, "
            "structured verification rules, or end-to-end ClaimTrace verdicts."
        ),
        "dataset_notice": (
            "Small hand-authored development fixtures based on public-paper findings and "
            "deliberately altered or out-of-scope claims. They are not independently annotated, "
            "not a held-out benchmark, and not suitable for research-grade performance claims."
        ),
        "scores_are_calibrated_probabilities": False,
        "score_notice": "NLI softmax scores are model outputs, not calibrated probabilities.",
        "metrics": classification_metrics(gold_labels, predicted_labels),
        "examples": details,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate the optional ClaimTrace NLI model on a local JSONL development set."
    )
    parser.add_argument(
        "--dataset",
        default="evaluation/scientific_nli_dev.jsonl",
        help="Path to a JSONL file (relative to the backend directory by default).",
    )
    parser.add_argument("--output", help="Optional path to write the JSON report.")
    args = parser.parse_args(argv)

    enabled = os.getenv("CLAIMTRACE_NLI_ENABLED", "false").strip().lower()
    if enabled not in {"1", "true", "yes", "on"}:
        parser.error("Set CLAIMTRACE_NLI_ENABLED=true before running the real-model evaluation.")

    records = load_dataset(args.dataset)

    # Import after checking the environment so the NLI module sees the enabled setting.
    from .config import NLI_MODEL_NAME
    from .pipeline.nli import nli_runtime_info, predict_nli_pairs

    pairs = [(record["premise"], record["hypothesis"]) for record in records]
    predictions = predict_nli_pairs(pairs)
    if predictions is None:
        runtime = nli_runtime_info()
        reason = runtime.get("load_error") or "No NLI scores were returned."
        parser.exit(2, f"NLI inference failed: {reason}\\n")

    report = build_evaluation_report(records, predictions, NLI_MODEL_NAME)
    report["runtime"] = nli_runtime_info()
    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    print(rendered)

    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(rendered + "\n", encoding="utf-8")
        print(f"\nSaved evaluation report to {output_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
