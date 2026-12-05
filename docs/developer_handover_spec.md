# Technical Requirements Specification: Further Development & Handover

**Project:** Lunar Aurora — Pancha Rathas Single-Site WebXR & Tabletop Kiosk Guide  
**Site Scope:** Pancha Rathas Monolithic Complex, Mahabalipuram (`12.6089511° N, 80.1895901° E`; UNESCO 1984)  
**Workflow Model:** Two independent development tracks working locally from a GitHub clone, handing back verified artifacts, device measurements, test logs, and clean Git branches/PRs for final integration.

---

## 1. Developer Environment Baseline (Local Setup via GitHub)

Before starting either track, clone the repository and verify the baseline runtime passes locally:

```powershell
# 1. Clone repository & enter backend directory
git clone <REPOSITORY_URL>
cd src/backend

# 2. Runtime Python environment (Python 3.11+)
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# 3. Initialize single-site database, LAN TLS certs & verify backend tests
python generate_ssl_certs.py --ip <HOST_LAN_IP>
python init_db.py          # Seeds 5 Pancha Rathas stops, 4 edges, 4 cards, 4 quests
python test_suite.py       # Expected: 10/10 (tests 1-9 + 7b) passing
python benchmark_kpis.py   # Baseline CPU benchmarks
python start_servers.py    # HTTP :8000, Self-signed HTTPS :8443
```

- **ML Training Environment (Track A only):** Install `src/backend/requirements-train.txt` in a **separate** virtual environment (`tensorflow`, `tensorflowjs`, `opencv-python-headless`, `scikit-learn`, `matplotlib`, `pillow`). *Windows GPU note: Recent TensorFlow versions do not support native Windows GPU; train on CPU on Windows (the dataset is compact) or inside WSL2.*
- **Kiosk Engine (Track B only):** Requires a licensed **Unity `6000.6.9f1`** installation (`src/kiosk_unity/ProjectSettings/ProjectVersion.txt`).

---

## 2. Single-Site Canonical Data Reference & Workstream Split

### Canonical Stop Sequence (5 Stops)
1. `Draupadi Ratha` (`way/576022681`, Stop 1, card `draupadi_ratha`)
2. `Arjuna Ratha` (`way/576022684`, Stop 2, Facts Only / no card)
3. `Nakula Sahadeva Ratha` (`way/576022679`, Stop 3, Facts Only / adjacent card `elephant`)
4. `Bhima Ratha` (`way/576022690`, Stop 4, card `bhima_ratha`)
5. `Dharmaraja Ratha` (`way/576022688`, Stop 5, card `dharmaraja_ratha`)

### Canonical 5-Class Vision Schema (`0..4` Exact Order)
Enforced identically across `carving_signatures.json`, `model_classes.json`, and `train_classifier.py`:
- `0`: `background`
- `1`: `draupadi_ratha`
- `2`: `elephant`
- `3`: `bhima_ratha`
- `4`: `dharmaraja_ratha`

### 2-Developer Track Split

| Track | Scope & Subsystems | Primary Repo Areas |
| :--- | :--- | :--- |
| **Developer Track A** | Printed A4 Card Shooting, Classifier Training, Multilingual EN/TA/HI QA, PDF Journal Check, Mobile HTTPS KPIs, 120 m Site Check, NOAA Cross-Check & Groq Benchmark | `docs/carving_cards/`, `tools/extract_frames.py`, `src/backend/`, `src/frontend_webxr/js/`, `docs/device_test_checklist.md` |
| **Developer Track B** | Refinement/Inspection of `<class_id>.glb` & `.fbx` Models, Draco Client Verification, Licensed Unity `6000.6.9f1` EXE Build, Sony SRDisplay Plugin Binding & `unity_frame_time_ms` | `tools/blender/`, `src/frontend_webxr/assets/models/`, `src/kiosk_unity/`, `docs/3d_model_spec.md`, `docs/sony_srd_integration_todo.md` |

---

## 3. Track A — ML Vision, Backend Pipelines & Mobile Field Requirements

### 3.1 Card Printing, Video Shoot & 5-Class Classifier Training
`src/frontend_webxr/assets/vision_model/model.json` is currently absent, so `visionEngine.js` displays `"Vision model not installed"`. No synthetic training images or cropped web photos are permitted.

**Required Execution:**
1. Print `docs/carving_cards/print_carving_cards.html` (4 A4 matte pages, double-sided at 250+ GSM):
   - Front faces display full monument photographs with a small external code strip (`DR-01`, `DR-02`, `DR-03H`, `EL-01..03H`, `BH-01..03H`, `DH-01..03H`).
   - Back faces display title, author, license, URL, and `CC BY-SA` notice.
   - Physically isolate the **`H` held-out cards** (`__heldout`) from the `train` cards (`__train_1`, `__train_2`).
2. Record **`25` real smartphone `.mp4` videos (`20–30 s` each)** — `4` training sessions filming ONLY `train_1` + `train_2`, plus `1` held-out session filmed on a separate day & lighting using ONLY the `H` card:
   - `background__session_01..04.mp4` and `background__heldout.mp4` *(must cover blank uncoated cardstock sheets, printed attribution **backs**, tables, hands, walls, and stone surfaces)*
   - `draupadi_ratha__session_01..04.mp4` and `draupadi_ratha__heldout.mp4`
   - `elephant__session_01..04.mp4` and `elephant__heldout.mp4`
   - `bhima_ratha__session_01..04.mp4` and `bhima_ratha__heldout.mp4`
   - `dharmaraja_ratha__session_01..04.mp4` and `dharmaraja_ratha__heldout.mp4`
3. Extract frames every `0.25 s` and train on Windows CPU or WSL2 (`docs/training_guide.md`):
   ```powershell
   python tools/extract_frames.py <PATH_TO_MP4_DIR> --out-dir data/cards --interval 0.25
   cd src/backend
   python train_classifier.py --data-dir ../../data/cards --epochs 12 --batch-size 16
   ```

**Acceptance Criteria:**
- `src/frontend_webxr/assets/vision_model/model.json`, `.bin` shards (`< 4.0 MB` total), and `model_classes.json` match the `0..4` class order without error.
- `train_classifier.py` reports and writes TWO separate held-out metrics in `docs/screenshots/vision_metrics.json`:
  - **(a) `heldout_session_metrics`:** Held-out SESSION accuracy on train cards (`__train_1`/`__train_2`) under different lighting (`<= 3.0 pp` TF.js export parity).
  - **(b) `heldout_card_metrics`:** Held-out CARD accuracy on the unseen `H` heldout card photos (tests generalisation to a photo of the same structure the model never saw; `<= 3.0 pp` TF.js export parity).
- Evaluation matrices (`docs/screenshots/vision_confusion_matrix.png`, `vision_confusion_matrix_heldout_card.png`) show clean separation above `0.82` with zero false-positives on card backs or blank cardstock in `visionEngine.js`.

---

### 3.2 Language Pipelines (`TA` / `HI`), Offline Fallback, PDF Inspection & Groq Benchmark
**Required Execution:**
1. **Tamil (`TA`) & Hindi (`HI`) End-to-End Check:**
   - Generate tickets on `/ticket` for `ta` and `hi`; verify URL-encoded links (`?lang=ta`, `?lang=hi`), localized audio playback from `src/backend/static/audio_cache/*.mp3` (`45` clips), and `#yt-subtitle-box` script rendering.
   - Ask sample Pancha Rathas questions via `/app/` Chat (`ASK`).
2. **Offline Failover Test:**
   - Disconnect external internet / omit `GROQ_API_KEY`; confirm live LLM/TTS synthesis trips cleanly within the `2.5 s` timeout into `OFFLINE_QA_BANK` and cached MP3 fallback without UI hangs or invented facts.
3. **PDF Travel Journal Visual Audit:**
   - Export a completed 5-stop session journal (`POST /api/tour/{session_id}/journal`) containing EN/TA/HI text and watermarked snapshots; open the PDF and verify zero clipped text, broken glyphs, or stale non-Pancha-Rathas headings.
4. **Live Groq Latency Benchmark:**
   - Provide a temporary `GROQ_API_KEY` environment variable locally (never commit `.env` or keys) and run `python src/backend/benchmark_kpis.py` so real `Groq + Edge-TTS` latency replaces `"NOT MEASURED - no API key"`.

**Acceptance Criteria:**
- `/ticket`, `/app/` chat, subtitles, and pre-cached MP3s work reliably for `EN`, `TA`, and `HI`.
- Offline test demonstrates seamless `2.5 s` fallback with zero uncaught errors.
- Exported `.pdf` journal opens cleanly with readable single-site headers and properly aligned photo captions.
- Timestamped `src/backend/benchmark_results_*.json` contains measured `Online AI latency` metrics without exposing any API key.

---

### 3.3 Phone HTTPS Sensors, Optional 120 m Site Geofence Calibration & NOAA Cross-Check
Per-stop `arrival_radius_m` values were intentionally retired because the five monoliths stand metres apart inside one open fence; progression uses **`I'M HERE`**, **`NEXT`**, SVG tap, and card scan. Only one optional compound-centroid geofence (`120.0 m` around `12.6089511° N, 80.1895901° E`, `way/103082949`) remains (`NOT FIELD-TESTED`).

**Required Execution:**
1. Over LAN HTTPS (`https://<HOST_LAN_IP>:8443`), test two physical Android Chrome devices (`docs/device_test_checklist.md`):
   - Confirm full usability across Stops `1–5` with **browser location permission denied**.
   - Measure `qr_to_ar_launch_ms`, `mobile_fps`, `vision_on_device_ms`, `DeviceOrientationEvent` binaural WebAudio panning, `3D GUIDE`, and `SUN` compound map controls.
2. **Site-Level 120 m Compound Geofence Calibration:**
   - Inside the Pancha Rathas enclosure and outside (`> 150 m` past the northern gate), test whether GPS triggers `"You appear to be at the Pancha Rathas (NOT FIELD-TESTED)"` reliably; recommend any compound centroid radius adjustment if GPS drift causes false misses/triggers outside.
3. **Independent NOAA Cross-Check:**
   - Compare backend `routing_service.py` outputs for `2027-01-11` (`09:00`, `12:00`, `16:00 IST`) at `12.6089511° N, 80.1895901° E` against the NOAA Solar Calculator (`https://gml.noaa.gov/grad/solcalc/`).

**Acceptance Criteria:**
- `docs/device_test_checklist.md` filled with real Android measurements (zero pre-filled estimates).
- App completes full 5-stop session smoothly even with GPS denied.
- Inside/outside 120 m site check observations and calibrated recommendation logged in `docs/device_test_checklist.md`.
- NOAA solar elevation/azimuth difference vs NOAA web calculator verified and documented.

---

## 4. Track B — 3D Monument Assets, Draco Tests & Sony ELF-SR1 Unity Integration

### 4.1 3D Monument `.glb` & `.fbx` Assets (`docs/3d_model_spec.md`)
All 5 stop-level Draco `.glb` assets and Unity `.fbx` exports already exist in-repo:
- **Served to WebXR (`src/frontend_webxr/assets/models/`, `available_stop_models` & `available_class_models`):** `draupadi_ratha.glb` (`1,448` tris, `11,748` B), `arjuna_ratha.glb` (`5,504` tris, `31,700` B; Stop 2 non-vision model), `elephant.glb` (`9,768` tris, `63,532` B; Stop 3 adjacent placement + card class `elephant`), `bhima_ratha.glb` (`6,620` tris, `37,320` B), `dharmaraja_ratha.glb` (`8,764` tris, `52,148` B).
- **Unity FBX Exports:** `tools/blender/exports_unity/*.fbx`.
- **Hidden Placeholder Policy:** `Grand_Solstice_Sun_Temple.glb` stays permanently hidden across all WebXR UI paths; missing `.glb` files fall back to Photo + Facts.

**Required Execution:**
1. Review and, where desired, author higher-fidelity team meshes under `CC0`/public domain/`CC BY`/`CC BY-SA` (**zero `CC BY-NC`**) strictly adhering to `docs/3d_model_spec.md`:
   - Binary **glTF 2.0 (`.glb`)**, **`< 15,000` triangles**, **`< 1.5 MB` Draco-compressed** (`+Y` up, `+Z` front, `1 unit = 1 m`, base centered `Y >= 0`).
   - Re-export corresponding kiosk binary `.fbx` files into `tools/blender/exports_unity/`.
   - Keep Nakula-Sahadeva (`elephant.glb`) wording honest about Wikipedia's placement of the elephant next to the ratha unless a separate apsidal ratha mesh is added later.
2. Run headless/desktop Chrome and mobile WebXR **Draco verification**:
   - Confirm local `DRACOLoader` decodes all 5 WebXR `.glb` files across Stops `1–5` under `/app/?demo=1` with zero `404` or WebGL errors.
   - Verify UI labels read `"Model by Team Lunar Aurora - stylised"` and `"Not a survey-accurate reconstruction."` and Wireframe/Solid slider scrubs cleanly.

**Acceptance Criteria:**
- Every `.glb` meets triangle (`< 15,000`), size (`< 1.5 MB`), origin (`Y >= 0`), and Draco constraints (`docs/3d_model_spec.md`).
- Chrome & Android WebXR Draco verification passes with empty console and HTTP error logs.
- Every new model, updated parameter, or consulted photo reference is logged in `docs/oss_attribution.md` (`APPROXIMATE` proportions labeled honestly).

---

### 4.2 Sony SRDisplay Plugin Import, Native FBX Validation & Unity Profiler (`src/kiosk_unity/`)
Updated Pancha Rathas scripts (`HolographicMonumentPreview.cs`, `KioskNetworkBridge.cs`, `KioskUIManager.cs`, `KioskAvatarGuide.cs`) compile cleanly (`CSC_DOTNET_EXIT=0`), keeping `MainKioskScene.unity` intact. However, standalone `.exe` packaging and ELF-SR1 integration could not run on the unlicensed headless host (`exit=198`).

**Required Execution (per `docs/sony_srd_integration_todo.md`):**
1. On a licensed **Unity `6000.6.9f1`** workstation with Sony Windows drivers installed, open `src/kiosk_unity/`.
2. **Import `.fbx` verification:** Confirm Unity `6000.6.9f1` imports all 5 files in `tools/blender/exports_unity/` cleanly (zero extra UPM package required) and optionally bind them alongside or behind the `[1–5]` `"Illustrative model"` showcase. Keep `MainKioskScene.unity` intact (never regenerate from code when present).
3. **Import Sony `SRDisplayUnityPlugin` (`.unitypackage`):**
   - Inspect `Assets/SRDisplayUnityPlugin/` to record the **real C# namespace, rig/camera class names, and 2D second-display prefab names directly from the installed plugin** *(never guess or copy class names from memory)*.
   - Define `SRDISPLAY_SDK_PRESENT` in Standalone Player Settings (`VSync Count = 0`), then implement `#if SRDISPLAY_SDK_PRESENT` bindings inside:
     - `Assets/Scripts/SRDisplayViewerController.cs`
     - `Assets/Editor/BuildScript.cs`
     - `Assets/Scripts/KioskUIManager.cs`
     - `Assets/Scripts/KioskAvatarGuide.cs`
4. **Rebuild & Profile:**
   - Build `LunarAurora_Kiosk.exe` via `Lunar Aurora -> Build Kiosk Standalone EXE` and confirm **0 errors** (report any compiler warnings).
   - Launch against live FastAPI (`python start_servers.py`) verifying `3840x2160` ELF-SR1 display + **`Operator HUD (second display)`** (`-windowed` switch verified in `No-SRD simulation mode`), `[1–5]` model selection, `E` explode, illustrative NOAA sun alignment, and record **`unity_frame_time_ms`** via Unity Profiler.

**Acceptance Criteria:**
- Clean `BuildScript.BuildStandaloneWindows()` executable output (`0` build errors, reported warning summary).
- Sony `.cs` `#if SRDISPLAY_SDK_PRESENT` bindings use verbatim symbol names verified from the imported plugin while preserving `No-SRD simulation mode` when the define is absent.
- Measured `unity_frame_time_ms` recorded in `docs/device_test_checklist.md` and `src/backend/benchmark_results_*.json` (or explicit `NEEDS HARDWARE TEST` note if ELF-SR1 unit is unavailable).

---

## 5. GitHub & Handover Hygiene Rules (Critical)

`.gitignore` excludes `*.env`, `*.pem`, `*.db`, `Builds/`, and `Library/`, **but does NOT exclude `data/` or large binary drops**. Follow this policy strictly on every handover PR/branch:

| Artifact Type | Commit to GitHub Branch? | Handover Method |
| :--- | :---: | :--- |
| Code (`.py`, `.js`, `.html`, `.cs`), tests, `docs/*.md` | **Yes** | Git branch / Pull Request |
| Verified `<class_id>.glb` (`< 1.5 MB`), `exports_unity/*.fbx`, TF.js `model.json` + `.bin` (`< 4 MB`) | **Yes** | Git branch + attribution in `docs/oss_attribution.md` |
| `vision_metrics.json`, `vision_confusion_matrix.png`, UI screenshots, `benchmark_results_*.json` | **Yes** | Git branch (`docs/screenshots/`, `src/backend/`) |
| Raw `.mp4` training videos & extracted `data/cards/` frame folders | **NO** | Compressed archive / shared drive outside Git |
| Sony `.unitypackage` installer or proprietary SDK binaries | **NO** *(unless Sony license explicitly permits)* | Local package + documented verified class/prefab names + wrapper `.cs` diff |
| `.env`, real `GROQ_API_KEY`, `*.pem`, `*.db`, `*.log` | **NEVER** | Share redacted terminal logs only |

---

## 6. Consolidated Pre-Merge Handover Checklist

- [ ] **Repo Baseline:** `git status` clean (`0` untracked secrets/logs/DBs); `cd src/backend && python test_suite.py` passes (`10/10`: tests `1–9` + `7b`).
- [ ] **Track A — Vision:** All `25` `.mp4` clips (`session_01..04` + `heldout`) filmed from matte A4 cards (`print_carving_cards.html`), extracted (`0.25 s`), trained into `< 4.0 MB` TF.js `model.json` (`0..4` class order verified, both **(a) held-out SESSION** and **(b) held-out CARD** accuracies reported separately with `<= 3.0 pp` parity gate passed, zero false positives on card backs).
- [ ] **Track A — Backend & Mobile Field:** `TA`/`HI` audio & subtitles verified; offline `2.5 s` fallback verified; PDF journal inspected cleanly; live `GROQ_API_KEY` benchmark recorded; NOAA calculator cross-checked; `docs/device_test_checklist.md` & `120 m` site check completed on two Android phones (`GPS denied` flow passes).
- [ ] **Track B — 3D & Draco:** All 5 WebXR stop-level `.glb` models (`draupadi_ratha`, `arjuna_ratha`, `elephant`, `bhima_ratha`, `dharmaraja_ratha`) `< 15,000` tris & `< 1.5 MB` verified via `DRACOLoader` (`Grand_Solstice_Sun_Temple.glb` hidden, honest elephant placement wording at Stop 3, `oss_attribution.md` complete).
- [ ] **Track B — Unity Kiosk:** `tools/blender/exports_unity/*.fbx` tested in Unity `6000.6.9f1`; Sony plugin imported & verified with real SDK symbol names (or `No-SRD simulation mode` verified on licensed host build); `MainKioskScene.unity` preserved; `LunarAurora_Kiosk.exe` built (`0` errors) and **`unity_frame_time_ms`** measured.
