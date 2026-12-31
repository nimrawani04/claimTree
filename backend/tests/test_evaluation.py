from __future__ import annotations

import json

import pytest

from app.evaluation import (
    NLI_LABELS,
    build_evaluation_report,
    classification_metrics,
    load_dataset,
)


def test_classification_metrics_reports_confusion_and_macro_scores():
    metrics = classification_metrics(
        ["entailment", "contradiction", "neutral", "neutral"],
        ["entailment", "neutral", "neutral", "contradiction"],
    )

    assert metrics["count"] == 4
    assert metrics["accuracy"] == 0.5
    assert metrics["confusion_matrix"]["contradiction"]["neutral"] == 1
    assert metrics["confusion_matrix"]["neutral"]["contradiction"] == 1
    assert set(metrics["per_class"]) == set(NLI_LABELS)
    assert 0.0 <= metrics["macro_f1"] <= 1.0


def test_classification_metrics_reject_mismatched_or_unknown_labels():
    with pytest.raises(ValueError, match="counts must match"):
        classification_metrics(["entailment"], [])

    with pytest.raises(ValueError, match="Unknown labels"):
        classification_metrics(["other"], ["neutral"])


def test_build_evaluation_report_uses_highest_scoring_nli_label():
    records = [
        {
            "id": "case-1",
            "premise": "Evidence",
            "hypothesis": "Claim",
            "expected_label": "entailment",
        }
    ]
    report = build_evaluation_report(
        records,
        [{"entailment": 0.8, "contradiction": 0.1, "neutral": 0.1}],
        "test-model",
    )

    assert report["model"] == "test-model"
    assert report["metrics"]["accuracy"] == 1.0
    assert report["examples"][0]["predicted"] == "entailment"
    assert "not independently annotated" in report["dataset_notice"]


def test_build_evaluation_report_rejects_invalid_scores():
    records = [
        {
            "id": "case-1",
            "premise": "Evidence",
            "hypothesis": "Claim",
            "expected_label": "neutral",
        }
    ]
    with pytest.raises(ValueError, match="Invalid entailment score"):
        build_evaluation_report(
            records,
            [{"entailment": float("nan"), "contradiction": 0.1, "neutral": 0.9}],
            "test-model",
        )


def test_load_dataset_validates_unique_ids_and_labels(tmp_path):
    dataset = tmp_path / "cases.jsonl"
    record = {
        "id": "same",
        "premise": "Evidence",
        "hypothesis": "Claim",
        "expected_label": "neutral",
    }
    dataset.write_text(json.dumps(record) + "\n" + json.dumps(record) + "\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Duplicate evaluation id"):
        load_dataset(dataset)



def test_bundled_development_dataset_has_all_three_labels():
    from pathlib import Path

    dataset_path = Path(__file__).parents[1] / "evaluation" / "scientific_nli_dev.jsonl"
    records = load_dataset(dataset_path)

    assert len(records) == 12
    assert {record["expected_label"] for record in records} == set(NLI_LABELS)
    assert all(record.get("source_url") for record in records)
