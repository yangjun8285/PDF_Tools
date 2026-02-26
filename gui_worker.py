"""Background conversion worker helpers for the GUI."""

from pathlib import Path
from pdf_split import PLTtoPDFConverter


def normalize_output_folder(output_folder_text):
    """Convert output folder text from GUI to Path or None."""
    if output_folder_text == "Same as input files":
        return None
    return Path(output_folder_text)


def run_batch_conversion(
    selected_files,
    scale,
    overlap_mm,
    page_size,
    output_suffix,
    output_folder,
    log,
    update_status,
    set_progress,
):
    """Convert all selected files and return (successful, failed)."""
    total_files = len(selected_files)
    successful = 0
    failed = 0

    log(f"Starting conversion of {total_files} file(s)...")
    log(f"Scale: {scale}, Page Size: {page_size}")
    log(f"Overlap: {overlap_mm:.2f} mm")
    if output_suffix:
        log(f"Output suffix: {output_suffix}")
    log("-" * 80)

    for i, file_path in enumerate(selected_files):
        try:
            input_path = Path(file_path)
            input_suffix = input_path.suffix.lower()
            is_pdf_input = input_suffix == '.pdf'
            is_plt_input = input_suffix == '.plt'
            default_suffix = "_split" if is_pdf_input else ""
            final_suffix = output_suffix if output_suffix else default_suffix
            output_name = f"{input_path.stem}{final_suffix}.pdf"

            if output_folder:
                output_path = output_folder / output_name
            else:
                output_path = input_path.with_name(output_name)

            log(f"\n[{i+1}/{total_files}] Converting: {input_path.name}")
            update_status(f"Converting {i+1}/{total_files}: {input_path.name}")
            if (
                page_size.upper() in {'MULTI_LETTER'}
                or page_size.upper().endswith('_MULTI')
                or page_size.upper().endswith('_TILED')
            ):
                log("  ✂️ Mode: PDF split (multi-page tiling)")

            converter = PLTtoPDFConverter(scale=scale, overlap_mm=overlap_mm)
            if is_plt_input:
                from hpgl_parser import HPGLParser

                parser = HPGLParser()
                commands = parser.parse_file(input_path)

                if not commands:
                    log("  ❌ No drawing commands found!")
                    failed += 1
                    continue

                min_x, min_y, max_x, max_y = parser.get_bounds()
                width_hpgl = max_x - min_x
                height_hpgl = max_y - min_y
                width_mm = (width_hpgl / converter.HPGL_UNITS_PER_MM) * scale
                height_mm = (height_hpgl / converter.HPGL_UNITS_PER_MM) * scale

                log(f"  📏 Size: {width_mm:.1f} mm × {height_mm:.1f} mm")
                log(f"  📝 Commands: {len(commands)}")
            else:
                log(f"  📄 Input Type: {input_suffix.replace('.', '').upper()}")

            converter.convert(input_path, output_path, page_size=page_size)

            log(f"  ✅ Saved: {output_path.name}")
            successful += 1

        except Exception as exc:
            log(f"  ❌ Error: {str(exc)}")
            failed += 1

        progress = ((i + 1) / total_files) * 100
        set_progress(progress)

    log("-" * 80)
    log("\nConversion complete!")
    log(f"✅ Successful: {successful}")
    if failed > 0:
        log(f"❌ Failed: {failed}")

    return successful, failed
