from __future__ import annotations

from app.pipeline.verifier import (
    _compare_attributes,
    _numeric_context_matches,
    _numeric_mentions,
    extract_structured_attributes,
)


def compare(claim: str, evidence: str):
    return _compare_attributes(
        extract_structured_attributes(claim),
        extract_structured_attributes(evidence),
        claim,
        evidence,
    )


def test_numeric_parser_keeps_percent_and_percentage_points_distinct():
    mentions = _numeric_mentions(
        "BERT achieved 86.7% accuracy and improved the score by 4.6 percentage points."
    )

    assert [(m["raw"], m["unit"]) for m in mentions] == [
        ("86.7%", "%"),
        ("4.6 percentage points", "percentage_points"),
    ]


def test_numeric_parser_does_not_treat_model_identifier_as_a_measurement():
    mentions = _numeric_mentions("GPT-3 contains 175 billion parameters.")

    assert len(mentions) == 1
    assert mentions[0]["value"] == 175_000_000_000
    assert mentions[0]["unit"] == "scaled_count"


def test_exact_metric_dataset_value_is_a_match():
    claim = "BERT achieved 86.7% accuracy on MultiNLI."
    evidence = "BERT achieved 86.7% accuracy on MultiNLI."

    rows, score, conflict, missing = compare(claim, evidence)

    numeric = next(row for row in rows if row.attribute == "Reported Values")
    assert numeric.match == "yes"
    assert score == 1.0
    assert conflict is False
    assert missing is False


def test_wrong_value_in_same_metric_and_dataset_is_a_conflict():
    claim = "BERT achieved 40% accuracy on MultiNLI."
    evidence = "BERT achieved 86.7% accuracy on MultiNLI."

    rows, score, conflict, missing = compare(claim, evidence)

    numeric = next(row for row in rows if row.attribute == "Reported Values")
    assert numeric.match == "no"
    assert score == 0.0
    assert conflict is True
    assert missing is True


def test_unrelated_model_parameter_count_does_not_contradict_bert_accuracy():
    claim = "BERT achieved 40% accuracy on MultiNLI."
    evidence = (
        "GPT-3 contains 175 billion parameters. "
        "BERT was evaluated on language understanding tasks."
    )

    rows, score, conflict, missing = compare(claim, evidence)

    numeric = next(row for row in rows if row.attribute == "Reported Values")
    assert numeric.match == "missing"
    assert conflict is False
    assert missing is True
    assert score == 0.0


def test_same_number_on_different_dataset_is_not_a_conflict():
    claim = "BERT achieved 86.7% accuracy on GLUE."
    evidence = "BERT achieved 86.7% accuracy on MultiNLI."

    assert _numeric_context_matches(claim, evidence) is False
    rows, _, conflict, missing = compare(claim, evidence)

    numeric = next(row for row in rows if row.attribute == "Reported Values")
    assert numeric.match == "missing"
    assert conflict is False
    assert missing is True


def test_same_number_for_different_metric_is_not_a_conflict():
    claim = "BERT achieved 86.7% accuracy on MultiNLI."
    evidence = "BERT achieved 86.7 F1 on MultiNLI."

    assert _numeric_context_matches(claim, evidence) is False
    rows, _, conflict, missing = compare(claim, evidence)

    numeric = next(row for row in rows if row.attribute == "Reported Values")
    assert numeric.match == "missing"
    assert conflict is False
    assert missing is True


def test_scaled_parameter_counts_are_compared_consistently():
    claim = "GPT-3 contains 175 billion parameters."
    evidence = "GPT-3 contains 0.175 trillion parameters."

    rows, score, conflict, missing = compare(claim, evidence)

    numeric = next(row for row in rows if row.attribute == "Reported Values")
    assert numeric.match == "yes"
    assert score == 1.0
    assert conflict is False
    assert missing is False


def test_incompatible_units_do_not_create_false_numeric_conflict():
    claim = "The Transformer was trained for 3.5 days."
    evidence = "The Transformer training run lasted 84 hours."

    rows, score, conflict, missing = compare(claim, evidence)

    numeric = next(row for row in rows if row.attribute == "Reported Values")
    assert numeric.match == "missing"
    assert score == 0.0
    assert conflict is False
    assert missing is True


def test_multiple_reported_values_are_not_all_marked_supported_when_only_one_matches():
    claim = (
        "BERT achieved 80.5% accuracy on GLUE and 86.7% accuracy on MultiNLI."
    )
    evidence = (
        "BERT achieved 80.5% accuracy on GLUE. "
        "BERT was evaluated on MultiNLI."
    )

    rows, score, conflict, missing = compare(claim, evidence)

    numeric = next(row for row in rows if row.attribute == "Reported Values")
    assert numeric.match == "partial"
    assert score == 0.5
    assert conflict is False
    assert missing is True
