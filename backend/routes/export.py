# backend/routes/export.py
"""
Export Routes — Generate and download PDF reports of code reviews.
"""

import io
from datetime import datetime
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT

from backend.models.user import UserPublic
from backend.services.auth_service import get_current_user
from backend.services.review_service import get_review_by_id

router = APIRouter(prefix="/export", tags=["Export"])


@router.get(
    "/pdf/{review_id}",
    summary="Export review as PDF",
    description="Download a code review report as a formatted PDF file.",
    responses={200: {"content": {"application/pdf": {}}}},
)
async def export_pdf(
    review_id: str,
    current_user: UserPublic = Depends(get_current_user),
):
    """
    Generate a PDF report for a specific review.
    SECURITY: Ownership validated in get_review_by_id — only the owner can export.
    """
    review = await get_review_by_id(review_id, current_user.id)

    # Generate PDF in memory (never writes to disk)
    pdf_buffer = _generate_pdf(review, current_user)

    filename = f"code_review_{review_id[:8]}_{datetime.utcnow().strftime('%Y%m%d')}.pdf"

    return StreamingResponse(
        io.BytesIO(pdf_buffer),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


def _generate_pdf(review, user: UserPublic) -> bytes:
    """Build the PDF document using ReportLab."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=1 * inch,
        bottomMargin=1 * inch,
    )

    styles = getSampleStyleSheet()
    # Custom styles
    title_style = ParagraphStyle("Title", parent=styles["Title"], fontSize=22, textColor=colors.HexColor("#1a1a2e"), spaceAfter=6)
    h2_style = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=14, textColor=colors.HexColor("#16213e"), spaceBefore=14, spaceAfter=4)
    body_style = ParagraphStyle("Body", parent=styles["Normal"], fontSize=10, leading=14, spaceAfter=4)
    code_style = ParagraphStyle("Code", parent=styles["Code"], fontSize=9, backColor=colors.HexColor("#f4f4f4"), borderPadding=6)
    badge_high = ParagraphStyle("BadgeHigh", parent=styles["Normal"], fontSize=9, textColor=colors.red)
    badge_medium = ParagraphStyle("BadgeMedium", parent=styles["Normal"], fontSize=9, textColor=colors.orange)
    badge_low = ParagraphStyle("BadgeLow", parent=styles["Normal"], fontSize=9, textColor=colors.green)

    story = []

    # ── Header ────────────────────────────────────────────────────────────────
    story.append(Paragraph("🤖 AI Smart Code Review Report", title_style))
    story.append(Paragraph(
        f"Generated for: <b>{user.name}</b> &nbsp;|&nbsp; "
        f"Language: <b>{review.language.upper()}</b> &nbsp;|&nbsp; "
        f"Date: <b>{review.created_at.strftime('%B %d, %Y')}</b>",
        body_style
    ))
    if review.filename:
        story.append(Paragraph(f"File: <b>{review.filename}</b>", body_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cccccc")))
    story.append(Spacer(1, 12))

    # ── Summary ───────────────────────────────────────────────────────────────
    story.append(Paragraph("📋 Summary", h2_style))
    story.append(Paragraph(review.result.summary, body_style))
    story.append(Spacer(1, 8))

    # ── Scores Table ──────────────────────────────────────────────────────────
    story.append(Paragraph("📊 Quality Scores", h2_style))
    scores = review.result.scores
    score_data = [
        ["Category", "Score", "Rating"],
        ["Readability", f"{scores.readability:.1f}/10", _rating(scores.readability)],
        ["Performance", f"{scores.performance:.1f}/10", _rating(scores.performance)],
        ["Security", f"{scores.security:.1f}/10", _rating(scores.security)],
        ["Maintainability", f"{scores.maintainability:.1f}/10", _rating(scores.maintainability)],
        ["OVERALL", f"{scores.overall:.1f}/10", _rating(scores.overall)],
    ]
    table = Table(score_data, colWidths=[2.5 * inch, 1.5 * inch, 2 * inch])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#16213e")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 11),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#e8f4f8")),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("ALIGN", (1, 0), (1, -1), "CENTER"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#f9f9f9")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#dddddd")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(table)
    story.append(Spacer(1, 12))

    # ── Bugs ──────────────────────────────────────────────────────────────────
    if review.result.bugs:
        story.append(Paragraph("🐛 Detected Bugs", h2_style))
        for i, bug in enumerate(review.result.bugs, 1):
            severity = bug.severity if hasattr(bug, "severity") else "medium"
            sev_color = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(severity, "🟡")
            line_info = f" (Line {bug.line})" if bug.line else ""
            story.append(Paragraph(
                f"<b>{i}. {sev_color} [{severity.upper()}]{line_info}</b> — {bug.description}",
                body_style
            ))
        story.append(Spacer(1, 8))

    # ── Security Issues ───────────────────────────────────────────────────────
    if review.result.security_issues:
        story.append(Paragraph("🔒 Security Issues", h2_style))
        for i, issue in enumerate(review.result.security_issues, 1):
            cwe = f" [{issue.cwe}]" if issue.cwe else ""
            story.append(Paragraph(f"<b>{i}.{cwe}</b> {issue.description}", body_style))
        story.append(Spacer(1, 8))

    # ── Improvements ──────────────────────────────────────────────────────────
    if review.result.improvements:
        story.append(Paragraph("💡 Improvement Suggestions", h2_style))
        for i, imp in enumerate(review.result.improvements, 1):
            story.append(Paragraph(f"<b>{i}.</b> {imp.description}", body_style))
            if imp.example:
                story.append(Paragraph(imp.example[:300], code_style))
        story.append(Spacer(1, 8))

    # ── Readability Feedback ──────────────────────────────────────────────────
    if review.result.readability_feedback:
        story.append(Paragraph("📖 Readability Feedback", h2_style))
        story.append(Paragraph(review.result.readability_feedback, body_style))
        story.append(Spacer(1, 8))

    # ── Footer ────────────────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cccccc")))
    story.append(Paragraph(
        "Generated by <b>AI Smart Code Reviewer</b> — Powered by Groq LLM",
        ParagraphStyle("Footer", parent=styles["Normal"], fontSize=8, textColor=colors.grey, alignment=TA_CENTER)
    ))

    doc.build(story)
    return buffer.getvalue()


def _rating(score: float) -> str:
    """Convert numeric score to rating label."""
    if score >= 9:
        return "⭐ Exceptional"
    elif score >= 7:
        return "✅ Good"
    elif score >= 5:
        return "⚠️ Needs Work"
    elif score >= 3:
        return "❌ Poor"
    else:
        return "🚫 Critical"
