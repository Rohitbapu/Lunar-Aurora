# 3D Models Directory — Pancha Rathas WebXR Assets

## Current Asset Audit
- **Served to WebXR (`available_stop_models` for Stops `1–5` & `available_class_models` for the 4 Vision Classes):**
  - [`draupadi_ratha.glb`](draupadi_ratha.glb) (`1,448` triangles, `11,748` bytes, Draco glTF 2.0) — built with [`tools/blender/build_draupadi.py`](../../../tools/blender/build_draupadi.py) (`Stop 1` & card class `draupadi_ratha`)
  - [`arjuna_ratha.glb`](arjuna_ratha.glb) (`5,504` triangles, `31,700` bytes, Draco glTF 2.0) — built with [`tools/blender/build_arjuna.py`](../../../tools/blender/build_arjuna.py) (`Stop 2` stop-level model only; no vision card)
  - [`elephant.glb`](elephant.glb) (`9,768` triangles, `63,532` bytes, Draco glTF 2.0) — built with [`tools/blender/build_elephant.py`](../../../tools/blender/build_elephant.py) (`Stop 3` adjacent stone elephant placement per Wikipedia & card class `elephant`)
  - [`bhima_ratha.glb`](bhima_ratha.glb) (`6,620` triangles, `37,320` bytes, Draco glTF 2.0) — built with [`tools/blender/build_bhima.py`](../../../tools/blender/build_bhima.py) (`Stop 4` & card class `bhima_ratha`)
  - [`dharmaraja_ratha.glb`](dharmaraja_ratha.glb) (`8,764` triangles, `52,148` bytes, Draco glTF 2.0) — built with [`tools/blender/build_dharmaraja.py`](../../../tools/blender/build_dharmaraja.py) (`Stop 5` & card class `dharmaraja_ratha`)
- **Retired / Unused Placeholder Meshes Retained on Disk (Never Served to WebXR UI or Demo Mode):**
  - `Grand_Solstice_Sun_Temple.glb` (`92,520` bytes): **Permanently hidden in WebXR UI and Demo Mode** (`VALID_CLASS_MODEL_IDS` and `VALID_STOP_MODEL_FILES` exclude it).
  - `Celestial_Airavata_Sculpture.glb` (`70,472` bytes): Legacy unused mesh (no stop or card maps to it).
  - `Solstitial_Lotus_Gnomon.glb` (`39,324` bytes): Legacy unused mesh (no stop or card maps to it).

Zero `CC BY-NC` assets are permitted or stored here.

## UI Contract
`GET /api/site/overview` exposes `available_class_models` (4 card classes) and `available_stop_models` (all 5 compound stops, independent of vision classes), displaying `"Model by Team Lunar Aurora - stylised"` / `"Not a survey-accurate reconstruction."`; missing/corrupt files fall back cleanly to Wikimedia/Wikipedia facts panels.
