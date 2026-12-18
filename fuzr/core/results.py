
"""PDF report generation for FUZR."""

from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Image,
    LongTable,
    TableStyle,
    KeepTogether,
    HRFlowable,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORTS_DIR = PROJECT_ROOT / "reports"
LOGO_PATH = PROJECT_ROOT / "assets" / "fuzr_logo.png"

PAGE_WIDTH, PAGE_HEIGHT = A4

NAVY = colors.HexColor("#17132E")
DARK_NAVY = colors.HexColor("#211B42")
CYAN = colors.HexColor("#00DDF5")
MAGENTA = colors.HexColor("#F000B8")
LIGHT_BG = colors.HexColor("#F2F4F8")
BORDER_COLOR = colors.HexColor("#282044")
TEXT_COLOR = colors.HexColor("#20202A")
MUTED_COLOR = colors.HexColor("#555568")
WHITE = colors.white

MAX_CELL_CHARS = 180
RESULTS_PER_TABLE = 20


def get_fonts():
    """Register Times New Roman when available."""

    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    font_dir = Path("C:/Windows/Fonts")

    font_files = {
        "FUZRTimes": font_dir / "times.ttf",
        "FUZRTimes-Bold": font_dir / "timesbd.ttf",
        "FUZRTimes-Italic": font_dir / "timesi.ttf",
        "FUZRTimes-BoldItalic": font_dir / "timesbi.ttf",
    }

    if all(path.exists() for path in font_files.values()):
        for font_name, font_path in font_files.items():
            if font_name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(
                    TTFont(font_name, str(font_path))
                )

        pdfmetrics.registerFontFamily(
            "FUZRTimes",
            normal="FUZRTimes",
            bold="FUZRTimes-Bold",
            italic="FUZRTimes-Italic",
            boldItalic="FUZRTimes-BoldItalic",
        )

        return {
            "normal": "FUZRTimes",
            "bold": "FUZRTimes-Bold",
            "italic": "FUZRTimes-Italic",
        }

    return {
        "normal": "Times-Roman",
        "bold": "Times-Bold",
        "italic": "Times-Italic",
    }


def build_summary(results):
    statuses = [item.get("status") for item in results]

    return {
        "total": len(results),
        "passed": statuses.count("ok"),
        "client_errors": statuses.count("client_error"),
        "server_errors": statuses.count("server_error"),
        "timeouts": statuses.count("timeout"),
        "warnings": statuses.count("warning"),
        "other_errors": sum(
            status in {"request_error", "unexpected_status"}
            for status in statuses
        ),
    }


def make_styles(fonts):
    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="FUZRBody",
            fontName=fonts["normal"],
            fontSize=12,
            leading=15,
            textColor=TEXT_COLOR,
            alignment=TA_LEFT,
            spaceAfter=5,
        )
    )

    styles.add(
        ParagraphStyle(
            name="FUZRTitle",
            fontName=fonts["bold"],
            fontSize=16,
            leading=20,
            textColor=NAVY,
            alignment=TA_CENTER,
            spaceBefore=8,
            spaceAfter=12,
        )
    )

    styles.add(
        ParagraphStyle(
            name="FUZRHeading",
            fontName=fonts["bold"],
            fontSize=14,
            leading=18,
            textColor=NAVY,
            alignment=TA_LEFT,
            spaceBefore=12,
            spaceAfter=7,
        )
    )

    styles.add(
        ParagraphStyle(
            name="FUZRTable",
            fontName=fonts["normal"],
            fontSize=8,
            leading=10,
            textColor=TEXT_COLOR,
            wordWrap="CJK",
            splitLongWords=1,
        )
    )

    styles.add(
        ParagraphStyle(
            name="FUZRTableHeader",
            fontName=fonts["bold"],
            fontSize=9,
            leading=11,
            textColor=WHITE,
            alignment=TA_CENTER,
            wordWrap="CJK",
        )
    )

    styles.add(
        ParagraphStyle(
            name="FUZRSmall",
            fontName=fonts["italic"],
            fontSize=10,
            leading=13,
            textColor=MUTED_COLOR,
            alignment=TA_CENTER,
        )
    )

    return styles


def page_decorations(canvas, document):
    """Draw page borders and footer."""

    canvas.saveState()

    canvas.setStrokeColor(BORDER_COLOR)
    canvas.setLineWidth(2.5)

    canvas.rect(
        12 * mm,
        12 * mm,
        PAGE_WIDTH - 24 * mm,
        PAGE_HEIGHT - 24 * mm,
        stroke=1,
        fill=0,
    )

    canvas.setStrokeColor(CYAN)
    canvas.setLineWidth(1.1)

    canvas.line(
        17 * mm,
        20 * mm,
        PAGE_WIDTH - 17 * mm,
        20 * mm,
    )

    canvas.setFont("Times-Roman", 9)
    canvas.setFillColor(MUTED_COLOR)

    canvas.drawString(
        18 * mm,
        14 * mm,
        "FUZR | FIND. FUZZ. FIX.",
    )

    canvas.drawRightString(
        PAGE_WIDTH - 18 * mm,
        14 * mm,
        f"Page {document.page}",
    )

    canvas.restoreState()


def paragraph(value, style, max_length=MAX_CELL_CHARS):
    """Create a safe paragraph with bounded display length."""

    value = str(value)

    if max_length is not None and len(value) > max_length:
        value = value[:max_length] + " ... [truncated]"

    value = escape(value).replace("\n", "<br/>")

    return Paragraph(value, style)


def make_table(data, col_widths, header=True, repeat_rows=1):
    """Create a consistently styled table."""

    table = LongTable(
        data,
        colWidths=col_widths,
        repeatRows=repeat_rows if header else 0,
        hAlign="LEFT",
        splitByRow=1,
    )

    commands = [
        ("GRID", (0, 0), (-1, -1), 0.8, colors.HexColor("#A7A7B8")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("BACKGROUND", (0, 0), (-1, -1), WHITE),
    ]

    if header:
        commands.extend([
            ("BACKGROUND", (0, 0), (-1, 0), DARK_NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
            ("LINEBELOW", (0, 0), (-1, 0), 1.5, CYAN),
        ])

        for row in range(1, len(data)):
            if row % 2 == 0:
                commands.append(
                    ("BACKGROUND", (0, row), (-1, row), LIGHT_BG)
                )

    table.setStyle(TableStyle(commands))
    return table


def make_result_table(results, styles):
    """Build request-result tables in manageable batches."""

    header = [
        paragraph("Case", styles["FUZRTableHeader"]),
        paragraph("Status", styles["FUZRTableHeader"]),
        paragraph("Input", styles["FUZRTableHeader"]),
        paragraph("HTTP", styles["FUZRTableHeader"]),
        paragraph("Bytes", styles["FUZRTableHeader"]),
        paragraph("Time (s)", styles["FUZRTableHeader"]),
        paragraph("Error", styles["FUZRTableHeader"]),
    ]

    col_widths = [
        11 * mm,
        23 * mm,
        63 * mm,
        14 * mm,
        16 * mm,
        20 * mm,
        18 * mm,
    ]

    if not results:
        rows = [
            header,
            [
                paragraph("-", styles["FUZRTable"])
                for _ in range(7)
            ],
        ]
        return [make_table(rows, col_widths)]

    tables = []

    for start in range(0, len(results), RESULTS_PER_TABLE):
        batch = results[start:start + RESULTS_PER_TABLE]
        rows = [header]

        for item in batch:
            rows.append([
                paragraph(item.get("case", ""), styles["FUZRTable"], 30),
                paragraph(item.get("status", ""), styles["FUZRTable"], 40),
                paragraph(item.get("input", ""), styles["FUZRTable"], 100),
                paragraph(item.get("http_status") or "-", styles["FUZRTable"], 20),
                paragraph(item.get("response_length", ""), styles["FUZRTable"], 30),
                paragraph(item.get("elapsed_seconds", ""), styles["FUZRTable"], 30),
                paragraph(item.get("error") or "-", styles["FUZRTable"], 100),
            ])

        tables.append(make_table(rows, col_widths))

    return tables


def generate_pdf_report(report):
    """Generate a formatted A4 PDF report."""

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    fonts = get_fonts()
    styles = make_styles(fonts)

    filename = (
        f"fuzr_{report['mode']}_"
        f"{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')}.pdf"
    )

    pdf_path = REPORTS_DIR / filename

    document = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=27 * mm,
        title="FUZR Fuzzing Report",
        author="FUZR",
        subject="HTTP Application Fuzzing Results",
    )

    story = []

    # Centered logo at the beginning of the report.
    if LOGO_PATH.exists():
        logo = Image(str(LOGO_PATH))
        logo_width = 145 * mm
        logo_height = logo_width * (logo.imageHeight / logo.imageWidth)

        max_logo_height = 65 * mm

        if logo_height > max_logo_height:
            scale = max_logo_height / logo_height
            logo_width *= scale
            logo_height *= scale

        logo.drawWidth = logo_width
        logo.drawHeight = logo_height
        logo.hAlign = "CENTER"

        story.append(Spacer(1, 8 * mm))
        story.append(logo)
        story.append(Spacer(1, 8 * mm))
    else:
        story.append(
            paragraph(
                "FUZR - APPLICATION FUZZING FRAMEWORK",
                styles["FUZRTitle"],
            )
        )

    story.append(
        paragraph(
            "HTTP APPLICATION FUZZING REPORT",
            styles["FUZRTitle"],
        )
    )

    story.append(
        paragraph(
            "Find. Fuzz. Fix. | Authorized Application Security Testing",
            styles["FUZRSmall"],
            None,
        )
    )

    story.append(Spacer(1, 8 * mm))

    # Report information.
    story.append(
        paragraph("REPORT INFORMATION", styles["FUZRHeading"], None)
    )

    info_rows = [
        [
            paragraph("Target", styles["FUZRTableHeader"], None),
            paragraph(report.get("target", ""), styles["FUZRTable"], 250),
        ],
        [
            paragraph("Testing Mode", styles["FUZRTableHeader"], None),
            paragraph(report.get("mode", ""), styles["FUZRTable"], 100),
        ],
        [
            paragraph("Generated", styles["FUZRTableHeader"], None),
            paragraph(report.get("created_at", ""), styles["FUZRTable"], 100),
        ],
    ]

    story.append(
        make_table(
            info_rows,
            [38 * mm, 132 * mm],
            header=False,
        )
    )

    # Execution summary.
    story.append(
        paragraph("EXECUTION SUMMARY", styles["FUZRHeading"], None)
    )

    summary_rows = [[
        paragraph("Metric", styles["FUZRTableHeader"], None),
        paragraph("Result", styles["FUZRTableHeader"], None),
    ]]

    for key, value in report.get("summary", {}).items():
        summary_rows.append([
            paragraph(key.replace("_", " ").title(), styles["FUZRTable"], 80),
            paragraph(value, styles["FUZRTable"], 30),
        ])

    story.append(
        make_table(
            summary_rows,
            [125 * mm, 45 * mm],
        )
    )

    # Configuration metadata.
    story.append(
        paragraph("TEST CONFIGURATION", styles["FUZRHeading"], None)
    )

    metadata_rows = [[
        paragraph("Setting", styles["FUZRTableHeader"], None),
        paragraph("Value", styles["FUZRTableHeader"], None),
    ]]

    metadata = report.get("metadata", {})

    if metadata:
        for key, value in metadata.items():
            metadata_rows.append([
                paragraph(key.replace("_", " ").title(), styles["FUZRTable"], 100),
                paragraph(value, styles["FUZRTable"], 180),
            ])
    else:
        metadata_rows.append([
            paragraph("Metadata", styles["FUZRTable"], 50),
            paragraph("No metadata available", styles["FUZRTable"], 100),
        ])

    story.append(
        make_table(
            metadata_rows,
            [65 * mm, 105 * mm],
        )
    )

    # Individual request results.
    story.append(
        paragraph("INDIVIDUAL REQUEST RESULTS", styles["FUZRHeading"], None)
    )

    story.extend(
        make_result_table(
            report.get("results", []),
            styles,
        )
    )

    story.append(Spacer(1, 8 * mm))

    story.append(
        paragraph("ANALYST NOTES AND DISCLAIMER", styles["FUZRHeading"], None)
    )

    story.append(
        paragraph(
            "HTTP errors, timeouts, and unusual responses are observations, "
            "not proof of vulnerabilities. Findings must be reviewed and "
            "validated manually in the context of the target application. "
            "FUZR is intended for authorized security testing only.",
            styles["FUZRBody"],
            None,
        )
    )

    document.build(
        story,
        onFirstPage=page_decorations,
        onLaterPages=page_decorations,
    )

    return pdf_path


def save_report(mode, target, results, metadata=None):
    """Build and save a PDF report."""

    created = datetime.now(timezone.utc)

    report = {
        "tool": "FUZR",
        "mode": mode,
        "target": str(target),
        "created_at": created.isoformat(),
        "metadata": metadata or {},
        "summary": build_summary(results),
        "results": results,
    }

    try:
        pdf_path = generate_pdf_report(report)
    except Exception as exc:
        raise RuntimeError(
            f"Fuzzing completed, but PDF generation failed: {exc}"
        ) from exc

    return pdf_path, report["summary"]


def list_reports():
    """Return existing PDF reports, newest first."""

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    return sorted(
        REPORTS_DIR.glob("*.pdf"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
