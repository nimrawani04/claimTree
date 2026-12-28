from __future__ import annotations

import json
import sqlite3
import time
from contextlib import contextmanager
from typing import Any, Iterator, Optional

from .config import CACHE_TTL_SECONDS, DB_PATH


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                input_type TEXT NOT NULL,
                status TEXT NOT NULL,
                report_json TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS claims (
                id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                claim_text TEXT NOT NULL,
                page_number INTEGER,
                section_name TEXT
            );

            CREATE TABLE IF NOT EXISTS "references" (
                id TEXT PRIMARY KEY,
                raw_reference TEXT NOT NULL,
                title TEXT,
                authors TEXT,
                publication_year INTEGER,
                doi TEXT,
                existence_status TEXT
            );

            CREATE TABLE IF NOT EXISTS claim_references (
                claim_id TEXT NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
                reference_id TEXT NOT NULL REFERENCES "references"(id) ON DELETE CASCADE,
                PRIMARY KEY (claim_id, reference_id)
            );

            CREATE TABLE IF NOT EXISTS evidence (
                id TEXT PRIMARY KEY,
                reference_id TEXT NOT NULL REFERENCES "references"(id) ON DELETE CASCADE,
                passage TEXT NOT NULL,
                page_number INTEGER,
                section_name TEXT,
                source_url TEXT,
                evidence_type TEXT
            );

            CREATE TABLE IF NOT EXISTS verdicts (
                id TEXT PRIMARY KEY,
                claim_id TEXT NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
                verdict TEXT NOT NULL,
                confidence REAL NOT NULL,
                explanation TEXT,
                evidence_coverage TEXT,
                reviewer_verdict TEXT,
                reviewer_comment TEXT
            );

            CREATE TABLE IF NOT EXISTS verdict_evidence (
                verdict_id TEXT NOT NULL REFERENCES verdicts(id) ON DELETE CASCADE,
                evidence_id TEXT NOT NULL REFERENCES evidence(id) ON DELETE CASCADE,
                PRIMARY KEY (verdict_id, evidence_id)
            );

            CREATE TABLE IF NOT EXISTS api_cache (
                cache_key TEXT PRIMARY KEY,
                source TEXT NOT NULL,
                payload TEXT NOT NULL,
                fetched_at REAL NOT NULL
            );
            """
        )


def cache_get(cache_key: str) -> Optional[Any]:
    now = time.time()
    with get_conn() as conn:
        row = conn.execute(
            "SELECT payload, fetched_at FROM api_cache WHERE cache_key = ?",
            (cache_key,),
        ).fetchone()
        if not row:
            return None
        if now - float(row["fetched_at"]) > CACHE_TTL_SECONDS:
            return None
        try:
            return json.loads(row["payload"])
        except Exception:
            return None


def cache_set(cache_key: str, source: str, payload: Any) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO api_cache (cache_key, source, payload, fetched_at)
            VALUES (?, ?, ?, ?)
            """,
            (cache_key, source, json.dumps(payload), time.time()),
        )


def save_report(report_dict: dict[str, Any]) -> None:
    doc_id = report_dict["document_id"]
    with get_conn() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO documents (id, filename, input_type, status, report_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                doc_id,
                report_dict["filename"],
                report_dict.get("input_type", "text"),
                "completed",
                json.dumps(report_dict),
                report_dict["created_at"],
            ),
        )

        # Save normalized tables mirroring the blueprint schema
        for ref in report_dict.get("references", []):
            ref_db_id = f"{doc_id}:{ref['id']}"
            conn.execute(
                """
                INSERT OR REPLACE INTO "references" (id, raw_reference, title, authors, publication_year, doi, existence_status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ref_db_id,
                    ref.get("raw_reference", ""),
                    ref.get("matched_title") or ref.get("supplied_title"),
                    json.dumps(ref.get("matched_authors") or ref.get("supplied_authors") or []),
                    ref.get("matched_year") or ref.get("supplied_year"),
                    ref.get("matched_doi") or ref.get("supplied_doi"),
                    ref.get("existence_status"),
                ),
            )

        for claim in report_dict.get("claims", []):
            claim_db_id = f"{doc_id}:{claim['claim_id']}"
            loc = claim.get("location", {})
            conn.execute(
                """
                INSERT OR REPLACE INTO claims (id, document_id, claim_text, page_number, section_name)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    claim_db_id,
                    doc_id,
                    claim.get("claim_text", ""),
                    loc.get("page", 1),
                    loc.get("section", "Main Text"),
                ),
            )
            for rid in claim.get("reference_ids", []):
                conn.execute(
                    """
                    INSERT OR IGNORE INTO claim_references (claim_id, reference_id)
                    VALUES (?, ?)
                    """,
                    (claim_db_id, f"{doc_id}:{rid}"),
                )

            verdict_db_id = f"v:{claim_db_id}"
            conn.execute(
                """
                INSERT OR REPLACE INTO verdicts (id, claim_id, verdict, confidence, explanation, evidence_coverage)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    verdict_db_id,
                    claim_db_id,
                    claim.get("verdict"),
                    float(claim.get("verdict_confidence", 0.0)),
                    claim.get("explanation", ""),
                    claim.get("evidence_coverage"),
                ),
            )
            for ev in claim.get("evidence_passages", []):
                ev_db_id = f"{doc_id}:{ev['id']}"
                conn.execute(
                    """
                    INSERT OR REPLACE INTO evidence (id, reference_id, passage, page_number, section_name, source_url, evidence_type)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ev_db_id,
                        f"{doc_id}:{ev['reference_id']}",
                        ev.get("text", ""),
                        ev.get("page"),
                        ev.get("section"),
                        ev.get("source_url"),
                        ev.get("source_type"),
                    ),
                )
                conn.execute(
                    """
                    INSERT OR IGNORE INTO verdict_evidence (verdict_id, evidence_id)
                    VALUES (?, ?)
                    """,
                    (verdict_db_id, ev_db_id),
                )


def load_report(document_id: str) -> Optional[dict[str, Any]]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT report_json FROM documents WHERE id = ?",
            (document_id,),
        ).fetchone()
        if not row or not row["report_json"]:
            return None
        return json.loads(row["report_json"])


def list_documents(limit: int = 25) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, filename, input_type, report_json, created_at
            FROM documents
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    items: list[dict[str, Any]] = []
    for row in rows:
        report = json.loads(row["report_json"]) if row["report_json"] else {}
        summary = report.get("summary", {})
        items.append(
            {
                "document_id": row["id"],
                "filename": row["filename"],
                "input_type": row["input_type"],
                "created_at": row["created_at"],
                "total_claims": summary.get("total_claims", 0),
                "total_references": summary.get("total_references", 0),
                "supported": summary.get("supported", 0),
                "partially_supported": summary.get("partially_supported", 0),
                "unsupported": summary.get("unsupported", 0),
                "unverifiable": summary.get("unverifiable", 0),
                "processing_time_ms": report.get("processing_time_ms", 0),
            }
        )
    return items


def delete_document(document_id: str) -> bool:
    """Delete a stored document report and cascade-remove linked records."""
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))
        return cur.rowcount > 0


def get_db_diagnostics() -> dict[str, int]:
    """Return lightweight row counts for health diagnostics."""
    with get_conn() as conn:
        docs = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
        claims = conn.execute("SELECT COUNT(*) FROM claims").fetchone()[0]
        cache_entries = conn.execute("SELECT COUNT(*) FROM api_cache").fetchone()[0]
    return {
        "documents": int(docs),
        "claims": int(claims),
        "cache_entries": int(cache_entries),
    }


def apply_reviewer_override(
    document_id: str,
    claim_id: str,
    reviewer_verdict: str,
    reviewer_comment: str,
) -> Optional[dict[str, Any]]:
    report = load_report(document_id)
    if not report:
        return None
    found = False
    for claim in report.get("claims", []):
        if claim.get("claim_id") == claim_id:
            claim["verdict"] = reviewer_verdict
            claim["abstained"] = reviewer_verdict == "unverifiable"
            if reviewer_comment:
                claim["explanation"] = (
                    f"[Reviewer override] {reviewer_comment} (Original AI explanation: {claim.get('explanation', '')})"
                )
            found = True
            break
    if not found:
        return None

    # Recompute summary counts
    claims = report.get("claims", [])
    summary = report.get("summary", {})
    summary["supported"] = sum(1 for c in claims if c["verdict"] == "supported")
    summary["partially_supported"] = sum(1 for c in claims if c["verdict"] == "partially_supported")
    summary["unsupported"] = sum(1 for c in claims if c["verdict"] == "unsupported")
    summary["unverifiable"] = sum(1 for c in claims if c["verdict"] == "unverifiable")
    summary["abstained_count"] = sum(1 for c in claims if c.get("abstained"))
    report["summary"] = summary

    with get_conn() as conn:
        conn.execute(
            "UPDATE documents SET report_json = ? WHERE id = ?",
            (json.dumps(report), document_id),
        )
        conn.execute(
            """
            UPDATE verdicts
            SET reviewer_verdict = ?, reviewer_comment = ?, verdict = ?
            WHERE claim_id = ?
            """,
            (reviewer_verdict, reviewer_comment, reviewer_verdict, f"{document_id}:{claim_id}"),
        )
    return report


def compute_workspace_stats() -> dict[str, Any]:
    """Compute real, live statistics across all verified documents stored in SQLite."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, filename, input_type, report_json, created_at FROM documents ORDER BY created_at DESC"
        ).fetchall()

    total_docs = len(rows)
    total_claims = 0
    total_refs = 0
    verified_refs = 0
    discrepancy_refs = 0
    ambiguous_refs = 0
    not_found_refs = 0
    suspected_fabricated = 0
    unavailable_refs = 0

    verdict_counts = {
        "supported": 0,
        "partially_supported": 0,
        "unsupported": 0,
        "unverifiable": 0,
    }
    coverage_counts = {
        "full_text": 0,
        "results_section": 0,
        "abstract": 0,
        "metadata_only": 0,
        "none": 0,
    }
    all_claims: list[dict[str, Any]] = []
    all_citation_confs: list[float] = []
    all_verdict_confs: list[float] = []
    recent_series: list[dict[str, Any]] = []
    style_counts: dict[str, int] = {}
    databases_seen: set[str] = set()
    reviewer_overrides = 0

    for row in rows:
        if not row["report_json"]:
            continue
        report = json.loads(row["report_json"])
        for db_name in report.get("databases_queried", []):
            if "Local Curated" not in db_name:
                databases_seen.add(db_name)

        refs = report.get("references", [])
        claims = report.get("claims", [])
        total_refs += len(refs)
        total_claims += len(claims)

        for r in refs:
            st = r.get("existence_status", "")
            if st in ("verified", "verified_with_discrepancies"):
                verified_refs += 1
            if st == "verified_with_discrepancies":
                discrepancy_refs += 1
            elif st == "ambiguous_match":
                ambiguous_refs += 1
            elif st == "not_found":
                not_found_refs += 1
            elif st == "fabrication_suspected":
                suspected_fabricated += 1
            elif st == "verification_unavailable":
                unavailable_refs += 1

            style = (r.get("style") or "unknown").upper()
            style_counts[style] = style_counts.get(style, 0) + 1
            if isinstance(r.get("citation_confidence"), (int, float)):
                all_citation_confs.append(float(r["citation_confidence"]))

        for c in claims:
            v = c.get("verdict", "unverifiable")
            if v in verdict_counts:
                verdict_counts[v] += 1
            cov = c.get("evidence_coverage", "none")
            if cov in coverage_counts:
                coverage_counts[cov] += 1
            if isinstance(c.get("verdict_confidence"), (int, float)):
                all_verdict_confs.append(float(c["verdict_confidence"]))
            if str(c.get("explanation", "")).startswith("[Reviewer override]"):
                reviewer_overrides += 1
            all_claims.append(c)

        if len(recent_series) < 8:
            summary = report.get("summary", {})
            recent_series.append(
                {
                    "document_id": row["id"],
                    "filename": row["filename"],
                    "total_claims": len(claims),
                    "supported": summary.get("supported", 0),
                    "unsupported": summary.get("unsupported", 0),
                    "avg_verdict_confidence": summary.get("average_verdict_confidence", 0.0),
                }
            )

    recent_series.reverse()

    # Real threshold sweep across all stored claims (computed dynamically, never hardcoded)
    threshold_curve: list[dict[str, Any]] = []
    n_claims = len(all_claims)
    for t in [0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90]:
        judged = [
            c for c in all_claims
            if c.get("raw_verdict", "unverifiable") != "unverifiable"
            and float(c.get("verdict_confidence", 0.0)) >= t
        ]
        coverage_pct = round((len(judged) / n_claims) * 100, 1) if n_claims else 0.0
        abstention_pct = round(100.0 - coverage_pct, 1) if n_claims else 0.0
        avg_judged_conf = (
            round(sum(float(c.get("verdict_confidence", 0.0)) for c in judged) / len(judged) * 100, 1)
            if judged
            else 0.0
        )
        threshold_curve.append(
            {
                "threshold": t,
                "judged_count": len(judged),
                "total_claims": n_claims,
                "coverage_pct": coverage_pct,
                "abstention_pct": abstention_pct,
                "avg_judged_confidence_pct": avg_judged_conf,
            }
        )

    return {
        "total_documents": total_docs,
        "total_claims": total_claims,
        "total_references": total_refs,
        "verified_references": verified_refs,
        "discrepancy_references": discrepancy_refs,
        "ambiguous_references": ambiguous_refs,
        "not_found_references": not_found_refs,
        "suspected_fabricated": suspected_fabricated,
        "unavailable_references": unavailable_refs,
        "verdict_counts": verdict_counts,
        "coverage_counts": coverage_counts,
        "style_counts": style_counts,
        "databases_used": sorted(databases_seen),
        "avg_citation_confidence": round(sum(all_citation_confs) / len(all_citation_confs), 3) if all_citation_confs else 0.0,
        "avg_verdict_confidence": round(sum(all_verdict_confs) / len(all_verdict_confs), 3) if all_verdict_confs else 0.0,
        "reviewer_overrides": reviewer_overrides,
        "recent_series": recent_series,
        "threshold_curve": threshold_curve,
    }
