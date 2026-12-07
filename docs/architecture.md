# System Architecture & Technical Design

**Lunar Aurora** connects a **Unity 6 interactive 3D Kiosk** (`src/kiosk_unity/` on **Laptop A**) and a **FastAPI + Mobile WebXR system** (`src/backend/` + `src/frontend_webxr/` on **Laptop B**) over plain HTTP/HTTPS on a LAN dedicated strictly to the **Pancha Rathas Monolithic Complex** at Mahabalipuram.

## Two-Laptop LAN & Offline Architecture

```mermaid
flowchart LR
    V["Phone WebXR Browser (Three.js r128 + DRACOLoader + WebAudio)<br/>Zero-CDN vendor assets"] <-->|"HTTPS :8443<br/>REST + 1.5s Focus Poll + Static MP3/GLB"| API["Laptop B: FastAPI Backend<br/>HTTP :8000 / Self-Signed HTTPS :8443"]
    K["Laptop A: Unity 6 Kiosk (No-SRD Simulation Mode)<br/>Orbit + Fly-To 5 Rathas + Lion/Elephant/Nandi<br/>-backend http://LAPTOP-B-IP:8000"] <-->|"HTTP :8000<br/>GET/POST /api/site/focus & telemetry (1.5s poll)"| API
    API --> DB[("SQLite DB<br/>lunar_aurora.db + in-memory focus seq")]
    API --> SOLAR["Illustrative NOAA Solar Indicator<br/>(Elev & Azim @ 12.6090 N, 80.1896 E)"]
    API --> AI["Groq Llama-3.3-70B & Edge-TTS<br/>(2.5s Timeout + 45 EN/TA/HI MP3 Cache)"]
    API --> PDF["PDF Travel Journal Export<br/>(fpdf2 + Watermarked JPEGs)"]
```

- **Online LAN Mode:** Phone actions (`NEXT`, `I'M HERE`, map taps) `POST /api/site/focus {stop_step, source:"phone"}`; Unity polls `GET /api/site/focus` every `1.5 s` and flies to the active ratha with facts + Wikimedia photo. Conversely, clicking a ratha or `1–5` button on the Unity kiosk `POST`s `{stop_step, source:"kiosk"}` and the phone updates its current stop, narration, subtitles, and 3D model without posting an echo (`seq` + `source` check).
- **Offline Fallback (Either Side Down):** If FastAPI is unreachable, Unity displays `SERVER OFFLINE (LOCAL MODE)`, switches NOAA lighting seamlessly to built-in identical C# math (`KioskNoaaLightingController.cs`), and keeps all 5 rathas + 3 animals clickable/orbitable from bundled `StreamingAssets/pancha_rathas_scene_data.json`. Meanwhile, the mobile browser caches local vendor scripts, offline `45` EN/TA/HI MP3s, and local fallback stop flow.

## Directory Layout
- [`src/backend/`](../src/backend/):
  - `app/main.py` & `app/models/entities.py`: FastAPI setup, zero-CDN static mounts (`/app`, `/static/audio_cache`, `/static/cards`), SQLAlchemy schema tracking `source`, `coordinate_source`, and `distance_source`.
  - `app/routers/site.py`: Exposes `GET /api/site/nodes`, `/edges`, `/overview`, `/telemetry`, and **LAN Focus Sync** endpoints `GET /api/site/focus` & `POST /api/site/focus` (`stop_step 1..5`, `source "phone"|"kiosk"`, monotonic `seq`, thread-safe UTC store).
  - `app/services/routing_service.py`: Full **NOAA General Solar Position Equations** (`date` default `2027-01-11`, `hour`, `12.6089511° N, 80.1895901° E`) + straight-line sequence estimates (`shortest_path`/`shaded_path` and heat-savings claims removed).
  - `app/services/groq_service.py` & `app/services/tts_service.py`: `2.5 s` async timeout into Pancha Rathas `OFFLINE_QA_BANK` and `45` pre-synthesized EN/TA/HI MP3s ([`src/backend/static/audio_cache/`](../src/backend/static/audio_cache/)).
  - `app/services/vision_knowledge.py` & `train_classifier.py`: Untrained 5-class prototype metadata and training pipeline (`model.json` absent; hidden from active UI).
  - `init_db.py`, `generate_ssl_certs.py`, `test_suite.py`, `benchmark_kpis.py`.
- [`src/frontend_webxr/`](../src/frontend_webxr/):
  - Locally vendored `three.min.js`, `GLTFLoader.js`, `DRACOLoader.js` + `draco/` WASM decoder, `tf.min.js`, `qrcode.min.js`, Font Awesome `6.5.1`.
  - `index.html`, `js/app.js`, `js/tourManager.js`: Primary bottom-dock action **`3D VIEW`** (`#btn-inspect-3d`); `#btn-scan-relic` hidden unless `?vision=1`; `1.5 s` focus sync poll & publish with echo suppression.
  - `js/shadeMap.js`, `js/locationTracker.js`, `js/arScene.js`, `js/spatialAudio.js`: SVG compound map + illustrative NOAA compass, optional `120 m` site check (`NOT FIELD-TESTED`), stop-level Draco `.glb` loading, binaural `HRTF` audio.
- [`tools/blender/`](../tools/blender/) & [`tools/unity/`](../tools/unity/):
  - Headless Blender 5.2 scripts (`build_draupadi.py`, `build_arjuna.py`, `build_nakula_sahadeva.py`, `build_bhima.py`, `build_dharmaraja.py`, `build_elephant.py`, `build_lion.py`, `build_nandi.py`) -> Draco `.glb`s (`src/frontend_webxr/assets/models/`) and binary FBX 7400 exports (`tools/blender/exports_unity/`).
  - `tools/unity/prepare_kiosk_assets.py`: Syncs DB centroids (`x, y`), FBXs, and Commons JPEGs into `src/kiosk_unity/Assets/StreamingAssets/pancha_rathas_scene_data.json`.
- [`src/kiosk_unity/`](../src/kiosk_unity/):
  - Unity `6000.6.9f1` standalone Windows x64 project (`LunarAurora_Kiosk.exe`, `No-SRD simulation mode`).
  - `Assets/Editor/PanchaRathasSceneBuilder.cs`: Builds `MainKioskScene.unity` deterministically from repo data (`53,173` tris `< 150,000`; `12` textures `<= 2048 px`).
  - `Assets/Editor/BuildScript.cs`: Builds `.exe` from existing `MainKioskScene.unity` without regenerating it.
  - `Assets/Shaders/GraniteCompoundPBR.shader`: Triplanar CC0 `Rock061` PBR + vertex tones + Fresnel selection rim.
  - `Assets/Scripts/`: `KioskOrbitCameraController.cs`, `KioskNoaaLightingController.cs`, `KioskNetworkBridge.cs`, `KioskMonumentTarget.cs`, `KioskUIManager.cs`, `KioskOperatorDisplayHUD.cs`, `SRDisplayViewerController.cs`.

## Core API Endpoints
- `GET /ticket`, `GET /qr`, `POST /api/ticket/create`: Single-site QR pass issuance in `EN`, `TA`, or `HI`.
- `GET /api/site/focus`, `POST /api/site/focus`: Bidirectional stop focus (`1..5`, `"phone"`/`"kiosk"`, `seq`, UTC `updated_at`).
- `POST /api/session/start`, `/advance`, `/checkin`, `/end`, `/riddle`, `GET /api/session/{session_id}/blueprint`: 5-stop progression & `+45 XP` riddles.
- `GET /api/routing/solar-status?date=YYYY-MM-DD&hour=HH.H`, `GET /api/routing/path`, `GET /api/routing/take-a-rest`: Illustrative NOAA sun indicator & straight-line estimates.
- `GET /api/site/overview` & `/telemetry`: Compound centroids, `120 m` optional check, stop/class `.glb` inventory, NOAA indicator.
- `POST /api/tour/{session_id}/photo` & `/journal`: Watermarked AR snapshots + `fpdf2` PDF journals (no EXIF GPS tags).

## Tooling Disclosure
Developed by Team Lunar Aurora with **Antigravity** used as an AI coding assistant during system architecture, Blender scripting, Unity scene authoring, shader debugging, and verification.
