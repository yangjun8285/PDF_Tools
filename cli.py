"""CLI entrypoint for PLT to PDF conversion."""

import argparse
from pathlib import Path
from pdf_split import PLTtoPDFConverter


def main():
    parser = argparse.ArgumentParser(
        description='Convert/split PDF, PLT, DXF, SVG and common design/image formats into tiled PDFs'
    )
    parser.add_argument(
        'input_file',
        type=str,
        help='Input file path (.pdf, .plt, .dxf, .svg, image formats; DWG requires external conversion)'
    )
    parser.add_argument(
        '-o', '--output',
        type=str,
        default=None,
        help='Output PDF file path (default: same name as input with .pdf extension)'
    )
    parser.add_argument(
        '--output-suffix',
        type=str,
        default='',
        help='Suffix appended to output filename stem (ignored when -o is provided)'
    )
    parser.add_argument(
        '-s', '--scale',
        type=float,
        default=1.0,
        help='Scale factor (default: 1.0 for real size)'
    )
    parser.add_argument(
        '--overlap-mm',
        type=float,
        default=0.0,
        help='Tile overlap in millimeters for split modes (default: 0.0)'
    )
    parser.add_argument(
        '-p', '--page-size',
        type=str,
        default='auto',
        help='Page size: auto, A0, A1, A2, A3, A4, LETTER, and split modes A0_MULTI..A4_MULTI, LETTER_MULTI (default: auto)'
    )

    args = parser.parse_args()

    if args.overlap_mm < 0:
        print("Error: --overlap-mm must be non-negative")
        return 1

    input_path = Path(args.input_file)
    if not input_path.exists():
        print(f"Error: File not found: {input_path}")
        return 1

    if args.output:
        output_path = Path(args.output)
    else:
        default_suffix = "_split" if input_path.suffix.lower() == '.pdf' else ""
        final_suffix = args.output_suffix if args.output_suffix else default_suffix
        if final_suffix:
            output_path = input_path.with_name(f"{input_path.stem}{final_suffix}.pdf")
        else:
            output_path = input_path.with_suffix('.pdf')

    converter = PLTtoPDFConverter(scale=args.scale, overlap_mm=args.overlap_mm)
    converter.convert(input_path, output_path, page_size=args.page_size)

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
