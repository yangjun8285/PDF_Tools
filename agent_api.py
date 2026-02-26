"""FastAPI service for agent-callable and web-based multi-format splitting."""

from __future__ import annotations

from pathlib import Path
from tempfile import gettempdir
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from pdf_split import PLTtoPDFConverter
from input_formats import SUPPORTED_INPUT_EXTENSIONS


app = FastAPI(
    title="PDF Modifier Agent API",
    description="Agent-callable API for splitting PLT/PDF into tiled pages.",
    version="1.0.0",
)


class SplitRequest(BaseModel):
    input_path: str = Field(..., description="Absolute path to supported input file (.pdf, .plt, .dxf, .svg, images, etc.)")
    output_path: str | None = Field(None, description="Absolute output path; optional")
    page_size: str = Field("A4_MULTI", description="Split size: A4_MULTI, A3_MULTI, LETTER_MULTI, etc.")
    overlap_mm: float = Field(0.0, ge=0, description="Overlap in millimeters")
    scale: float = Field(1.0, gt=0, description="Scale factor for PLT input")
    output_suffix: str = Field("", description="Suffix used when output_path is omitted")


class SplitResponse(BaseModel):
    ok: bool
    output_path: str
    input_type: str
    page_size: str
    overlap_mm: float


def _build_output_path(input_path: Path, output_path: str | None, output_suffix: str) -> Path:
    if output_path:
        return Path(output_path)

    default_suffix = "_split" if input_path.suffix.lower() == ".pdf" else ""
    final_suffix = output_suffix if output_suffix else default_suffix

    if final_suffix:
        return input_path.with_name(f"{input_path.stem}{final_suffix}.pdf")
    return input_path.with_suffix(".pdf")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/agent/split", response_model=SplitResponse)
def agent_split(req: SplitRequest):
    input_path = Path(req.input_path)
    if not input_path.exists():
        raise HTTPException(status_code=404, detail=f"Input file not found: {input_path}")

    if input_path.suffix.lower() not in SUPPORTED_INPUT_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported input type: {input_path.suffix}. Supported: {sorted(SUPPORTED_INPUT_EXTENSIONS)}",
        )

    output_path = _build_output_path(input_path, req.output_path, req.output_suffix)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    converter = PLTtoPDFConverter(scale=req.scale, overlap_mm=req.overlap_mm)
    converter.convert(input_path, output_path, page_size=req.page_size)

    return SplitResponse(
        ok=True,
        output_path=str(output_path),
        input_type=input_path.suffix.lower().replace('.', ''),
        page_size=req.page_size,
        overlap_mm=req.overlap_mm,
    )


@app.get("/", response_class=HTMLResponse)
def web_home():
    return """
    <html>
    <head><title>PDF Modifier</title></head>
    <body style=\"font-family:Arial;max-width:680px;margin:24px auto;\">
            <h2>PDF Modifier Web Split</h2>
      <form action=\"/web/split\" method=\"post\" enctype=\"multipart/form-data\">
                <p><label>File (PDF/PLT/DXF/SVG/images): <input type=\"file\" name=\"file\" required></label></p>
        <p><label>Page Size: <input type=\"text\" name=\"page_size\" value=\"A4_MULTI\"></label></p>
        <p><label>Overlap (mm): <input type=\"number\" step=\"0.1\" min=\"0\" name=\"overlap_mm\" value=\"0\"></label></p>
        <p><label>Scale (PLT only): <input type=\"number\" step=\"0.1\" min=\"0.1\" name=\"scale\" value=\"1.0\"></label></p>
        <p><button type=\"submit\">Split</button></p>
      </form>
      <p>Agent endpoint: POST /agent/split (OpenAPI at /docs)</p>
    </body>
    </html>
    """


@app.post("/web/split")
async def web_split(
    file: UploadFile = File(...),
    page_size: str = Form("A4_MULTI"),
    overlap_mm: float = Form(0.0),
    scale: float = Form(1.0),
):
    suffix = Path(file.filename).suffix.lower()
    if suffix not in SUPPORTED_INPUT_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported input type: {suffix}. Supported: {sorted(SUPPORTED_INPUT_EXTENSIONS)}",
        )

    request_id = uuid4().hex
    temp_dir = Path(gettempdir()) / f"pdf_modifier_{request_id}"
    temp_dir.mkdir(parents=True, exist_ok=True)

    input_path = temp_dir / file.filename
    output_path = temp_dir / f"{Path(file.filename).stem}_split.pdf"

    with open(input_path, "wb") as f:
        f.write(await file.read())

    converter = PLTtoPDFConverter(scale=scale, overlap_mm=max(0.0, overlap_mm))
    converter.convert(input_path, output_path, page_size=page_size)

    return FileResponse(
        str(output_path),
        media_type="application/pdf",
        filename=output_path.name,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("agent_api:app", host="0.0.0.0", port=8000, reload=False)
