"""Converters for non-PLT/PDF input formats."""

import re
from pathlib import Path
from tempfile import NamedTemporaryFile
import os
import shlex
import shutil
import subprocess
import importlib

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from hpgl_parser import HPGLParser

from input_formats import IMAGE_INPUT_EXTENSIONS


def _parse_plt_commands(input_path):
    parser = HPGLParser()
    commands = parser.parse_file(input_path)
    if not commands:
        raise RuntimeError("No drawing commands found in PLT file")
    return commands, parser.get_bounds()


def _transform_coord(x, y, min_x, min_y, scale_factor, offset_x, offset_y):
    return (x - min_x) * scale_factor + offset_x, (y - min_y) * scale_factor + offset_y


def _draw_hpgl_commands(c, commands, transform_func):
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.5)

    current_pos = None
    for cmd, coords in commands:
        if cmd == 'MOVE':
            if coords:
                current_pos = coords[0]
        elif cmd == 'LINE':
            if current_pos and coords:
                path = c.beginPath()
                x, y = transform_func(*current_pos)
                path.moveTo(x, y)

                for coord in coords:
                    x, y = transform_func(*coord)
                    path.lineTo(x, y)
                    current_pos = coord

                c.drawPath(path, stroke=1, fill=0)


def convert_plt_to_pdf(input_path, output_pdf, scale=1.0, page_size='auto', page_sizes=None):
    """Convert PLT to PDF using the same conversion path as other formats."""
    if page_sizes is None:
        page_sizes = {}

    commands, bounds = _parse_plt_commands(input_path)
    min_x, min_y, max_x, max_y = bounds

    hpgl_units_per_mm = 40
    width_hpgl = max_x - min_x
    height_hpgl = max_y - min_y
    width_mm = (width_hpgl / hpgl_units_per_mm) * scale
    height_mm = (height_hpgl / hpgl_units_per_mm) * scale

    page_size_upper = page_size.upper()
    if page_size == 'auto' or page_size_upper.endswith('_MULTI') or page_size_upper.endswith('_TILED'):
        margin = 10 * mm
        page_width = width_mm * mm + 2 * margin
        page_height = height_mm * mm + 2 * margin
    else:
        page_width, page_height = page_sizes.get(page_size_upper, (None, None))
        if page_width is None or page_height is None:
            margin = 10 * mm
            page_width = width_mm * mm + 2 * margin
            page_height = height_mm * mm + 2 * margin

    c = canvas.Canvas(str(output_pdf), pagesize=(page_width, page_height))

    margin = 10 * mm
    offset_x = margin
    offset_y = margin

    scale_x = (page_width - 2 * margin) / width_hpgl
    scale_y = (page_height - 2 * margin) / height_hpgl
    scale_factor = min(scale_x, scale_y)

    if scale_x > scale_y:
        offset_x = (page_width - width_hpgl * scale_factor) / 2
    else:
        offset_y = (page_height - height_hpgl * scale_factor) / 2

    def transform(x, y):
        return _transform_coord(x, y, min_x, min_y, scale_factor, offset_x, offset_y)

    _draw_hpgl_commands(c, commands, transform)
    c.save()


def convert_image_to_pdf(input_path, output_pdf):
    """Convert common raster image formats to a single-page PDF."""
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Image input requires Pillow. Install with: pip install pillow") from exc

    with Image.open(input_path) as img:
        if img.mode in ('RGBA', 'LA', 'P'):
            rgb_image = Image.new('RGB', img.size, (255, 255, 255))
            if img.mode == 'P':
                img = img.convert('RGBA')
            rgb_image.paste(img, mask=img.split()[-1] if img.mode in ('RGBA', 'LA') else None)
            img = rgb_image
        elif img.mode != 'RGB':
            img = img.convert('RGB')

        img.save(output_pdf, 'PDF', resolution=300.0)


def convert_svg_to_pdf(input_path, output_pdf):
    """Convert SVG to PDF."""
    try:
        cairosvg = importlib.import_module('cairosvg')
    except ImportError as exc:
        raise RuntimeError("SVG input requires cairosvg. Install with: pip install cairosvg") from exc

    cairosvg.svg2pdf(url=str(input_path), write_to=str(output_pdf))


def convert_dxf_to_pdf(input_path, output_pdf):
    """Convert DXF to PDF using ezdxf + matplotlib rendering."""
    try:
        ezdxf = importlib.import_module('ezdxf')
        drawing_module = importlib.import_module('ezdxf.addons.drawing')
        drawing_matplotlib_module = importlib.import_module('ezdxf.addons.drawing.matplotlib')
        plt = importlib.import_module('matplotlib.pyplot')
    except ImportError as exc:
        raise RuntimeError(
            "DXF input requires ezdxf and matplotlib. Install with: pip install ezdxf matplotlib"
        ) from exc

    Frontend = drawing_module.Frontend
    RenderContext = drawing_module.RenderContext
    MatplotlibBackend = drawing_matplotlib_module.MatplotlibBackend

    doc = ezdxf.readfile(str(input_path))
    msp = doc.modelspace()

    fig = plt.figure()
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_aspect('equal')
    ax.axis('off')

    context = RenderContext(doc)
    backend = MatplotlibBackend(ax)
    Frontend(context, backend).draw_layout(msp, finalize=True)
    fig.savefig(str(output_pdf), format='pdf', bbox_inches='tight', pad_inches=0)
    plt.close(fig)


def convert_dwg_to_dxf(input_path, output_dxf):
    """Convert DWG to DXF using external converter hook."""
    input_path = Path(input_path)
    output_dxf = Path(output_dxf)
    output_dxf.parent.mkdir(parents=True, exist_ok=True)

    command_template = os.environ.get('PDF_MODIFIER_DWG_TO_DXF_CMD', '').strip()
    if command_template:
        command = command_template.format(input=str(input_path), output=str(output_dxf))
        parsed = shlex.split(command, posix=False)
        subprocess.run(parsed, check=True)
        if not output_dxf.exists():
            raise RuntimeError(
                "DWG converter command completed but output DXF was not created. "
                "Check PDF_MODIFIER_DWG_TO_DXF_CMD placeholders {input} and {output}."
            )
        return

    dwg2dxf_cmd = shutil.which('dwg2dxf')
    if dwg2dxf_cmd:
        subprocess.run([dwg2dxf_cmd, str(input_path), str(output_dxf)], check=True)
        if not output_dxf.exists():
            raise RuntimeError("dwg2dxf command ran but did not produce output DXF")
        return

    raise RuntimeError(
        "DWG conversion requires an external converter. "
        "Set env var PDF_MODIFIER_DWG_TO_DXF_CMD with command template using {input} and {output}, "
        "or install a dwg2dxf CLI."
    )


def convert_graphic_to_pdf(input_path, output_pdf, scale=1.0, page_size='auto', page_sizes=None):
    """Convert supported non-PDF formats (including PLT) to PDF."""
    suffix = Path(input_path).suffix.lower()

    if suffix == '.plt':
        convert_plt_to_pdf(input_path, output_pdf, scale=scale, page_size=page_size, page_sizes=page_sizes)
        return

    if suffix in IMAGE_INPUT_EXTENSIONS:
        convert_image_to_pdf(input_path, output_pdf)
        return

    if suffix == '.svg':
        convert_svg_to_pdf(input_path, output_pdf)
        return

    if suffix == '.dxf':
        convert_dxf_to_pdf(input_path, output_pdf)
        return

    if suffix in {'.ai', '.eps'}:
        convert_image_to_pdf(input_path, output_pdf)
        return

    if suffix == '.dwg':
        temp_dxf_path = None
        try:
            with NamedTemporaryFile(suffix='.dxf', delete=False) as temp_dxf:
                temp_dxf_path = Path(temp_dxf.name)

            convert_dwg_to_dxf(input_path, temp_dxf_path)
            convert_dxf_to_pdf(temp_dxf_path, output_pdf)
            return
        finally:
            if temp_dxf_path and temp_dxf_path.exists():
                temp_dxf_path.unlink(missing_ok=True)

    raise RuntimeError(f"Unsupported input format: {suffix}")
