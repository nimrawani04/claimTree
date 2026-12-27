from __future__ import annotations

import csv
import html
import io
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def export_csv(report: dict[str, Any]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "claim_id",
            "page",
            "section",
            "claim_text",
            "citation_keys",
            "verdict",
            "raw_verdict",
            "abstained",
            "citation_confidence",
            "verdict_confidence",
            "evidence_coverage",
            "recommended_action",
            "explanation",
        ]
    )
    for c in report.get("claims", []):
        loc = c.get("location", {})
        writer.writerow(
            [
                c.get("claim_id"),
                loc.get("page", 1),
                loc.get("section", ""),
                c.get("claim_text", ""),
                "; ".join(c.get("citation_keys", [])),
                c.get("verdict", ""),
                c.get("raw_verdict", ""),
                c.get("abstained", False),
                c.get("citation_confidence", 0.0),
                c.get("verdict_confidence", 0.0),
                c.get("evidence_coverage", ""),
                c.get("recommended_action", ""),
                c.get("explanation", ""),
            ]
        )
    return buf.getvalue()


def export_html(report: dict[str, Any]) -> str:
    s = report.get("summary", {})
    rows = []
    badge_colors = {
        "supported": "#166534",
        "partially_supported": "#92400e",
        "unsupported": "#991b1b",
        "unverifiable": "#475569",
    }
    for c in report.get("claims", []):
        v = c.get("verdict", "unverifiable")
        color = badge_colors.get(v, "#475569")
        ev_text = ""
        if c.get("evidence_passages"):
            ev_text = html.escape(c["evidence_passages"][0].get("text", ""))
        rows.append(
            f"""
            <tr>
              <td>{html.escape(str(c.get('claim_id', '')))}</td>
              <td>p.{c.get('location', {}).get('page', 1)}</td>
              <td>{html.escape(c.get('claim_text', ''))}</td>
              <td>{html.escape(', '.join(c.get('citation_keys', [])))}</td>
              <td><span style="color:{color};font-weight:600">{html.escape(v.replace('_', ' ').title())}</span></td>
              <td>{int(round(c.get('verdict_confidence', 0)*100))}%</td>
              <td>{html.escape(c.get('explanation', ''))}<br><small style="color:#475569">{ev_text}</small></td>
            </tr>
            """
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>ClaimTrace Report — {html.escape(report.get('filename', 'Document'))}</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; margin: 32px; color: #0f172a; }}
  h1 {{ margin-bottom: 4px; }}
  .meta {{ color: #475569; margin-bottom: 24px; }}
  .kpis {{ display: flex; gap: 12px; margin-bottom: 24px; flex-wrap: wrap; }}
  .kpi {{ border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px 18px; min-width: 120px; }}
  .kpi .val {{ font-size: 22px; font-weight: 700; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ border: 1px solid #e2e8f0; padding: 8px 10px; vertical-align: top; text-align: left; }}
  th {{ background: #f8fafc; }}
  .note {{ margin-top: 24px; font-size: 12px; color: #64748b; }}
</style>
</head>
<body>
  <h1>ClaimTrace Verification Report</h1>
  <div class="meta">Document: <strong>{html.escape(report.get('filename', ''))}</strong> · Date: {html.escape(report.get('created_at', ''))} · Abstention threshold: {int(round(report.get('abstention_threshold', 0.6)*100))}%</div>
  <div class="kpis">
    <div class="kpi"><div>Total Claims</div><div class="val">{s.get('total_claims', 0)}</div></div>
    <div class="kpi"><div>Supported</div><div class="val" style="color:#166534">{s.get('supported', 0)}</div></div>
    <div class="kpi"><div>Partially Supported</div><div class="val" style="color:#92400e">{s.get('partially_supported', 0)}</div></div>
    <div class="kpi"><div>Unsupported</div><div class="val" style="color:#991b1b">{s.get('unsupported', 0)}</div></div>
    <div class="kpi"><div>Unverifiable</div><div class="val" style="color:#475569">{s.get('unverifiable', 0)}</div></div>
  </div>
  <table>
    <thead><tr><th>ID</th><th>Loc</th><th>Claim</th><th>Citation</th><th>Verdict</th><th>Conf.</th><th>Explanation &amp; Evidence</th></tr></thead>
    <tbody>{''.join(rows)}</tbody>
  </table>
  <div class="note">Automated verification results require human review. An 'Unverifiable' verdict means insufficient accessible evidence, not that a claim is false.</div>
</body>
</html>"""


def export_pdf(report: dict[str, Any]) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("CTTitle", parent=styles["Heading1"], fontSize=18, textColor=colors.HexColor("#0f172a"))
    sub_style = ParagraphStyle("CTSub", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#475569"))
    body_style = ParagraphStyle("CTBody", parent=styles["Normal"], fontSize=8.5, leading=11)

    elements: list[Any] = [
        Paragraph("ClaimTrace — Citation Verification Report", title_style),
        Spacer(1, 6),
        Paragraph(
            f"Document: <b>{html.escape(report.get('filename', ''))}</b> &nbsp;|&nbsp; "
            f"Date: {html.escape(report.get('created_at', ''))[:19]}Z &nbsp;|&nbsp; "
            f"Threshold: {int(round(report.get('abstention_threshold', 0.6) * 100))}%",
            sub_style,
        ),
        Spacer(1, 14),
    ]

    s = report.get("summary", {})
    summary_data = [
        ["Total Claims", "Supported", "Partially Supported", "Unsupported", "Unverifiable", "Verified Refs"],
        [
            str(s.get("total_claims", 0)),
            str(s.get("supported", 0)),
            str(s.get("partially_supported", 0)),
            str(s.get("unsupported", 0)),
            str(s.get("unverifiable", 0)),
            f"{s.get('verified_references', 0)} / {s.get('total_references', 0)}",
        ],
    ]
    st = Table(summary_data, colWidths=[1.1 * inch] * 6)
    st.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("FONTSIZE", (0, 1), (-1, 1), 11),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    elements.extend([st, Spacer(1, 16), Paragraph("Detailed Claim Findings", styles["Heading2"]), Spacer(1, 6)])

    claim_rows = [["ID", "Claim", "Citation", "Verdict", "Conf.", "Explanation"]]
    for c in report.get("claims", []):
        claim_rows.append(
            [
                Paragraph(html.escape(c.get("claim_id", "")), body_style),
                Paragraph(html.escape(c.get("claim_text", "")), body_style),
                Paragraph(html.escape(", ".join(c.get("citation_keys", []))), body_style),
                Paragraph(html.escape(c.get("verdict", "").replace("_", " ").title()), body_style),
                Paragraph(f"{int(round(c.get('verdict_confidence', 0) * 100))}%", body_style),
                Paragraph(html.escape(c.get("explanation", "")), body_style),
            ]
        )
    ct = Table(claim_rows, colWidths=[0.55 * inch, 2.0 * inch, 1.0 * inch, 0.9 * inch, 0.5 * inch, 2.35 * inch], repeatRows=1)
    ct.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.extend([ct, Spacer(1, 16), Paragraph("Methodology & Limitations", styles["Heading2"]), Spacer(1, 4)])
    elements.append(
        Paragraph(
            "Databases queried: " + html.escape(", ".join(report.get("databases_queried", []))),
            body_style,
        )
    )
    elements.append(Spacer(1, 4))
    for lim in report.get("limitations", []):
        elements.append(Paragraph("• " + html.escape(lim), body_style))

    doc.build(elements)
    return buf.getvalue()
