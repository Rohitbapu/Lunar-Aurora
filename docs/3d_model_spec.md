# WebXR 3D Monument Model Specification (`src/frontend_webxr/assets/models/`)

**Lunar Aurora** serves compact Draco-compressed stylised `.glb` reconstructions authored in Blender 5.2 (`tools/blender/`) for the **4 vision card classes** at Pancha Rathas, and automatically displays sourced Wikipedia/UNESCO facts panels whenever a stop or class has no WebXR `.glb`. Legacy `Grand_Solstice_Sun_Temple.glb` and unrelated placeholder meshes are permanently hidden in WebXR UI and Demo Mode.

---

## 1. Active Model Naming (`<class_id>.glb`)

Only these exact filenames inside `src/frontend_webxr/assets/models/` are enumerated by `GET /api/site/overview` (`VALID_CLASS_MODEL_IDS` in `app/routers/site.py`):

| Class ID | Phone WebXR Path | Triangles | GLB Size | Associated Card / Context |
| :--- | :--- | :---: | :---: | :--- |
| `draupadi_ratha` | `src/frontend_webxr/assets/models/draupadi_ratha.glb` | `1,448` | `12,084` B (`11.8 KB`) | `DR-01..03H` / Stop 1 (`Draupadi Ratha`) |
| `elephant` | `src/frontend_webxr/assets/models/elephant.glb` | `9,768` | `63,532` B (`62.0 KB`) | `EL-01..03H` / Monolithic Elephant beside Stop 3 |
| `bhima_ratha` | `src/frontend_webxr/assets/models/bhima_ratha.glb` | `6,620` | `37,320` B (`36.4 KB`) | `BH-01..03H` / Stop 4 (`Bhima Ratha`) |
| `dharmaraja_ratha` | `src/frontend_webxr/assets/models/dharmaraja_ratha.glb` | `8,764` | `52,148` B (`50.9 KB`) | `DH-01..03H` / Stop 5 (`Dharmaraja Ratha`) |

Non-vision kiosk exports reside outside WebXR `assets/models/`:
- [`tools/blender/exports/arjuna_ratha.glb`](../tools/blender/exports/arjuna_ratha.glb) (`5,504` tris, `31,700` B) —Stop 2 (`Arjuna Ratha`) has no vision card so WebXR displays Facts Only while Unity FBX [`arjuna_ratha.fbx`](../tools/blender/exports_unity/arjuna_ratha.fbx) serves desktop inspection.
- Binary FBX 7400 exports for all 5 modeled subjects sit in [`tools/blender/exports_unity/`](../tools/blender/exports_unity/).
- Legacy files (`Grand_Solstice_Sun_Temple.glb`, `Celestial_Airavata_Sculpture.glb`, `Solstitial_Lotus_Gnomon.glb`) remain excluded by `VALID_CLASS_MODEL_IDS` and are never served to WebXR or Demo Mode.

---

## 2. Geometry, Size & Coordinate Rules

| Constraint | Target Requirement |
| :--- | :--- |
| **Format** | Binary **glTF 2.0 (`.glb`)** |
| **Max Polygon Budget** | **`< 15,000` triangles** per `<class_id>.glb` (all 5 current builds range `1,448–9,768` tris) |
| **Max File Size** | **`< 1.5 MB` (Draco-compressed)** (all 5 current builds range `12.1–63.5 KB`) |
| **Compression Support** | [`src/frontend_webxr/js/arScene.js`](../src/frontend_webxr/js/arScene.js) bundles local Three.js r128 `GLTFLoader.js` + `DRACOLoader.js` (`vendor/three/draco/`) completely offline |
| **Units & Origin** | **`1 unit = 1 meter`**; centered horizontally on `(0, 0)` with resting ground `Y >= 0`; `arScene.js` auto-scales viewport presentation to `0.85 m` |
| **Orientation** | **glTF right-handed Y-up** (`+Y` up, `+Z` front facade) |
| **Dimensions Disclosure** | Footprints follow OSM building centroids/ways and outer heights follow Wikipedia where documented; intermediate ratios and Elephant dimensions are explicitly labeled **`APPROXIMATE`** in [`docs/oss_attribution.md`](oss_attribution.md) |
| **Licensing** | Original Team Lunar Aurora procedural Blender scripts (MIT); reference Wikimedia photos CC BY-SA 3.0/4.0 listed in [`docs/oss_attribution.md`](oss_attribution.md); **zero `CC BY-NC` assets** |

---

## 3. Runtime Loader Contract

1. `GET /api/site/overview` checks disk existence for each `VALID_CLASS_MODEL_IDS` `.glb` and returns `available_class_models`.
2. When a visitor taps **`Photo + Facts`** (in Demo Mode or Inspect) or scans a recognized card class via **`SCAN RELIC`**, `tourManager.resolveClassModelUrl(classId)` checks `available_class_models[classId]`:
   - **If `<class_id>.glb` exists:** `arScene.showRelicModel()` decodes via Draco and displays mandatory header **`"Model by Team Lunar Aurora - stylised"`** and subnote **`"Not a survey-accurate reconstruction."`** plus the Wireframe/Solid slider.
   - **If `<class_id>.glb` does not exist** (e.g., `Arjuna Ratha` or `Nakula Sahadeva Ratha` stop view, or missing/corrupt file fallback): WebXR displays the **Photo + Facts** panel cleanly without generating fake geometry.

---

## 4. Reproducible Build & Chrome Verification

1. Regenerate any monument procedurally with Blender 5.2 LTS (`tools/blender/build_*.py`). Example:
   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python tools/blender/build_bhima.py -- --output src/frontend_webxr/assets/models/bhima_ratha.glb --fbx-output tools/blender/exports_unity/bhima_ratha.fbx
   ```
2. Start the backend (`cd src/backend; python start_servers.py`) and verify `GET /api/site/overview` lists `draupadi_ratha`, `elephant`, `bhima_ratha`, and `dharmaraja_ratha`.
3. Open `http://localhost:8000/app/?demo=1` in Chrome, test each of the 4 models (Stops 1, 4, 5 + **`Elephant Card`**) and Stop 2 (`Arjuna Ratha` Facts Only), confirming zero console/HTTP `404` errors and visible **`"Model by Team Lunar Aurora - stylised"`** / **`"Not a survey-accurate reconstruction."`** labels.
