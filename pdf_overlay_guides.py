"""Overlay guideline rendering for split/tiled PDF pages."""

from io import BytesIO

from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm

try:
    from pypdf import PdfReader
except ImportError:  # pragma: no cover - handled at runtime
    PdfReader = None


def draw_tile_guides(
    c,
    margin,
    printable_width,
    printable_height,
    row,
    col,
    rows,
    cols,
    overlap_x,
    overlap_y,
):
    """Draw a single set of glue guidelines and tile marks for assembly."""
    if overlap_x > 0 or overlap_y > 0:
        guide_offset = min(5 * mm, max(overlap_x, overlap_y) / 2)
    else:
        guide_offset = 5 * mm

    c.saveState()
    c.setStrokeColor(colors.lightgrey)
    c.setLineWidth(0.6)
    c.setDash(3, 2)

    if col > 0:
        x_left_glue = margin + guide_offset
        c.line(x_left_glue, margin, x_left_glue, margin + printable_height)
    if col < cols - 1:
        x_right_glue = margin + printable_width - guide_offset
        c.line(x_right_glue, margin, x_right_glue, margin + printable_height)
    if row > 0:
        y_top_glue = margin + printable_height - guide_offset
        c.line(margin, y_top_glue, margin + printable_width, y_top_glue)
    if row < rows - 1:
        y_bottom_glue = margin + guide_offset
        c.line(margin, y_bottom_glue, margin + printable_width, y_bottom_glue)

    c.setDash()
    c.setFillColor(colors.grey)
    c.setFont("Helvetica", 7)

    if col > 0:
        c.drawString(margin + 2, margin + printable_height / 2, "GLUE ←")
    if col < cols - 1:
        c.drawRightString(margin + printable_width - 2, margin + printable_height / 2, "→ GLUE")
    if row > 0:
        c.drawCentredString(margin + printable_width / 2, margin + printable_height - 9, "GLUE ↑")
    if row < rows - 1:
        c.drawCentredString(margin + printable_width / 2, margin + 2, "GLUE ↓")

    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(margin + 3, margin + printable_height - 12, f"({row + 1}-{col + 1})")

    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(
        margin + printable_width - 3,
        margin + printable_height - 12,
        f"({row + 1}-{col + 1})",
    )
    c.restoreState()


def create_split_overlay_page(
    page_width,
    page_height,
    margin,
    printable_width,
    printable_height,
    row,
    col,
    rows,
    cols,
    overlap_x,
    overlap_y,
    page_number,
    total_pages,
):
    """Create a PDF page with split guides to overlay on tiled output pages."""
    if PdfReader is None:
        raise RuntimeError("PDF split overlays require the 'pypdf' package. Install with: pip install pypdf")

    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=(page_width, page_height))

    draw_tile_guides(
        c,
        margin=margin,
        printable_width=printable_width,
        printable_height=printable_height,
        row=row,
        col=col,
        rows=rows,
        cols=cols,
        overlap_x=overlap_x,
        overlap_y=overlap_y,
    )

    c.setFont("Helvetica", 8)
    c.drawString(
        margin,
        6,
        f"Page {page_number}/{total_pages} (row {row + 1}, col {col + 1})",
    )
    c.save()

    buffer.seek(0)
    return PdfReader(buffer).pages[0]
