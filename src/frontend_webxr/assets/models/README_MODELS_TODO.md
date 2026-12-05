# 3D Models Directory — Pancha Rathas WebXR Assets

## Current Asset Audit
- **Served to WebXR & Demo Mode (`get_available_class_models()` in `app/routers/site.py`):**
  - [`draupadi_ratha.glb`](draupadi_ratha.glb) (`1,448` triangles, `12,084` bytes, Draco glTF 2.0) — built with [`tools/blender/build_draupadi.py`](../../../tools/blender/build_draupadi.py)
  - [`elephant.glb`](elephant.glb) (`9,768` triangles, `63,532` bytes, Draco glTF 2.0) — built with [`tools/blender/build_elephant.py`](../../../tools/blender/build_elephant.py)
  - [`bhima_ratha.glb`](bhima_ratha.glb) (`6,620` triangles, `37,320` bytes, Draco glTF 2.0) — built with [`tools/blender/build_bhima.py`](../../../tools/blender/build_bhima.py)
  - [`dharmaraja_ratha.glb`](dharmaraja_ratha.glb) (`8,764` triangles, `52,148` bytes, Draco glTF 2.0) — built with [`tools/blender/build_dharmaraja.py`](../../../tools/blender/build_dharmaraja.py)
- **Retired / Unused Placeholder Meshes Retained on Disk (Never Served to WebXR UI or Demo Mode):**
  - `Grand_Solstice_Sun_Temple.glb` (`92,520` bytes): **Permanently hidden in WebXR UI and Demo Mode** (`VALID_CLASS_MODEL_IDS` strictly enumerates the 4 vision card classes above).
  - `Celestial_Airavata_Sculpture.glb` (`70,472` bytes): Legacy unused mesh (no card class maps to it).
  - `Solstitial_Lotus_Gnomon.glb` (`39,324` bytes): Legacy unused mesh (no card class maps to it).

Zero `CC BY-NC` assets are permitted or stored here.

## UI Contract
`GET /api/site/overview` (`available_class_models`) detects only `draupadi_ratha.glb`, `elephant.glb`, `bhima_ratha.glb`, and `dharmaraja_ratha.glb`, displaying `"Model by Team Lunar Aurora - stylised"` / `"Not a survey-accurate reconstruction."` Stops without a vision card / `.glb` file (`Arjuna Ratha`, `Nakula Sahadeva Ratha`) display their verified Wikipedia/UNESCO facts panel instead.
