from __future__ import annotations

from types import SimpleNamespace

from app.pipeline import nli


def test_label_indices_use_model_metadata_not_assumed_order():
    indices = nli.label_indices_from_config(
        {
            0: "neutral",
            1: "CONTRADICTION",
            2: "entailment",
        }
    )

    assert indices == {
        "neutral": 0,
        "contradiction": 1,
        "entailment": 2,
    }


def test_generic_label_names_use_documented_model_card_order():
    indices = nli.label_indices_from_config(
        {
            0: "LABEL_0",
            1: "LABEL_1",
            2: "LABEL_2",
        }
    )

    assert indices == {
        "contradiction": 0,
        "entailment": 1,
        "neutral": 2,
    }


def test_logits_are_softmaxed_and_mapped_to_named_nli_scores():
    scores = nli.probabilities_from_logits(
        [0.0, 4.0, 1.0],
        {0: "neutral", 1: "entailment", 2: "contradiction"},
    )

    assert scores["entailment"] > scores["contradiction"]
    assert scores["entailment"] > scores["neutral"]
    assert abs(sum(scores.values()) - 1.0) < 1e-5


def test_passage_scores_are_aggregated_with_retrieval_weights():
    scores = nli.aggregate_passage_scores(
        [
            {"entailment": 0.90, "contradiction": 0.05, "neutral": 0.05},
            {"entailment": 0.10, "contradiction": 0.10, "neutral": 0.80},
        ],
        [0.9, 0.1],
    )

    assert scores is not None
    assert scores["entailment"] > 0.80
    assert abs(sum(scores.values()) - 1.0) < 1e-5


def test_predict_claim_pairs_use_passage_as_premise_and_claim_as_hypothesis(monkeypatch):
    captured = []

    def fake_predict(pairs):
        captured.extend(pairs)
        return [{"entailment": 0.8, "contradiction": 0.1, "neutral": 0.1}]

    monkeypatch.setattr(nli, "NLI_ENABLED", True)
    monkeypatch.setattr(nli, "predict_nli_pairs", fake_predict)

    passage = SimpleNamespace(text="The study reports improved accuracy.", retrieval_score=0.8)
    result = nli.predict_claim_against_passages(
        "The study reports improved accuracy.",
        [passage],
    )

    assert captured == [
        ("The study reports improved accuracy.", "The study reports improved accuracy.")
    ]
    assert result is not None
    assert result["entailment"] == 0.8


def test_predict_claim_returns_none_when_nli_is_disabled(monkeypatch):
    monkeypatch.setattr(nli, "NLI_ENABLED", False)

    result = nli.predict_claim_against_passages(
        "A claim",
        [SimpleNamespace(text="A passage", retrieval_score=0.8)],
    )

    assert result is None
