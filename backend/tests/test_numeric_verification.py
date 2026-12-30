from __future__ import annotations

from app.pipeline.verifier import (
    _compare_attributes,
    _numeric_context_matches,
    _numeric_mentions,
    _normalize_dataset_label,
    _numeric_context_matches,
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



def test_glue_benchmark_and_glue_score_are_same_dataset():
    assert _normalize_dataset_label("GLUE benchmark") == "glue"
    assert _normalize_dataset_label("GLUE score") == "glue"
    assert _numeric_context_matches(
        "BERT achieves 95.8% on the GLUE benchmark.",
        "BERT_LARGE achieves an average score of 80.5% on GLUE.",
    )


def test_bert_large_is_recognized_as_bert_family_for_evidence_matching():
    assert _numeric_context_matches(
        "BERT achieves 95.8% on the GLUE benchmark.",
        "BERT_LARGE achieves an average score of 80.5% on GLUE.",
    )


def test_different_model_family_is_not_matched_even_on_same_dataset():
    assert not _numeric_context_matches(
        "BERT achieves 95.8% on the GLUE benchmark.",
        "RoBERTa achieves an average score of 80.5% on GLUE.",
    )


def test_abstract_with_multiple_results_keeps_values_with_their_datasets():
    evidence = (
        "BERT obtains new state-of-the-art results on eleven natural language "
        "processing tasks, including pushing the GLUE score to 80.5% "
        "(7.7% point absolute improvement), MultiNLI accuracy to 86.7% "
        "(4.6% absolute improvement), SQuAD v1.1 question answering Test F1 "
        "to 93.2, and SQuAD v2.0 Test F1 to 83.1."
    )
    mentions = _numeric_mentions(evidence)
    glue_value = next(m for m in mentions if m["raw"] == "80.5%")
    mnli_value = next(m for m in mentions if m["raw"] == "86.7%")

    assert "GLUE" in str(glue_value["context"])
    assert "MultiNLI" in str(mnli_value["context"])
