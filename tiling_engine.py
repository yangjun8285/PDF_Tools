"""Tiling math and page-size resolution helpers."""

import math


def resolve_multi_page_size(page_size_upper, page_sizes):
    """Resolve multi-page aliases to a base page size, or return None."""
    if page_size_upper in {'LETTER_MULTI', 'LETTER_TILED', 'MULTI_LETTER'}:
        return 'LETTER'

    if page_size_upper.endswith('_MULTI'):
        base_size = page_size_upper[:-6]
        if base_size in page_sizes:
            return base_size

    if page_size_upper.endswith('_TILED'):
        base_size = page_size_upper[:-6]
        if base_size in page_sizes:
            return base_size

    return None


def resolve_split_page_size(page_size_upper, page_sizes):
    """Resolve a page-size option to a base split page size."""
    multi_page_size = resolve_multi_page_size(page_size_upper, page_sizes)
    if multi_page_size:
        return multi_page_size
    if page_size_upper in page_sizes:
        return page_size_upper
    if page_size_upper == 'AUTO':
        return 'A4'
    return 'A4'


def compute_overlap_and_steps(printable_width, printable_height, overlap_mm, mm_unit):
    """Compute effective overlap and tile step sizes in points."""
    overlap_pts = overlap_mm * mm_unit
    overlap_x = min(max(0.0, overlap_pts), printable_width * 0.9)
    overlap_y = min(max(0.0, overlap_pts), printable_height * 0.9)
    step_x = printable_width - overlap_x
    step_y = printable_height - overlap_y
    return overlap_x, overlap_y, step_x, step_y


def compute_tile_count(content_width, content_height, printable_width, printable_height, step_x, step_y):
    """Compute number of tile columns and rows."""
    if content_width <= printable_width:
        cols = 1
    else:
        cols = math.ceil((content_width - printable_width) / step_x) + 1

    if content_height <= printable_height:
        rows = 1
    else:
        rows = math.ceil((content_height - printable_height) / step_y) + 1

    return max(1, cols), max(1, rows)
