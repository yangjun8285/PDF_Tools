"""Compatibility wrapper for legacy imports and CLI execution."""

from hpgl_parser import HPGLParser
from pdf_split import PLTtoPDFConverter
from cli import main


if __name__ == '__main__':
    raise SystemExit(main())
