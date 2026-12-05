# WebXR 3D Monument Model Specification (`src/frontend_webxr/assets/models/`)

**Lunar Aurora** serves compact Draco-compressed stylised `.glb` reconstructions authored in Blender 5.2 (`tools/blender/`) independently for both the **5 Pancha Rathas tour stops** (`available_stop_models`) and the **4 vision card classes** (`available_class_models`), automatically displaying sourced facts panels if any `.glb` is missing or fails to load. Legacy `Grand_Solstice_Sun_Temple.glb` and unrelated placeholder meshes remain permanently hidden across every UI path.

---

## 1. Active Model Mapping (`<slug>.glb` / `<class_id>.glb`)

Only these verified files inside `src/frontend_webxr/assets/models/` are enumerated by `GET /api/site/overview`:

| Target Filename | Triangles | GLB Size | Stop Mapping (`available_stop_models`) | Vision Card Mapping (`available_class_models`) |
| :--- | :---: | :---: | :--- | :--- |
| `src/frontend_webxr/assets/models/draupadi_ratha.glb` | `1,448` | `11,748` B (`11.5 KB`) | Stop 1 (`draupadi_ratha`) | Card 1 (`draupadi_ratha`) |
| `src/frontend_webxr/assets/models/arjuna_ratha.glb` | `5,504` | `31,700` B (`31.0 KB`) | Stop 2 (`arjuna_ratha`) | — *(no vision card)* |
| `src/frontend_webxr/assets/models/elephant.glb` | `9,768` | `63,532` B (`62.0 KB`) | Stop 3 (`nakula_sahadeva_ratha` — depicts the adjacent monolithic elephant per Wikipedia placement) | Card 2 (`elephant`) |
| `src/frontend_webxr/assets/models/bhima_ratha.glb` | `6,620` | `37,320` B (`36.4 KB`) | Stop 4 (`bhima_ratha`) | Card 3 (`bhima_ratha`) |
| `src/frontend_webxr/assets/models/dharmaraja_ratha.glb` | `8,764` | `52,148` B (`50.9 KB`) | Stop 5 (`dharmaraja_ratha`) | Card 4 (`dharmaraja_ratha`) |

- Binary FBX 7400 exports for all 5 modeled subjects reside in [`tools/blender/exports_unity/`](../tools/blender/exports_unity/).
- Legacy files (`Grand_Solstice_Sun_Temple.glb`, `Celestial_Airavata_Sculpture.glb`, `Solstitial_Lotus_Gnomon.glb`) are excluded by `VALID_CLASS_MODEL_IDS` / `VALID_STOP_MODEL_FILES` and never served to WebXR or Demo Mode.

---

## 2. Geometry, Size & Coordinate Rules

| Constraint | Target Requirement |
| :--- | :--- |
| **Format** | Binary **glTF 2.0 (`.glb`)** |
| **Max Polygon Budget** | **`< 15,000` triangles** per `<class_id>.glb` (all 5 current builds range `1,448–9,768` tris) |
| **Max File Size** | **`< 1.5 MB` (Draco-compressed)** (all 5 current builds range `11.5–62.0 KB`) |
| **Compression Support** | [`src/frontend_webxr/js/arScene.js`](../src/frontend_webxr/js/arScene.js) bundles local Three.js r128 `GLTFLoader.js` + `DRACOLoader.js` (`vendor/three/draco/`) completely offline |
| **Units & Origin** | **`1 unit = 1 meter`**; centered horizontally on `(0, 0)` with resting ground `Y >= 0`; `arScene.js` auto-scales viewport presentation to `0.85 m` |
| **Orientation** | **glTF right-handed Y-up** (`+Y` up, `+Z` front facade) |
| **Dimensions Disclosure** | Footprints follow OSM building centroids/ways and outer heights follow Wikipedia where documented; intermediate ratios and Elephant dimensions are explicitly labeled **`APPROXIMATE`** in [`docs/oss_attribution.md`](oss_attribution.md) |
| **Licensing** | Original Team Lunar Aurora procedural Blender scripts (MIT); reference Wikimedia photos CC BY-SA 3.0/4.0 listed in [`docs/oss_attribution.md`](oss_attribution.md); **zero `CC BY-NC` assets** |

---

## 3. Runtime Loader Contract

1. `GET /api/site/overview` checks disk existence for both `VALID_CLASS_MODEL_IDS` and `VALID_STOP_MODEL_FILES`, returning `available_class_models` (4 card classes) and `available_stop_models` (all 5 stops).
2. When a visitor taps **`Photo + Facts`** at any stop (`1..5`), `tourManager.resolveStopModelUrl(stopSlug)` resolves the stop's model (independent of vision card classes — Stop 2 loads `arjuna_ratha.glb`; Stop 3 loads `elephant.glb` with honest Wikipedia elephant-placement wording). When scanning a card via **`SCAN RELIC`**, `tourManager.resolveClassModelUrl(classId)` resolves the matched card model:
   - **If `<file>.glb` exists:** `arScene.showRelicModel()` decodes via Draco and displays mandatory header **`"Model by Team Lunar Aurora - stylised"`** and subnote **`"Not a survey-accurate reconstruction."`** plus the Wireframe/Solid slider.
   - **If a file is missing or fails to parse:** WebXR displays the **Photo + Facts** panel cleanly without generating fake geometry.

---

## 4. Reproducible Build & Chrome Verification

1. Regenerate any monument procedurally with Blender 5.2 LTS (`tools/blender/build_*.py`). Example:
   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python tools/blender/build_bhima.py -- --output src/frontend_webxr/assets/models/bhima_ratha.glb --fbx-output tools/blender/exports_unity/bhima_ratha.fbx
   ```
2. Start the backend (`cd src/backend; python start_servers.py`) and verify `GET /api/site/overview` lists both `available_class_models` and all 5 stops in `available_stop_models`.
3. Open `http://localhost:8000/app/?demo=1` in Chrome, select each of Stops `1–5` (`1 Draupadi` through `5 Dharmaraja`), and tap **`Photo + Facts`**, confirming all 5 models load via `DRACOLoader` with zero console/HTTP `404` errors and visible **`"Model by Team Lunar Aurora - stylised"`** / **`"Not a survey-accurate reconstruction."`** labels.
