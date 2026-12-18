"""PDF report generation and report history for FUZR."""

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    LongTable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORTS_DIR = PROJECT_ROOT / "reports"
LOGO_PATH = PROJECT_ROOT / "assets" / "fuzr_logo.png"
PAGE_WIDTH, PAGE_HEIGHT = A4

NAVY = colors.HexColor("#17132E")
DARK_NAVY = colors.HexColor("#211B42")
CYAN = colors.HexColor("#00DDF5")
LIGHT_BG = colors.HexColor("#F2F4F8")
BORDER = colors.HexColor("#D2D5E0")
TEXT = colors.HexColor("#20202A")
MUTED = colors.HexColor("#5E6070")
WHITE = colors.white

RESULTS_PER_TABLE = 24
MAX_INPUT_CHARS = 100
MAX_EVIDENCE_CHARS = 180


SIGNATURE_LABELS = {
    "sql_error": "SQL/database syntax error",
    "database_error": "Database engine error",
    "stack_trace": "Stack trace disclosure",
    "application_exception": "Application exception",
    "template_error": "Template engine error",
    "parser_error": "Parser/serialization error",
    "filesystem_error": "File-system error disclosure",
    "ldap_error": "LDAP/directory-service error",
    "debug_disclosure": "Debug/development page disclosure",
    "configuration_disclosure": "Sensitive configuration disclosure",
}

FINDING_LABELS = {
    "input_reflection": "Input reflection",
    "response_length_anomaly": "Response-length anomaly",
    "timing_anomaly": "Timing anomaly",
    "error_signature": "Recognized error signature",
}


def get_fonts():
    """Use Times New Roman on Windows when present; otherwise use PDF core fonts."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    font_dir = Path("C:/Windows/Fonts")
    font_files = {
        "FUZRTimes": font_dir / "times.ttf",
        "FUZRTimes-Bold": font_dir / "timesbd.ttf",
        "FUZRTimes-Italic": font_dir / "timesi.ttf",
        "FUZRTimes-BoldItalic": font_dir / "timesbi.ttf",
    }

    if all(path.is_file() for path in font_files.values()):
        for name, path in font_files.items():
            if name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(name, str(path)))
        pdfmetrics.registerFontFamily(
            "FUZRTimes",
            normal="FUZRTimes",
            bold="FUZRTimes-Bold",
            italic="FUZRTimes-Italic",
            boldItalic="FUZRTimes-BoldItalic",
        )
        return {"normal": "FUZRTimes", "bold": "FUZRTimes-Bold", "italic": "FUZRTimes-Italic"}

    return {"normal": "Times-Roman", "bold": "Times-Bold", "italic": "Times-Italic"}


def _as_list(value):
    return list(value) if isinstance(value, (list, tuple, set)) else []


def build_summary(results):
    """Build stable run metrics plus per-category detection counts."""
    results = list(results or [])
    statuses = [item.get("status") for item in results]
    finding_counts = Counter()
    signature_counts = Counter()

    for item in results:
        finding_counts.update(_as_list(item.get("findings")))
        signature_counts.update(_as_list(item.get("error_signatures")))

    reflected = sum(bool(item.get("reflected", False)) for item in results)
    response_anomalies = finding_counts.get("response_length_anomaly", 0)
    timing_anomalies = finding_counts.get("timing_anomaly", 0)
    responses_with_echo_normalization = sum(
        int(item.get("echoed_input_occurrences", 0) or 0) > 0
        for item in results
    )
    echoed_input_bytes_excluded = sum(
        max(0, int(item.get("echoed_input_bytes_removed", 0) or 0))
        for item in results
    )

    return {
        "total": len(results),
        "passed": statuses.count("ok"),
        "client_errors": statuses.count("client_error"),
        "server_errors": statuses.count("server_error"),
        "timeouts": statuses.count("timeout"),
        "warnings": statuses.count("warning"),
        "other_errors": sum(status in {"request_error", "unexpected_status"} for status in statuses),
        "security_observations": sum(finding_counts.values()),
        "reflected_inputs": reflected,
        "error_signatures": sum(signature_counts.values()),
        "unique_error_signature_types": len(signature_counts),
        "response_length_anomalies": response_anomalies,
        "timing_anomalies": timing_anomalies,
        "responses_with_echo_normalization": responses_with_echo_normalization,
        "echoed_input_bytes_excluded": echoed_input_bytes_excluded,
        "finding_counts": dict(sorted(finding_counts.items())),
        "signature_counts": dict(sorted(signature_counts.items())),
    }


def make_styles(fonts):
    """Create report styles with explicit contrast and compact readable tables."""
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="FUZRTitle", fontName=fonts["bold"], fontSize=17, leading=21,
        textColor=NAVY, alignment=TA_CENTER, spaceBefore=5, spaceAfter=5,
    ))
    styles.add(ParagraphStyle(
        name="FUZRSubtitle", fontName=fonts["italic"], fontSize=9.5, leading=12,
        textColor=MUTED, alignment=TA_CENTER, spaceAfter=11,
    ))
    styles.add(ParagraphStyle(
        name="FUZRHeading", fontName=fonts["bold"], fontSize=11.5, leading=14,
        textColor=NAVY, alignment=TA_LEFT, spaceBefore=10, spaceAfter=5,
        keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="FUZRBody", fontName=fonts["normal"], fontSize=9, leading=12,
        textColor=TEXT, alignment=TA_LEFT, spaceAfter=4,
    ))
    styles.add(ParagraphStyle(
        name="FUZRSmall", fontName=fonts["normal"], fontSize=7.5, leading=9,
        textColor=MUTED, alignment=TA_LEFT,
    ))
    styles.add(ParagraphStyle(
        name="FUZRTable", fontName=fonts["normal"], fontSize=7.2, leading=9,
        textColor=TEXT, alignment=TA_LEFT, wordWrap="CJK", splitLongWords=1,
    ))
    styles.add(ParagraphStyle(
        name="FUZRTableCenter", fontName=fonts["normal"], fontSize=7.2, leading=9,
        textColor=TEXT, alignment=TA_CENTER, wordWrap="CJK", splitLongWords=1,
    ))
    styles.add(ParagraphStyle(
        name="FUZRTableHeader", fontName=fonts["bold"], fontSize=7.3, leading=9,
        textColor=WHITE, alignment=TA_CENTER, wordWrap="CJK",
    ))
    styles.add(ParagraphStyle(
        name="FUZRMetric", fontName=fonts["bold"], fontSize=14, leading=16,
        textColor=NAVY, alignment=TA_CENTER,
    ))
    styles.add(ParagraphStyle(
        name="FUZRMetricLabel", fontName=fonts["normal"], fontSize=7.3, leading=9,
        textColor=MUTED, alignment=TA_CENTER,
    ))
    return styles


def _p(value, style, max_chars=None):
    text = "" if value is None else str(value)
    if max_chars is not None and len(text) > max_chars:
        text = text[:max_chars] + " … [truncated]"
    return Paragraph(escape(text).replace("\n", "<br/>"), style)


def _table_style(row_count, header=True, compact=False):
    commands = [
        ("GRID", (0, 0), (-1, -1), 0.45, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4 if compact else 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4 if compact else 6),
        ("TOPPADDING", (0, 0), (-1, -1), 3 if compact else 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3 if compact else 5),
        ("BACKGROUND", (0, 0), (-1, -1), WHITE),
    ]
    if header:
        commands.extend([
            ("BACKGROUND", (0, 0), (-1, 0), DARK_NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
            ("LINEBELOW", (0, 0), (-1, 0), 1.2, CYAN),
        ])
        for row in range(1, row_count):
            if row % 2 == 0:
                commands.append(("BACKGROUND", (0, row), (-1, row), LIGHT_BG))
    return TableStyle(commands)


def _make_table(rows, widths, header=True, repeat_rows=1, compact=False, long=False):
    table_cls = LongTable if long else Table
    kwargs = {"data": rows, "colWidths": widths, "hAlign": "LEFT"}
    if long:
        kwargs.update(repeatRows=repeat_rows if header else 0, splitByRow=1)
    table = table_cls(**kwargs)
    table.setStyle(_table_style(len(rows), header=header, compact=compact))
    return table


def _metric_cards(summary, styles):
    items = [
        ("Requests", summary.get("total", 0)),
        ("2xx / 3xx", summary.get("passed", 0)),
        ("HTTP 4xx", summary.get("client_errors", 0)),
        ("HTTP 5xx", summary.get("server_errors", 0)),
        ("Timeouts", summary.get("timeouts", 0)),
    ]
    cells = []
    for label, value in items:
        cells.append([
            _p(value, styles["FUZRMetric"]),
            _p(label, styles["FUZRMetricLabel"]),
        ])
    width = 170 * mm / len(cells)
    table = Table([[Table([[cell[0]], [cell[1]]], colWidths=[width - 2 * mm]) for cell in cells]], colWidths=[width] * len(cells))
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 1),
        ("RIGHTPADDING", (0, 0), (-1, -1), 1),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return table


def _detection_rows(summary, styles):
    rows = [[_p("Detection category", styles["FUZRTableHeader"]), _p("Count", styles["FUZRTableHeader"])]]
    finding_counts = summary.get("finding_counts", {})
    signature_counts = summary.get("signature_counts", {})

    for name, count in sorted(signature_counts.items()):
        rows.append([_p(SIGNATURE_LABELS.get(name, name.replace("_", " ").title()), styles["FUZRTable"]), _p(count, styles["FUZRTableCenter"])])
    for name, count in sorted(finding_counts.items()):
        if name == "error_signature":
            continue
        rows.append([_p(FINDING_LABELS.get(name, name.replace("_", " ").title()), styles["FUZRTable"]), _p(count, styles["FUZRTableCenter"])])

    if len(rows) == 1:
        rows.append([_p("No response indicators detected", styles["FUZRTable"]), _p("0", styles["FUZRTableCenter"])])
    return rows


def _result_evidence(item):
    parts = []
    signatures = _as_list(item.get("error_signatures"))
    findings = _as_list(item.get("findings"))
    if signatures:
        parts.append("Errors: " + ", ".join(signatures))
    other_findings = [FINDING_LABELS.get(x, x) for x in findings if x != "error_signature"]
    if other_findings:
        parts.append(", ".join(other_findings))
    if item.get("baseline_length_delta") is not None:
        adjusted_delta = item["baseline_length_delta"]
        echoed_bytes = max(0, int(item.get("echoed_input_bytes_removed", 0) or 0))
        raw_delta = item.get("raw_baseline_length_delta")
        if echoed_bytes:
            evidence = f"Echo-adjusted Δ: {adjusted_delta:+d} B; excluded {echoed_bytes} echoed B"
            if raw_delta is not None:
                evidence += f" (raw Δ: {raw_delta:+d} B)"
            parts.append(evidence)
        else:
            parts.append(f"Baseline size Δ: {adjusted_delta:+d} B")
    elif item.get("echoed_input_bytes_removed"):
        parts.append(
            f"Echo normalization: excluded {int(item['echoed_input_bytes_removed'])} bytes"
        )
    if item.get("error"):
        parts.append("Request: " + str(item["error"]))
    if not parts:
        return "—"
    return " | ".join(parts)


def _make_result_table(results, styles):
    header = [
        _p("#", styles["FUZRTableHeader"]),
        _p("Status", styles["FUZRTableHeader"]),
        _p("HTTP", styles["FUZRTableHeader"]),
        _p("Bytes", styles["FUZRTableHeader"]),
        _p("Time (s)", styles["FUZRTableHeader"]),
        _p("Test input", styles["FUZRTableHeader"]),
        _p("Detection evidence", styles["FUZRTableHeader"]),
    ]
    widths = [8 * mm, 20 * mm, 12 * mm, 14 * mm, 17 * mm, 43 * mm, 56 * mm]
    rows = [header]

    for item in results:
        rows.append([
            _p(item.get("case", ""), styles["FUZRTableCenter"], 12),
            _p(item.get("status", ""), styles["FUZRTableCenter"], 24),
            _p(item.get("http_status") if item.get("http_status") is not None else "—", styles["FUZRTableCenter"], 12),
            _p(item.get("response_length", "—"), styles["FUZRTableCenter"], 15),
            _p(item.get("elapsed_seconds") if item.get("elapsed_seconds") is not None else "—", styles["FUZRTableCenter"], 15),
            _p(item.get("input", ""), styles["FUZRTable"], MAX_INPUT_CHARS),
            _p(_result_evidence(item), styles["FUZRTable"], MAX_EVIDENCE_CHARS),
        ])

    return _make_table(rows, widths, header=True, repeat_rows=1, compact=True, long=True)


def _page_decorations(canvas, document):
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, PAGE_HEIGHT - 8 * mm, PAGE_WIDTH, 8 * mm, stroke=0, fill=1)
    canvas.setFillColor(CYAN)
    canvas.rect(0, PAGE_HEIGHT - 8 * mm, PAGE_WIDTH, 1.1 * mm, stroke=0, fill=1)
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.7)
    canvas.line(18 * mm, 17 * mm, PAGE_WIDTH - 18 * mm, 17 * mm)
    canvas.setFillColor(MUTED)
    canvas.setFont("Times-Roman", 8)
    canvas.drawString(19 * mm, 11 * mm, "FUZR  |  FIND. FUZZ. FIX.")
    canvas.drawRightString(PAGE_WIDTH - 19 * mm, 11 * mm, f"Page {document.page}")
    canvas.restoreState()


def generate_pdf_report(report):
    """Generate a polished, paginated A4 PDF report."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    fonts = get_fonts()
    styles = make_styles(fonts)
    created_stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    safe_mode = "".join(ch if ch.isalnum() or ch in "_-" else "_" for ch in str(report.get("mode", "http")))
    pdf_path = REPORTS_DIR / f"fuzr_{safe_mode}_{created_stamp}.pdf"

    document = SimpleDocTemplate(
        str(pdf_path), pagesize=A4,
        rightMargin=20 * mm, leftMargin=20 * mm,
        topMargin=17 * mm, bottomMargin=24 * mm,
        title="FUZR HTTP Application Fuzzing Report",
        author="FUZR",
        subject="Authorized HTTP/HTTPS application fuzzing results",
    )

    story = []
    if LOGO_PATH.is_file():
        try:
            logo = Image(str(LOGO_PATH))
            max_width, max_height = 125 * mm, 42 * mm
            scale = min(max_width / logo.imageWidth, max_height / logo.imageHeight, 1)
            logo.drawWidth = logo.imageWidth * scale
            logo.drawHeight = logo.imageHeight * scale
            logo.hAlign = "CENTER"
            story.extend([Spacer(1, 4 * mm), logo, Spacer(1, 3 * mm)])
        except Exception:
            story.append(_p("FUZR — APPLICATION FUZZING FRAMEWORK", styles["FUZRTitle"]))
    else:
        story.append(_p("FUZR — APPLICATION FUZZING FRAMEWORK", styles["FUZRTitle"]))

    story.append(_p("HTTP / HTTPS APPLICATION FUZZING REPORT", styles["FUZRTitle"]))
    story.append(_p("FIND. FUZZ. FIX.  |  Authorized application robustness testing", styles["FUZRSubtitle"]))

    story.append(_p("RUN OVERVIEW", styles["FUZRHeading"]))
    summary = report.get("summary", {})
    story.append(_metric_cards(summary, styles))

    info_rows = [
        [_p("Target URL", styles["FUZRTableHeader"]), _p(report.get("target", ""), styles["FUZRTable"])],
        [_p("Test mode", styles["FUZRTableHeader"]), _p(report.get("mode", ""), styles["FUZRTable"])],
        [_p("Generated (UTC)", styles["FUZRTableHeader"]), _p(report.get("created_at", ""), styles["FUZRTable"])],
    ]
    info = _make_table(info_rows, [35 * mm, 135 * mm], header=False, compact=True)
    info.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), DARK_NAVY),
        ("TEXTCOLOR", (0, 0), (0, -1), WHITE),
    ]))
    story.extend([Spacer(1, 4 * mm), info])

    story.append(_p("DETECTION SUMMARY", styles["FUZRHeading"]))
    story.append(_make_table(_detection_rows(summary, styles), [145 * mm, 25 * mm], compact=True))
    echoed_bytes = int(summary.get("echoed_input_bytes_excluded", 0) or 0)
    echoed_responses = int(summary.get("responses_with_echo_normalization", 0) or 0)
    story.append(Spacer(1, 1.5 * mm))
    story.append(_p(
        f"Response-size comparison excluded {echoed_bytes:,} bytes of recognised echoed input "
        f"across {echoed_responses} response(s). The Bytes column continues to show each full response body size.",
        styles["FUZRSmall"],
    ))

    story.append(_p("TEST CONFIGURATION", styles["FUZRHeading"]))
    metadata = report.get("metadata", {}) or {}
    metadata_rows = [
        [_p("Setting", styles["FUZRTableHeader"]), _p("Value", styles["FUZRTableHeader"])],
    ]
    for key, value in metadata.items():
        if isinstance(value, (list, tuple, set)):
            value = ", ".join(str(item) for item in value) or "—"
        elif isinstance(value, dict):
            value = "; ".join(f"{k}: {v}" for k, v in value.items())
        metadata_rows.append([
            _p(str(key).replace("_", " ").title(), styles["FUZRTable"]),
            _p(value, styles["FUZRTable"], 240),
        ])
    if len(metadata_rows) == 1:
        metadata_rows.append([_p("Configuration", styles["FUZRTable"]), _p("No metadata supplied", styles["FUZRTable"])])
    story.append(_make_table(metadata_rows, [60 * mm, 110 * mm], compact=True))

    story.append(_p("INDIVIDUAL REQUEST RESULTS", styles["FUZRHeading"]))
    story.append(_p(
        "Evidence is heuristic. A detected signature or unusual response is an observation, not proof of an exploitable vulnerability.",
        styles["FUZRSmall"],
    ))
    story.append(Spacer(1, 2 * mm))
    story.append(_make_result_table(report.get("results", []) or [], styles))

    story.append(Spacer(1, 5 * mm))
    story.append(_p("INTERPRETATION AND LIMITATIONS", styles["FUZRHeading"]))
    story.append(_p(
        "FUZR identifies selected response-body error signatures, input reflection, response-size deviations, timing deviations, HTTP status classes, and request failures. "
        "Detection depends on the application exposing recognisable evidence in the HTTP response. Generic error pages, custom error handling, localisation, "
        "minification, authentication requirements, and dynamic content can prevent or complicate detection. Absence of a finding does not demonstrate that an "
        "application is secure. Validate observations against application behaviour and server-side logs.",
        styles["FUZRBody"],
    ))
    story.append(_p(
        "Responsible use: run only against systems you own or are explicitly authorised to test. Use isolated lab targets, non-production data, and conservative settings.",
        styles["FUZRSmall"],
    ))

    document.build(story, onFirstPage=_page_decorations, onLaterPages=_page_decorations)
    return pdf_path


def save_report(mode, target, results, metadata=None):
    """Build and save one PDF report; preserve the existing return contract."""
    created = datetime.now(timezone.utc)
    report = {
        "tool": "FUZR",
        "mode": str(mode),
        "target": str(target),
        "created_at": created.isoformat(),
        "metadata": metadata or {},
        "summary": build_summary(results),
        "results": list(results or []),
    }
    try:
        pdf_path = generate_pdf_report(report)
    except Exception as exc:
        raise RuntimeError(f"Fuzzing completed, but PDF generation failed: {exc}") from exc
    return pdf_path, report["summary"]


def list_reports():
    """Return existing PDF reports, newest first."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    return sorted(REPORTS_DIR.glob("*.pdf"), key=lambda path: path.stat().st_mtime, reverse=True)
