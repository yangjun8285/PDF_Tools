"""PDF conversion module for PLT/HPGL drawings."""

from tempfile import NamedTemporaryFile
from pathlib import Path
import shutil
from reportlab.lib.pagesizes import A4, A3, A2, A1, A0, LETTER
from reportlab.lib.units import mm
from input_formats import SUPPORTED_INPUT_EXTENSIONS
from graphic_format_converters import convert_graphic_to_pdf
from tiling_engine import (
    resolve_multi_page_size,
    resolve_split_page_size,
    compute_overlap_and_steps,
    compute_tile_count,
)
from pdf_overlay_guides import draw_tile_guides, create_split_overlay_page

try:
    from pypdf import PdfReader, PdfWriter, Transformation
except ImportError:  # pragma: no cover - handled at runtime
    PdfReader = None
    PdfWriter = None
    Transformation = None


class PLTtoPDFConverter:
    """Convert HPGL/PLT to PDF."""

    HPGL_UNITS_PER_MM = 40
    PAGE_SIZES = {
        'A0': A0,
        'A1': A1,
        'A2': A2,
        'A3': A3,
        'A4': A4,
        'LETTER': LETTER,
    }

    def __init__(self, scale=1.0, overlap_mm=0.0):
        self.scale = scale
        self.overlap_mm = max(0.0, overlap_mm)

    def _resolve_multi_page_size(self, page_size_upper):
        """Resolve multi-page aliases to a base page size, or return None."""
        return resolve_multi_page_size(page_size_upper, self.PAGE_SIZES)

    def _resolve_split_page_size(self, page_size_upper):
        """Resolve a page-size option to a base split page size."""
        return resolve_split_page_size(page_size_upper, self.PAGE_SIZES)

    def split_existing_pdf(self, input_pdf, output_pdf, page_size='A4'):
        """Split an existing PDF into tiled pages of the selected paper size."""
        if PdfReader is None or PdfWriter is None or Transformation is None:
            raise RuntimeError(
                "PDF split requires the 'pypdf' package. Install with: pip install pypdf"
            )

        page_size_upper = page_size.upper()
        split_page_size = self._resolve_split_page_size(page_size_upper)
        page_width, page_height = self.PAGE_SIZES[split_page_size]

        margin = 10 * mm
        printable_width = page_width - (2 * margin)
        printable_height = page_height - (2 * margin)

        overlap_x, overlap_y, step_x, step_y = compute_overlap_and_steps(
            printable_width,
            printable_height,
            self.overlap_mm,
            mm,
        )

        print(f"Reading PDF file: {input_pdf}")
        print(f"Output tiling paper size: {split_page_size}")
        print(f"Printable area: {printable_width/mm:.2f} mm × {printable_height/mm:.2f} mm")
        print(f"Overlap: {overlap_x/mm:.2f} mm (X), {overlap_y/mm:.2f} mm (Y)")

        reader = PdfReader(str(input_pdf))
        writer = PdfWriter()

        total_output_pages = 0

        for src_page_index, src_page in enumerate(reader.pages):
            src_width = float(src_page.mediabox.width)
            src_height = float(src_page.mediabox.height)

            cols, rows = compute_tile_count(
                src_width,
                src_height,
                printable_width,
                printable_height,
                step_x,
                step_y,
            )

            print(
                f"Source page {src_page_index + 1}: "
                f"{src_width/mm:.2f} mm × {src_height/mm:.2f} mm -> {cols} × {rows} tiles"
            )

            tile_count = rows * cols
            page_number = 0

            for row in range(rows):
                row_from_bottom = rows - 1 - row
                tile_origin_y = row_from_bottom * step_y

                for col in range(cols):
                    tile_origin_x = col * step_x
                    page_number += 1
                    total_output_pages += 1

                    output_page = writer.add_blank_page(width=page_width, height=page_height)
                    translation = Transformation().translate(
                        tx=margin - tile_origin_x,
                        ty=margin - tile_origin_y,
                    )
                    output_page.merge_transformed_page(src_page, translation)

                    overlay_page = create_split_overlay_page(
                        page_width=page_width,
                        page_height=page_height,
                        margin=margin,
                        printable_width=printable_width,
                        printable_height=printable_height,
                        row=row,
                        col=col,
                        rows=rows,
                        cols=cols,
                        overlap_x=overlap_x,
                        overlap_y=overlap_y,
                        page_number=page_number,
                        total_pages=tile_count,
                    )
                    output_page.merge_page(overlay_page)

        with open(output_pdf, 'wb') as output_stream:
            writer.write(output_stream)

        print(f"Created {total_output_pages} tiled page(s)")
        print(f"PDF saved successfully: {output_pdf}")

    def convert(self, plt_file, pdf_file, page_size='auto'):
        input_path = Path(plt_file)
        suffix = input_path.suffix.lower()

        if suffix not in SUPPORTED_INPUT_EXTENSIONS:
            raise RuntimeError(f"Unsupported input format: {suffix}")

        if suffix == '.pdf':
            self.split_existing_pdf(input_path, pdf_file, page_size=page_size)
            return

        page_size_upper = page_size.upper()
        multi_page_size = self._resolve_multi_page_size(page_size_upper)

        temp_pdf_path = None
        try:
            with NamedTemporaryFile(suffix='.pdf', delete=False) as temp_pdf:
                temp_pdf_path = Path(temp_pdf.name)

            base_page_size = 'auto' if multi_page_size else page_size
            convert_graphic_to_pdf(
                input_path,
                temp_pdf_path,
                scale=self.scale,
                page_size=base_page_size,
                page_sizes=self.PAGE_SIZES,
            )

            if multi_page_size:
                print(f"Creating PDF: {pdf_file}")
                self.split_existing_pdf(temp_pdf_path, pdf_file, page_size=page_size)
            else:
                output_path = Path(pdf_file)
                output_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(temp_pdf_path, output_path)
                print(f"PDF saved successfully: {output_path}")
        finally:
            if temp_pdf_path and temp_pdf_path.exists():
                temp_pdf_path.unlink(missing_ok=True)
