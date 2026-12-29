from __future__ import annotations

import asyncio

import pytest

from app.pipeline import resolver
from app.schemas import ExistenceStatus, ParsedReference


class FakeResponse:
    def __init__(self, status_code: int, payload: dict | None = None):
        self.status_code = status_code
        self._payload = payload or {}

    def json(self):
        return self._payload


class FakeClient:
    def __init__(self, *responses: FakeResponse):
        self.responses = list(responses)
        self.calls = []

    async def get(self, url: str, **kwargs):
        self.calls.append((url, kwargs))
        if not self.responses:
            raise AssertionError("Unexpected HTTP request")
        return self.responses.pop(0)


@pytest.mark.parametrize(
    ("status_code", "expected_failure"),
    [
        (200, False),
        (404, False),  # A missing DOI is a normal miss; title search can follow.
        (400, True),
        (401, True),
        (403, True),
        (408, True),
        (429, True),
        (500, True),
        (502, True),
        (503, True),
    ],
)
def test_http_failure_classification(status_code: int, expected_failure: bool):
    response = FakeResponse(status_code)
    assert resolver._is_api_failure(response) is expected_failure


@pytest.mark.parametrize(
    "query_name",
    ["_query_crossref", "_query_openalex", "_query_semantic_scholar"],
)
def test_provider_rate_limits_are_not_cached(monkeypatch, query_name: str):
    cache_writes = []
    monkeypatch.setattr(resolver, "cache_get", lambda _key: None)
    monkeypatch.setattr(resolver, "cache_set", lambda *args: cache_writes.append(args))

    query = getattr(resolver, query_name)
    client = FakeClient(FakeResponse(429))
    ref = ParsedReference(
        id="ref_001",
        key="Smith et al., 2024",
        raw_reference="Smith et al. (2024). A Test Paper. Test Journal.",
        style="apa",
        title="A Test Paper",
        authors=["Smith, J."],
        year=2024,
        venue="Test Journal",
    )

    candidates, failed = asyncio.run(query(client, ref))

    assert candidates == []
    assert failed is True
    assert cache_writes == []


def test_crossref_doi_404_falls_back_to_title_search(monkeypatch):
    cache_writes = []
    monkeypatch.setattr(resolver, "cache_get", lambda _key: None)
    monkeypatch.setattr(resolver, "cache_set", lambda *args: cache_writes.append(args))

    client = FakeClient(
        FakeResponse(404),
        FakeResponse(
            200,
            {
                "message": {
                    "items": [
                        {
                            "title": ["A Test Paper"],
                            "author": [{"given": "Jane", "family": "Smith"}],
                            "issued": {"date-parts": [[2024]]},
                            "container-title": ["Test Journal"],
                            "DOI": "10.1234/example",
                            "URL": "https://doi.org/10.1234/example",
                        }
                    ]
                }
            },
        ),
    )
    ref = ParsedReference(
        id="ref_001",
        key="Smith, 2024",
        raw_reference="Smith, J. (2024). A Test Paper. Test Journal. DOI: 10.1234/example",
        style="apa",
        title="A Test Paper",
        authors=["Smith, J."],
        year=2024,
        venue="Test Journal",
        doi="10.1234/example",
    )

    candidates, failed = asyncio.run(resolver._query_crossref(client, ref))

    assert failed is False
    assert len(candidates) == 1
    assert candidates[0]["title"] == "A Test Paper"
    assert len(client.calls) == 2
    assert len(cache_writes) == 1


def test_partial_provider_outage_is_unavailable_not_not_found(monkeypatch):
    async def provider_failed(_client, _ref):
        return [], True

    async def provider_empty(_client, _ref):
        return [], False

    monkeypatch.setattr(resolver, "_query_crossref", provider_failed)
    monkeypatch.setattr(resolver, "_query_openalex", provider_empty)
    monkeypatch.setattr(resolver, "_query_semantic_scholar", provider_empty)
    monkeypatch.setattr(resolver, "_query_local_corpus", lambda _ref: [])

    ref = ParsedReference(
        id="ref_001",
        key="Smith et al., 2024",
        raw_reference="Smith et al. (2024). A Test Paper. Test Journal.",
        style="apa",
        title="A Test Paper",
        authors=["Smith, J."],
        year=2024,
        venue="Test Journal",
    )

    resolved, sections, had_network_failure = asyncio.run(
        resolver.resolve_reference(ref, use_live_apis=True)
    )

    assert resolved.existence_status == ExistenceStatus.VERIFICATION_UNAVAILABLE
    assert "failed" in resolved.notes.lower() or "unavailable" in resolved.notes.lower()
    assert sections == []
    assert had_network_failure is False  # Partial outage is not full offline fallback.
