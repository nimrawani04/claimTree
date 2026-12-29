from __future__ import annotations

import asyncio
import difflib
import re
from typing import Any, Optional

import httpx

from ..config import REQUEST_TIMEOUT_SECONDS, USER_AGENT
from ..db import cache_get, cache_set
from ..samples.sample_cases import VERIFIED_REFERENCE_CORPUS
from ..schemas import ExistenceStatus, MetadataComparison, ParsedReference, ResolvedReference


def _is_api_failure(response: httpx.Response) -> bool:
    """Return True for HTTP responses that make a metadata search inconclusive.

    A DOI 404 is a normal miss (the resolver can fall back to title search).
    Rate limits, authentication/permission failures, timeouts, and server errors
    must never be interpreted as evidence that a publication does not exist.
    """
    status = response.status_code
    return status in {401, 403, 408, 425, 429} or status >= 500 or (400 <= status < 500 and status != 404)


def _norm_text(s: Optional[str]) -> str:
    if not s:
        return ""
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _norm_doi(doi: Optional[str]) -> str:
    if not doi:
        return ""
    s = doi.strip().lower()
    s = re.sub(r"^https?://(dx\.)?doi\.org/", "", s)
    s = re.sub(r"^doi:\s*", "", s)
    return s.rstrip(".,);")


def _title_similarity(a: Optional[str], b: Optional[str]) -> float:
    na, nb = _norm_text(a), _norm_text(b)
    if not na or not nb:
        return 0.0
    seq = difflib.SequenceMatcher(None, na, nb).ratio()
    ta, tb = set(na.split()), set(nb.split())
    jaccard = len(ta & tb) / max(len(ta | tb), 1)
    return round(0.6 * seq + 0.4 * jaccard, 4)


def _surname(name: str) -> str:
    name = name.strip().replace("et al.", "").strip()
    if "," in name:
        return _norm_text(name.split(",")[0])
    tokens = _norm_text(name).split()
    return tokens[-1] if tokens else ""


def _author_similarity(supplied: list[str], candidate: list[str]) -> float:
    if not supplied or not candidate:
        return 0.5 if not supplied else 0.0
    s_set = {_surname(a) for a in supplied if _surname(a)}
    c_set = {_surname(a) for a in candidate if _surname(a)}
    if not s_set or not c_set:
        return 0.0
    overlap = len(s_set & c_set) / len(s_set)
    return round(min(1.0, overlap), 4)


def _reconstruct_openalex_abstract(inverted_index: Optional[dict[str, list[int]]]) -> Optional[str]:
    if not inverted_index:
        return None
    words: dict[int, str] = {}
    for word, positions in inverted_index.items():
        for pos in positions:
            words[pos] = word
    if not words:
        return None
    return " ".join(words[i] for i in sorted(words.keys()))


def _score_candidate(ref: ParsedReference, cand: dict[str, Any]) -> tuple[float, MetadataComparison]:
    t_score = _title_similarity(ref.title, cand.get("title")) if ref.title else None
    a_score = _author_similarity(ref.authors, cand.get("authors", [])) if ref.authors else None

    y_score: Optional[float] = None
    if ref.year and cand.get("year"):
        diff = abs(ref.year - int(cand["year"]))
        y_score = 1.0 if diff == 0 else (0.5 if diff == 1 else 0.0)

    d_score: Optional[float] = None
    if ref.doi and cand.get("doi"):
        d_score = 1.0 if _norm_doi(ref.doi) == _norm_doi(cand.get("doi")) else 0.0

    # Weighted formula from blueprint: S = 0.50 T + 0.25 A + 0.15 Y + 0.10 D
    # Re-normalize over available fields so missing supplied fields do not unfairly tank score
    weights = [
        (0.50, t_score),
        (0.25, a_score),
        (0.15, y_score),
        (0.10, d_score),
    ]
    total_w = sum(w for w, v in weights if v is not None)
    overall = round(sum(w * v for w, v in weights if v is not None) / total_w, 4) if total_w > 0 else 0.0

    discrepancies: list[str] = []
    if t_score is not None and t_score < 0.85:
        discrepancies.append(f"Title differs (similarity {t_score:.2f}).")
    if a_score is not None and a_score < 0.70:
        discrepancies.append(f"Author list differs from retrieved record (overlap {a_score:.2f}).")
    if y_score is not None and y_score < 1.0:
        discrepancies.append(f"Publication year mismatch: supplied {ref.year}, retrieved {cand.get('year')}.")
    if d_score is not None and d_score < 1.0:
        discrepancies.append(f"DOI mismatch: supplied '{ref.doi}', retrieved '{cand.get('doi')}'.")

    return overall, MetadataComparison(
        title_match=t_score,
        author_match=a_score,
        year_match=y_score,
        doi_match=d_score,
        overall_score=overall,
        discrepancies=discrepancies,
    )


async def _query_crossref(client: httpx.AsyncClient, ref: ParsedReference) -> tuple[list[dict[str, Any]], bool]:
    query_key = _norm_doi(ref.doi) if ref.doi else _norm_text(ref.title or ref.raw_reference)
    if not query_key:
        return [], False
    cache_key = f"crossref:{query_key}"
    cached = cache_get(cache_key)
    if cached is not None:
        return cached, False

    try:
        headers = {"User-Agent": USER_AGENT}
        items: list[dict[str, Any]] = []
        if ref.doi:
            resp = await client.get(f"https://api.crossref.org/works/{_norm_doi(ref.doi)}", headers=headers)
            if _is_api_failure(resp):
                return [], True
            if resp.status_code == 200:
                msg = resp.json().get("message", {})
                items = [msg]
        if not items:
            q = ref.title or f"{' '.join(ref.authors[:2])} {ref.year or ''}".strip()
            resp = await client.get(
                "https://api.crossref.org/works",
                params={"query.bibliographic": q, "rows": 3},
                headers=headers,
            )
            if _is_api_failure(resp):
                return [], True
            if resp.status_code == 200:
                items = resp.json().get("message", {}).get("items", [])

        parsed: list[dict[str, Any]] = []
        for it in items:
            titles = it.get("title") or []
            title = titles[0] if titles else None
            authors = [
                f"{a.get('given', '')} {a.get('family', '')}".strip()
                for a in it.get("author", [])
                if a.get("family") or a.get("given")
            ]
            year = None
            for date_key in ("published-print", "published-online", "issued", "created"):
                dp = it.get(date_key, {}).get("date-parts")
                if dp and dp[0] and isinstance(dp[0][0], int):
                    year = dp[0][0]
                    break
            venues = it.get("container-title") or []
            parsed.append(
                {
                    "title": title,
                    "authors": authors,
                    "year": year,
                    "venue": venues[0] if venues else None,
                    "doi": it.get("DOI"),
                    "url": it.get("URL"),
                    "open_access_url": None,
                    "abstract": re.sub(r"<[^>]+>", "", it.get("abstract") or "").strip() or None,
                    "source": "Crossref",
                }
            )
        cache_set(cache_key, "Crossref", parsed)
        return parsed, False
    except Exception:
        return [], True


async def _query_openalex(client: httpx.AsyncClient, ref: ParsedReference) -> tuple[list[dict[str, Any]], bool]:
    query_key = _norm_doi(ref.doi) if ref.doi else _norm_text(ref.title or ref.raw_reference)
    if not query_key:
        return [], False
    cache_key = f"openalex:{query_key}"
    cached = cache_get(cache_key)
    if cached is not None:
        return cached, False

    try:
        headers = {"User-Agent": USER_AGENT}
        results: list[dict[str, Any]] = []
        q = ref.title or f"{' '.join(ref.authors[:2])} {ref.year or ''}".strip()
        params: dict[str, Any] = {"search": q, "per-page": 3}
        if ref.doi:
            resp = await client.get(
                f"https://api.openalex.org/works/https://doi.org/{_norm_doi(ref.doi)}",
                headers=headers,
            )
            if _is_api_failure(resp):
                return [], True
            if resp.status_code == 200:
                results = [resp.json()]
        if not results:
            resp = await client.get("https://api.openalex.org/works", params=params, headers=headers)
            if _is_api_failure(resp):
                return [], True
            if resp.status_code == 200:
                results = resp.json().get("results", [])

        parsed: list[dict[str, Any]] = []
        for it in results:
            authors = [
                a.get("author", {}).get("display_name", "").strip()
                for a in it.get("authorships", [])
                if a.get("author", {}).get("display_name")
            ]
            oa = it.get("open_access") or {}
            primary_loc = it.get("primary_location") or {}
            venue = (primary_loc.get("source") or {}).get("display_name")
            parsed.append(
                {
                    "title": it.get("title"),
                    "authors": authors,
                    "year": it.get("publication_year"),
                    "venue": venue,
                    "doi": _norm_doi(it.get("doi")) or None,
                    "url": it.get("id"),
                    "open_access_url": oa.get("oa_url"),
                    "abstract": _reconstruct_openalex_abstract(it.get("abstract_inverted_index")),
                    "source": "OpenAlex",
                }
            )
        cache_set(cache_key, "OpenAlex", parsed)
        return parsed, False
    except Exception:
        return [], True


async def _query_semantic_scholar(client: httpx.AsyncClient, ref: ParsedReference) -> tuple[list[dict[str, Any]], bool]:
    query_key = _norm_doi(ref.doi) if ref.doi else _norm_text(ref.title or ref.raw_reference)
    if not query_key:
        return [], False
    cache_key = f"s2:{query_key}"
    cached = cache_get(cache_key)
    if cached is not None:
        return cached, False

    try:
        headers = {"User-Agent": USER_AGENT}
        fields = "title,authors,year,venue,externalIds,url,abstract,openAccessPdf"
        data_list: list[dict[str, Any]] = []
        if ref.doi:
            resp = await client.get(
                f"https://api.semanticscholar.org/graph/v1/paper/DOI:{_norm_doi(ref.doi)}",
                params={"fields": fields},
                headers=headers,
            )
            if _is_api_failure(resp):
                return [], True
            if resp.status_code == 200:
                data_list = [resp.json()]
        if not data_list:
            q = ref.title or f"{' '.join(ref.authors[:2])} {ref.year or ''}".strip()
            resp = await client.get(
                "https://api.semanticscholar.org/graph/v1/paper/search",
                params={"query": q, "limit": 3, "fields": fields},
                headers=headers,
            )
            if _is_api_failure(resp):
                return [], True
            if resp.status_code == 200:
                data_list = resp.json().get("data", [])

        parsed: list[dict[str, Any]] = []
        for it in data_list:
            ext = it.get("externalIds") or {}
            oa_pdf = it.get("openAccessPdf") or {}
            parsed.append(
                {
                    "title": it.get("title"),
                    "authors": [a.get("name", "") for a in it.get("authors", []) if a.get("name")],
                    "year": it.get("year"),
                    "venue": it.get("venue") or None,
                    "doi": ext.get("DOI"),
                    "url": it.get("url"),
                    "open_access_url": oa_pdf.get("url"),
                    "abstract": it.get("abstract"),
                    "source": "Semantic Scholar",
                }
            )
        cache_set(cache_key, "Semantic Scholar", parsed)
        return parsed, False
    except Exception:
        return [], True


def _query_local_corpus(ref: ParsedReference) -> list[dict[str, Any]]:
    """Query built-in curated corpus for instant demos and offline fallback."""
    results: list[dict[str, Any]] = []
    for entry in VERIFIED_REFERENCE_CORPUS:
        score, _ = _score_candidate(ref, entry)
        if score >= 0.65:
            results.append({**entry, "source": "Local Curated Corpus"})
    return results


def _merge_candidates(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = []
    for cand in candidates:
        cand_doi = _norm_doi(cand.get("doi"))
        cand_title = _norm_text(cand.get("title"))
        matched_bucket: Optional[dict[str, Any]] = None
        for b in merged:
            b_doi = _norm_doi(b.get("doi"))
            if cand_doi and b_doi and cand_doi == b_doi:
                matched_bucket = b
                break
            if cand_title and _title_similarity(cand.get("title"), b.get("title")) >= 0.90:
                matched_bucket = b
                break
        if matched_bucket:
            sources = matched_bucket.setdefault("sources", [])
            for src in cand.get("sources") or [cand.get("source")]:
                if src and src not in sources:
                    sources.append(src)
            if not matched_bucket.get("abstract") and cand.get("abstract"):
                matched_bucket["abstract"] = cand["abstract"]
            if not matched_bucket.get("open_access_url") and cand.get("open_access_url"):
                matched_bucket["open_access_url"] = cand["open_access_url"]
            if not matched_bucket.get("doi") and cand.get("doi"):
                matched_bucket["doi"] = cand["doi"]
            if not matched_bucket.get("sections") and cand.get("sections"):
                matched_bucket["sections"] = cand["sections"]
            if not matched_bucket.get("evidence_type") and cand.get("evidence_type"):
                matched_bucket["evidence_type"] = cand["evidence_type"]
        else:
            sources = list(cand.get("sources") or ([cand.get("source")] if cand.get("source") else []))
            item = dict(cand)
            item["sources"] = sources
            merged.append(item)
    return merged


async def resolve_reference(
    ref: ParsedReference,
    use_live_apis: bool = True,
) -> tuple[ResolvedReference, list[dict[str, Any]], bool]:
    """
    Returns (ResolvedReference, matched_sections_for_evidence, had_network_failure).
    """
    candidates: list[dict[str, Any]] = []
    api_failures = 0

    if use_live_apis:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS, follow_redirects=True) as client:
            results = await asyncio.gather(
                _query_crossref(client, ref),
                _query_openalex(client, ref),
                _query_semantic_scholar(client, ref),
            )
        for cands, failed in results:
            candidates.extend(cands)
            if failed:
                api_failures += 1

    # Always augment with curated corpus for reliable local demo & fallback
    local_cands = _query_local_corpus(ref)
    candidates.extend(local_cands)

    merged = _merge_candidates(candidates)
    # Any provider failure makes a zero-result lookup inconclusive. Do not turn
    # partial outages or rate limits into a suspected fabricated citation.
    had_offline_issue = use_live_apis and api_failures > 0 and not local_cands

    if not merged:
        if had_offline_issue:
            status = ExistenceStatus.VERIFICATION_UNAVAILABLE
            notes = "All academic metadata APIs were unreachable. Could not verify existence."
        else:
            # Heuristic: full bibliographic entry with author, title, venue, year yet zero hits across databases
            looks_fabricated = bool(ref.title and ref.authors and ref.year and ref.venue and not had_offline_issue)
            if looks_fabricated and (use_live_apis and api_failures < 3):
                status = ExistenceStatus.FABRICATION_SUSPECTED
                notes = (
                    "No matching publication found in Crossref, OpenAlex, or Semantic Scholar despite complete "
                    "bibliographic metadata. Possible fabricated reference; verify manually."
                )
            else:
                status = ExistenceStatus.NOT_FOUND
                notes = (
                    "No sufficiently reliable publication match retrieved. Note: 'Not found' does not automatically "
                    "mean fabricated — the paper may be obscure, newly published, or unindexed."
                )
        return (
            ResolvedReference(
                id=ref.id,
                key=ref.key,
                raw_reference=ref.raw_reference,
                style=ref.style,
                supplied_title=ref.title,
                supplied_authors=ref.authors,
                supplied_year=ref.year,
                supplied_doi=ref.doi,
                existence_status=status,
                citation_confidence=0.10 if status == ExistenceStatus.FABRICATION_SUSPECTED else 0.0,
                notes=notes,
            ),
            [],
            api_failures == 3,
        )

    scored = sorted(
        [(cand, *_score_candidate(ref, cand)) for cand in merged],
        key=lambda x: x[1],
        reverse=True,
    )
    best_cand, best_score, best_comp = scored[0]

    # Ambiguous check: second distinct candidate very close in score
    ambiguous = len(scored) > 1 and best_score < 0.90 and (best_score - scored[1][1]) < 0.05 and scored[1][1] >= 0.65

    if best_score < 0.55 and api_failures > 0:
        status = ExistenceStatus.VERIFICATION_UNAVAILABLE
        notes = (
            "One or more academic metadata providers failed during lookup, and the remaining results "
            "did not establish a reliable match. The citation cannot be classified as absent or fabricated."
        )
        confidence = 0.0
    elif best_score < 0.55:
        status = ExistenceStatus.NOT_FOUND
        notes = "Top retrieved candidates did not match closely enough to confirm existence."
        confidence = round(best_score * 0.5, 3)
    elif ambiguous:
        status = ExistenceStatus.AMBIGUOUS_MATCH
        notes = "Multiple plausible publications matched this reference. Manual disambiguation recommended."
        confidence = round(best_score * 0.75, 3)
    elif best_comp.discrepancies:
        status = ExistenceStatus.VERIFIED_WITH_DISCREPANCIES
        notes = "Paper exists, but supplied metadata has discrepancies: " + " ".join(best_comp.discrepancies)
        confidence = round(min(0.98, max(0.70, best_score)), 3)
    else:
        status = ExistenceStatus.VERIFIED
        notes = f"Publication verified across {len(best_cand.get('sources', []))} source(s)."
        confidence = round(min(0.99, max(0.80, best_score)), 3)

    resolved = ResolvedReference(
        id=ref.id,
        key=ref.key,
        raw_reference=ref.raw_reference,
        style=ref.style,
        supplied_title=ref.title,
        supplied_authors=ref.authors,
        supplied_year=ref.year,
        supplied_doi=ref.doi,
        matched_title=best_cand.get("title"),
        matched_authors=best_cand.get("authors", []),
        matched_year=best_cand.get("year"),
        matched_venue=best_cand.get("venue"),
        matched_doi=best_cand.get("doi"),
        matched_url=best_cand.get("url"),
        open_access_url=best_cand.get("open_access_url"),
        abstract=best_cand.get("abstract"),
        matched_sources=best_cand.get("sources", []),
        existence_status=status,
        citation_confidence=confidence,
        comparison=best_comp,
        notes=notes,
    )
    return resolved, best_cand.get("sections") or [], api_failures == 3
