# 3D Wireframe Renderer

A wireframe model demonstrates how 3D positions become 2D coordinates. This repository renders cube geometry and separately measures the emitted perspective projection.

[![Tests](https://github.com/Ykpern/wireframe-renderer/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/wireframe-renderer/actions/workflows/tests.yml)

## Transform before perspective division

The projection renderer rotates geometry and maps vertices to a visual frame, with cube edges highlighted. The independent camera model rotates eight vertices, shifts depth, clips points behind a near threshold and calculates bounds from perspective-divided x/y coordinates.

Rotate vertices in model space, shift depth into the camera view and check the near threshold before projection. Projection bounds can be tested numerically without pixel-comparison screenshots.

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

### Source paths

| Module | Responsibility | Code entry points |
| --- | --- | --- |
| [`projection_renderer.py`](projection_renderer.py) | Project and render cube edges | `project`, `render` |
| [`render_report.py`](render_report.py) | Frame and visibility inventory (scenario orchestration) | `base_run`, `run` |
| [`camera_projection.py`](camera_projection.py) | Compute perspective bounds | `camera`, `analyze` |

## Rotate the cube through three angles

The supplied angles are zero, 0.5 and one radian. All geometry edges are represented; the camera analysis records visible vertices and projected bounds per frame, including eight visible vertices at angle zero.

`angles` lists rotation values in radians.

Input from [`examples/scenario.json`](examples/scenario.json):

```json
{
  "angles": [
    0,
    0.5,
    1
  ]
}
```

| Measurement | Result | Report field |
| --- | --- | --- |
| Whether expected core edges are present | `true` | `all_edges` |
| Visible vertex counts and projected bounds | 3 items (see full report) | `engineering_analysis.frames` |

## Reproduce the simulation

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/wireframe-renderer.git
cd wireframe-renderer
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## Explore a different input

Change angles to compare front-facing and rotated perspective bounds.

## Model assumptions and limits

No polygon shading, rasterizer, depth buffer or general 3D model import is implemented.

## Algorithm verification

[`test_camera_projection.py`](test_camera_projection.py) checks the sample invariants, including:

```python
self.assertTrue(all((x['visible_vertices'] == 8 for x in report['frames'])))
```

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_projection_renderer.py
python test_render_report.py
python test_server.py
python test_camera_projection.py
python test_client.py
python test_batch_runner.py
```

<details>
<summary>Interactive replay — optional local interfaces</summary>

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

</details>
