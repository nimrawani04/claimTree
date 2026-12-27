from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

import fitz  # PyMuPDF

from ..schemas import CitationLocation, ParsedReference


@dataclass
class ExtractedClaim:
    claim_id: str
    original_sentence: str
    claim_text: str
    citation_keys: list[str]
    location: CitationLocation
    is_atomic: bool = False
    implicit_context: bool = False


@dataclass
class ExtractedDocument:
    body_blocks: list[tuple[int, int, str, str]]  # (page, paragraph, section, text)
    claims: list[ExtractedClaim]
    references: list[ParsedReference]


# Citation patterns
APA_PARENTHETICAL_RE = re.compile(
    r"\(([A-Z][A-Za-zÀ-ÖØ-öø-ÿ\-]+(?:\s+(?:et\s+al\.|&|and)\s*[A-Za-zÀ-ÖØ-öø-ÿ\-]*)?,?\s*(?:19|20)\d{2}[a-z]?(?:\s*;\s*[A-Z][A-Za-zÀ-ÖØ-öø-ÿ\-]+(?:\s+(?:et\s+al\.|&|and)\s*[A-Za-zÀ-ÖØ-öø-ÿ\-]*)?,?\s*(?:19|20)\d{2}[a-z]?)*)\)"
)
NARRATIVE_RE = re.compile(
    r"\b([A-Z][A-Za-zÀ-ÖØ-öø-ÿ\-]+(?:\s+et\s+al\.|\s+(?:and|&)\s+[A-Z][A-Za-zÀ-ÖØ-öø-ÿ\-]+)?)\s*\(((?:19|20)\d{2}[a-z]?)\)"
)
NUMERIC_BRACKET_RE = re.compile(r"\[(\d+(?:\s*[,;\-–]\s*\d+)*)\]")
DOI_RE = re.compile(r"\b(10\.\d{4,9}/[-._;()/:A-Za-z0-9]+)\b", re.IGNORECASE)
YEAR_RE = re.compile(r"\b((?:19|20)\d{2})[a-z]?\b")
REF_HEADER_RE = re.compile(
    r"^\s*(?:\d+\.?\s+)?(references|bibliography|works cited|literature cited)\s*$",
    re.IGNORECASE,
)
SECTION_HEADER_RE = re.compile(
    r"^\s*(?:\d+(?:\.\d+)*\.?\s+)?(abstract|introduction|background|related work|methodology|methods|experiments?|results?|discussion|conclusion|limitations|acknowledgments?|references|bibliography)\s*$",
    re.IGNORECASE,
)


def extract_pdf_pages(file_bytes: bytes) -> list[tuple[int, str]]:
    """Extract text page-by-page using PyMuPDF, preserving reading order."""
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    pages: list[tuple[int, str]] = []
    try:
        for i, page in enumerate(doc):
            text = page.get_text("text", sort=True)
            pages.append((i + 1, text))
    finally:
        doc.close()
    return pages


def _split_body_and_references(pages: list[tuple[int, str]]) -> tuple[list[tuple[int, str]], str]:
    body_pages: list[tuple[int, str]] = []
    ref_lines: list[str] = []
    in_refs = False

    for page_num, text in pages:
        lines = text.splitlines()
        page_body_lines: list[str] = []
        for line in lines:
            stripped = line.strip()
            if not in_refs and REF_HEADER_RE.match(stripped):
                in_refs = True
                continue
            if in_refs:
                ref_lines.append(line)
            else:
                page_body_lines.append(line)
        if page_body_lines:
            body_pages.append((page_num, "\n".join(page_body_lines)))

    return body_pages, "\n".join(ref_lines).strip()


def _parse_reference_entry(raw: str, idx: int) -> ParsedReference:
    cleaned = re.sub(r"\s+", " ", raw).strip()
    num_match = re.match(r"^\[(\d+)\]\s*(.*)$", cleaned)
    if num_match:
        key = f"[{num_match.group(1)}]"
        style = "ieee"
        content = num_match.group(2).strip()
    else:
        style = "apa"
        content = cleaned
        key = f"ref_{idx}"

    doi_match = DOI_RE.search(content)
    doi = doi_match.group(1).rstrip(".,);") if doi_match else None

    year_match = re.search(r"\(((?:19|20)\d{2})[a-z]?\)", content) or YEAR_RE.search(content)
    year = int(year_match.group(1)) if year_match else None

    # Split authors vs title using APA pattern "(YYYY)." or period after year
    authors: list[str] = []
    title: Optional[str] = None
    venue: Optional[str] = None

    apa_split = re.split(r"\(\s*(?:19|20)\d{2}[a-z]?\s*\)\.?\s*", content, maxsplit=1)
    if len(apa_split) == 2:
        author_part, rest = apa_split
        authors = _parse_authors(author_part)
        rest_parts = [p.strip() for p in re.split(r"\.\s+", rest) if p.strip()]
        if rest_parts:
            title = rest_parts[0].strip().rstrip(".")
        if len(rest_parts) > 1:
            venue = rest_parts[1].strip().rstrip(".")
    else:
        parts = [p.strip() for p in re.split(r"\.\s+", content) if p.strip()]
        if len(parts) >= 2:
            authors = _parse_authors(parts[0])
            title = parts[1].rstrip(".")
            if len(parts) >= 3:
                venue = parts[2].rstrip(".")
        else:
            title = content

    if style == "apa" and authors and year:
        surname = _extract_surname(authors[0])
        if len(authors) > 2:
            key = f"{surname} et al., {year}"
        elif len(authors) == 2:
            key = f"{surname} & {_extract_surname(authors[1])}, {year}"
        else:
            key = f"{surname}, {year}"

    return ParsedReference(
        id=f"ref_{idx:03d}",
        key=key,
        raw_reference=cleaned,
        style=style,
        title=title,
        authors=authors,
        year=year,
        venue=venue,
        doi=doi,
    )


def _extract_surname(author: str) -> str:
    author = author.strip().replace("et al.", "").strip()
    if "," in author:
        return author.split(",")[0].strip()
    tokens = author.split()
    return tokens[-1] if tokens else author


def _parse_authors(author_str: str) -> list[str]:
    s = author_str.strip().rstrip(".,;")
    s = re.sub(r"\bet\s+al\.?", "", s, flags=re.IGNORECASE).strip()
    # Handle "Last, F., Last2, F., & Last3, F."
    if re.search(r",\s*[A-Z]\.", s):
        s_norm = re.sub(r",?\s*(?:&|and)\s+", "|", s)
        s_norm = re.sub(r"([A-Z]\.),\s*(?=[A-Z][a-z])", r"\1|", s_norm)
        parts = [p.strip(" ,;") for p in s_norm.split("|") if p.strip(" ,;")]
        return parts[:12]
    parts = re.split(r"\s*(?:,|;|&|\band\b)\s*", s)
    return [p.strip(" ,;") for p in parts if p.strip(" ,;")][:12]


def parse_references_section(ref_text: str) -> list[ParsedReference]:
    if not ref_text.strip():
        return []

    raw_lines = [ln.strip() for ln in ref_text.splitlines() if ln.strip()]
    entries: list[str] = []

    is_numbered = any(re.match(r"^\[\d+\]", ln) for ln in raw_lines)
    if is_numbered:
        current = ""
        for ln in raw_lines:
            if re.match(r"^\[\d+\]", ln):
                if current:
                    entries.append(current)
                current = ln
            else:
                current = f"{current} {ln}".strip()
        if current:
            entries.append(current)
    else:
        # Group lines into reference entries (start a new entry when line looks like "Surname, F." or blank line)
        current = ""
        for ln in raw_lines:
            starts_new = bool(
                re.match(r"^[A-Z][A-Za-zÀ-ÖØ-öø-ÿ\-]+,\s+[A-Z]\.", ln)
                and current
                and (YEAR_RE.search(current) is not None)
            )
            if starts_new:
                entries.append(current)
                current = ln
            else:
                current = f"{current} {ln}".strip() if current else ln
        if current:
            entries.append(current)

    return [_parse_reference_entry(entry, i + 1) for i, entry in enumerate(entries)]


def _expand_numeric_brackets(expr: str) -> list[str]:
    keys: list[str] = []
    for part in re.split(r"[,;]", expr):
        part = part.strip()
        range_m = re.match(r"^(\d+)\s*[\-–]\s*(\d+)$", part)
        if range_m:
            start, end = int(range_m.group(1)), int(range_m.group(2))
            for n in range(start, min(end + 1, start + 25)):
                keys.append(f"[{n}]")
        elif part.isdigit():
            keys.append(f"[{part}]")
    return keys


def _extract_citation_keys_from_sentence(sentence: str) -> list[str]:
    keys: list[str] = []
    for m in APA_PARENTHETICAL_RE.finditer(sentence):
        inner = m.group(1)
        for item in inner.split(";"):
            k = re.sub(r"\s+", " ", item.strip())
            if k and k not in keys:
                keys.append(k)
    for m in NARRATIVE_RE.finditer(sentence):
        k = f"{m.group(1).strip()}, {m.group(2).strip()}"
        if k not in keys:
            keys.append(k)
    for m in NUMERIC_BRACKET_RE.finditer(sentence):
        for k in _expand_numeric_brackets(m.group(1)):
            if k not in keys:
                keys.append(k)
    return keys


def _strip_citations(sentence: str) -> str:
    s = APA_PARENTHETICAL_RE.sub("", sentence)
    s = NUMERIC_BRACKET_RE.sub("", s)
    s = re.sub(r"\s+([.,;:])", r"\1", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s


def _split_sentences(paragraph: str) -> list[str]:
    # Protect common abbreviations like "et al.", "e.g.", "i.e.", "vs.", "Fig.", "Dr."
    protected = paragraph
    for abbr in ["et al.", "e.g.", "i.e.", "vs.", "Fig.", "Tab.", "Eq.", "Dr.", "Prof.", "v1.", "v2."]:
        protected = protected.replace(abbr, abbr.replace(".", "∯"))
    # Protect decimal numbers
    protected = re.sub(r"(\d)\.(\d)", r"\1∯\2", protected)
    raw = re.split(r"(?<=[.!?])\s+(?=[A-Z\[])", protected)
    return [s.replace("∯", ".").strip() for s in raw if s.strip()]


def _decompose_atomic_claims(cleaned_sentence: str) -> list[str]:
    """
    Lightweight rule-based atomic claim decomposition.
    Splits compound claims connected by ' and ' when both sides contain a metric/verb indicator
    or distinct quantitative statement.
    """
    # Avoid breaking short phrases or entity names
    if len(cleaned_sentence.split()) < 12:
        return [cleaned_sentence]

    parts = re.split(r"\s+(?:and|while also|whereas)\s+", cleaned_sentence)
    if len(parts) < 2:
        return [cleaned_sentence]

    verb_or_metric_re = re.compile(
        r"\b(is|are|was|were|achieves?|achieved|outperforms?|reduces?|reduced|improves?|improved|increases?|increased|obtains?|obtained|reaches?|reached|requires?|uses?|combines?|dispenses?|shows?|demonstrates?|solves?|%|\d+\.\d+)\b",
        re.IGNORECASE,
    )

    # Check if every split part is substantial and contains a verb/metric
    valid_parts = [p.strip(" ,;") for p in parts if len(p.strip().split()) >= 4 and verb_or_metric_re.search(p)]
    if len(valid_parts) != len(parts):
        return [cleaned_sentence]

    # Try to preserve subject from the first clause if the second starts directly with a verb
    first = valid_parts[0]
    subject_match = re.match(r"^((?:The\s+)?[A-Za-z0-9\-_]+(?:\s+[A-Za-z0-9\-_]+){0,3})\s+", first)
    subject = subject_match.group(1) if subject_match else ""
    result: list[str] = [first.rstrip(".") + "."]
    for p in valid_parts[1:]:
        starts_with_verb = bool(
            re.match(
                r"^(achieves?|achieved|outperforms?|reduces?|reduced|improves?|improved|increases?|increased|obtains?|obtained|reaches?|reached|requires?|consumes?|uses?|combines?|is|are|was|were)\b",
                p,
                re.IGNORECASE,
            )
        )
        if starts_with_verb and subject:
            p = f"{subject} {p}"
        result.append(p[0].upper() + p[1:].rstrip(".") + ".")
    return result


def _synthesize_reference_from_key(key: str, idx: int) -> ParsedReference:
    """Create a placeholder ParsedReference when an in-text citation has no bibliography entry."""
    year_m = YEAR_RE.search(key)
    year = int(year_m.group(1)) if year_m else None
    is_numeric = key.startswith("[")
    authors: list[str] = []
    if not is_numeric:
        auth_part = re.sub(r",?\s*(?:19|20)\d{2}[a-z]?", "", key).strip()
        auth_part = re.sub(r"\bet\s+al\.?", "", auth_part, flags=re.IGNORECASE).strip()
        if auth_part:
            authors = [a.strip() for a in re.split(r"\s*(?:&|and)\s*", auth_part) if a.strip()]
    return ParsedReference(
        id=f"ref_{idx:03d}",
        key=key,
        raw_reference=key,
        style="ieee" if is_numeric else "apa",
        title=None,
        authors=authors,
        year=year,
        venue=None,
        doi=None,
    )


def match_citation_key_to_reference(key: str, references: list[ParsedReference]) -> Optional[ParsedReference]:
    key_norm = key.strip().lower()
    for ref in references:
        if ref.key.strip().lower() == key_norm:
            return ref

    # Match by surname + year
    key_year_m = YEAR_RE.search(key_norm)
    key_year = int(key_year_m.group(1)) if key_year_m else None
    key_surname_m = re.match(r"([a-zà-öø-ÿ\-]+)", key_norm)
    key_surname = key_surname_m.group(1) if key_surname_m else ""

    for ref in references:
        if ref.style == "ieee":
            continue
        ref_surnames = [_extract_surname(a).lower() for a in ref.authors]
        surname_ok = key_surname and any(key_surname == s or key_surname in s for s in ref_surnames)
        if not surname_ok and ref.raw_reference:
            surname_ok = key_surname and ref.raw_reference.lower().startswith(key_surname)
        if surname_ok:
            if key_year is None or ref.year is None or abs(key_year - ref.year) <= 1:
                return ref
    return None


def extract_document_from_text(text: str) -> ExtractedDocument:
    return extract_document_from_pages([(1, text)])


def extract_document_from_pdf(file_bytes: bytes) -> ExtractedDocument:
    pages = extract_pdf_pages(file_bytes)
    return extract_document_from_pages(pages)


def extract_document_from_pages(pages: list[tuple[int, str]]) -> ExtractedDocument:
    body_pages, ref_text = _split_body_and_references(pages)
    references = parse_references_section(ref_text)

    body_blocks: list[tuple[int, int, str, str]] = []
    claims: list[ExtractedClaim] = []
    claim_counter = 1
    current_section = "Main Text"

    # Track last explicit citation for implicit context linking (e.g., "It reaches this result after...")
    last_citation_keys: list[str] = []
    implicit_cue_re = re.compile(
        r"^(it|this|these|they|the\s+(?:model|method|framework|system|approach|architecture|authors?|paper|study))\b",
        re.IGNORECASE,
    )

    for page_num, page_text in body_pages:
        raw_paragraphs = [p.strip() for p in re.split(r"\n\s*\n", page_text) if p.strip()]
        para_idx = 0
        for para in raw_paragraphs:
            single_line = re.sub(r"\s+", " ", para).strip()
            if SECTION_HEADER_RE.match(single_line):
                current_section = single_line.title()
                last_citation_keys = []
                continue
            if len(single_line) < 20:
                continue

            para_idx += 1
            body_blocks.append((page_num, para_idx, current_section, single_line))
            sentences = _split_sentences(single_line)
            for sent in sentences:
                keys = _extract_citation_keys_from_sentence(sent)
                implicit = False
                if not keys and last_citation_keys and implicit_cue_re.match(sent):
                    # Link implicit follow-up sentence containing quantitative/scientific claim
                    if re.search(r"\d|accuracy|bleu|f1|training|memory|time|error|days|hours|gpus|outperforms", sent, re.IGNORECASE):
                        keys = list(last_citation_keys)
                        implicit = True
                elif keys:
                    last_citation_keys = list(keys)

                if not keys:
                    continue

                # Ensure every citation key has a corresponding reference entry
                for k in keys:
                    if not match_citation_key_to_reference(k, references):
                        references.append(_synthesize_reference_from_key(k, len(references) + 1))

                cleaned = _strip_citations(sent)
                atomic_parts = _decompose_atomic_claims(cleaned)
                is_atomic = len(atomic_parts) > 1
                for part in atomic_parts:
                    claims.append(
                        ExtractedClaim(
                            claim_id=f"C-{claim_counter:03d}",
                            original_sentence=sent,
                            claim_text=part,
                            citation_keys=keys,
                            location=CitationLocation(
                                page=page_num,
                                paragraph=para_idx,
                                section=current_section,
                            ),
                            is_atomic=is_atomic,
                            implicit_context=implicit,
                        )
                    )
                    claim_counter += 1

    return ExtractedDocument(body_blocks=body_blocks, claims=claims, references=references)
