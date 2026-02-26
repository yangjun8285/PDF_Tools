# PDF Modifier

Modular PDF/PLT/DXF/SVG/image to tiled PDF converter with CLI, GUI, and agent API.

## Module map

- `hpgl_parser.py`  
  Parses HPGL commands (`PU`, `PD`) and computes drawing bounds.

- `pdf_split.py`  
  Core conversion engine (`PLTtoPDFConverter`) and split orchestration.

- `graphic_format_converters.py`  
  Unified non-PDF conversion path (`PLT`, `DXF`, `SVG`, image formats, `AI/EPS` best effort, `DWG` hook).

- `input_formats.py`  
  Central list of supported input extensions.

- `tiling_engine.py`  
  Tiling/page-size resolution and overlap math helpers.

- `pdf_overlay_guides.py`  
  Glue-guideline and page index overlay rendering.

- `cli.py`  
  Command-line entrypoint.

- `plt_to_pdf_converter.py`  
  Backward-compatible wrapper (legacy imports + CLI execution).

- `plt_to_pdf_gui.py`  
  Main GUI controller.

- `gui_layout.py`  
  GUI layout/widget construction.

- `gui_file_actions.py`  
  File-list helpers (add/remove/deduplicate, folder scan).

- `gui_worker.py`  
  Background batch conversion workflow used by GUI.

- `launch_plt_converter.bat`  
  Windows launcher for GUI.

- `agent_api.py`  
  FastAPI service callable by AI agents and usable as a simple web app.

- `launch_agent_api.bat`  
  Windows launcher for the agent API.

- `requirements-agent.txt`  
  Dependencies for API/web deployment.
## CLI usage

From workspace root:

```bat
D:\AI_PointCloud\.venv\Scripts\python.exe D:\AI_PointCloud\PDF_modifier\cli.py input.plt -p LETTER_MULTI
```

Arguments:

- `input_file` (required)
- `-o, --output` output PDF path
- `-s, --scale` scale factor (default `1.0`)
- `-p, --page-size` one of `auto, A0, A1, A2, A3, A4, LETTER, LETTER_MULTI` and `A0_MULTI..A4_MULTI`

Notes:
- `DWG` supports auto-conversion when an external converter is configured.
- Set environment variable `PDF_MODIFIER_DWG_TO_DXF_CMD` with `{input}` and `{output}` placeholders.
- Example (PowerShell):

```powershell
$env:PDF_MODIFIER_DWG_TO_DXF_CMD = 'C:\Tools\dwg2dxf.exe "{input}" "{output}"'
```

- If `dwg2dxf` is available on `PATH`, it will be used automatically.
- `AI/EPS` support depends on Pillow backend availability and file internals.

## Agent API (AI-callable)

Install dependencies:

```bat
D:\AI_PointCloud\.venv\Scripts\python.exe -m pip install -r D:\AI_PointCloud\PDF_modifier\requirements-agent.txt
```

Run service:

```bat
D:\AI_PointCloud\PDF_modifier\launch_agent_api.bat
```

OpenAPI docs (for agents/tools):

- `http://localhost:8000/docs`

Main endpoints:

- `GET /health`
- `POST /agent/split` (JSON input for agent workflows)
- `POST /web/split` (file upload endpoint)

Example agent-call JSON (`POST /agent/split`):

```json
{
  "input_path": "D:\\BF-202506231555_0_12204626.pdf",
  "page_size": "A4_MULTI",
  "overlap_mm": 5,
  "output_suffix": "_agent"
}
```

## GUI usage

Run:

```bat
D:\AI_PointCloud\PDF_modifier\launch_plt_converter.bat
```

In GUI, set **Page Size** to `LETTER_MULTI` to split oversized drawings into multiple letter pages.

## Publish options

### Website publish (recommended now)

1. Deploy `agent_api.py` to a Python host (Render, Railway, Azure App Service, Fly.io).
2. Install dependencies from `requirements-agent.txt`.
3. Set start command to:

```bash
python PDF_modifier/agent_api.py
```

4. Use `/docs` for AI-agent integration and `/` for basic web upload UI.

### Apple App Store (next step path)

App Store deployment requires creating a native iOS wrapper (Swift/SwiftUI) that calls this API,
then signing and submitting via Xcode + App Store Connect. This cannot be completed from this
workspace alone because it requires your Apple Developer account, certificates, and review submission.
