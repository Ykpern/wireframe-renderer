# 3D Wireframe Renderer

[![Tests](https://github.com/Ykpern/wireframe-renderer/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/wireframe-renderer/actions/workflows/tests.yml)

A wireframe model demonstrates how 3D positions become 2D coordinates. This repository renders cube geometry and separately measures the emitted perspective projection.

## How it works

The projection renderer rotates geometry and maps vertices to a visual frame, with cube edges highlighted. The independent camera model rotates eight vertices, shifts depth, clips points behind a near threshold and calculates bounds from perspective-divided x/y coordinates.

### Perspective-depth projection

The independent camera transform rotates the cube vertices, excludes points behind its near-depth limit and computes visible projected bounds.

```mermaid
flowchart TD
    A["Eight cube vertices and angle"] --> P["Select next vertex"]
    P --> B["Rotate x and z coordinates"]
    B --> C["Translate camera depth"]
    C --> D{"Depth above near plane?"}
    D -->|No| E["Exclude clipped vertex"]
    D -->|Yes| F["Perspective divide x and y by depth"]
    F --> G["Keep projected point"]
    E --> H{"Vertices remain?"}
    G --> H
    H -->|Yes| P
    H -->|No| I["Calculate visible count"]
    H -->|No| J["Calculate 2D projected bounds"]
    I --> K["Per-angle frame diagnostics"]
    J --> K
```

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/wireframe-renderer.git
cd wireframe-renderer
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

## Input and sample results

`angles` lists rotation values in radians.

| Field | Shape in the fixture |
| --- | --- |
| `angles` | array (3 items; integer/number) |

The shipped input in `examples/scenario.json` is reproduced below.

```json
{
  "angles": [
    0,
    0.5,
    1
  ]
}
```

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `all_edges` | Whether expected core edges are present | `true` |
| `engineering_analysis.frames` | Visible vertex counts and projected bounds | 3 items (see full report) |

The `engineering_analysis` section comes from `camera_projection.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Change angles to compare front-facing and rotated perspective bounds.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`projection_renderer.py`](projection_renderer.py) | Project and render cube edges. |
| [`render_report.py`](render_report.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`camera_projection.py`](camera_projection.py) | Compute perspective bounds. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

The scenario and `camera_projection.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_camera_projection.py`](test_camera_projection.py) pins the following sample expectations (excerpt):

```python
self.assertTrue(all((x['visible_vertices'] == 8 for x in report['frames'])))
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_projection_renderer.py
python test_render_report.py
python test_server.py
python test_camera_projection.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

No polygon shading, rasterizer, depth buffer or general 3D model import is implemented.
