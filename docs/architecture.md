# System Architecture & Technical Design

**Lunar Aurora** connects a **Mobile WebXR companion** (`src/frontend_webxr/`) and a **Unity 6 desktop kiosk** (`src/kiosk_unity/`) to an offline-resilient **FastAPI + SQLite** backend (`src/backend/`) dedicated strictly to the **Pancha Rathas Monolithic Complex** at Mahabalipuram.

## High-Level Architecture

```mermaid
flowchart LR
    V["Mobile WebXR Browser<br/>(Three.js r128 + DRACOLoader + TF.js 4.17 + WebAudio)<br/>Self-hosted vendor assets"] <-->|"HTTPS :8443<br/>REST + Static Media"| API["FastAPI Backend<br/>HTTP :8000 / Self-Signed HTTPS :8443"]
    K["Unity 6 Desktop Kiosk<br/>(No-SRD simulation mode +<br/>Operator HUD second display)"] -->|"Poll 2.0s GET /api/site/telemetry?date=&hour="| API
    API --> DB[("SQLite Database<br/>lunar_aurora.db (5 Rathas Stops)")]
    API --> SOLAR["Illustrative NOAA Solar Indicator<br/>(Declination, EoT, Elev, Azim @ 12.6090 N, 80.1896 E)"]
    API --> AI["Groq Llama-3.3-70B & Edge-TTS<br/>(2.5s Timeout + 45 EN/TA/HI MP3 Cache)"]
    API --> PDF["PDF Travel Journal Export<br/>(fpdf2 + Pillow Photo Embeds)"]
```

## Directory Layout
- [`src/backend/`](../src/backend/):
  - `app/main.py` & `app/models/entities.py`: FastAPI setup, zero-CDN static mounts (`/app`, `/static/audio_cache`, `/static/cards`), SQLAlchemy schema tracking `source`, `coordinate_source`, and `distance_source` (per-stop geofence columns retired).
  - `app/routers/site.py`: Exposes `GET /api/site/nodes`, `/edges`, `/overview` (`site_geofence` `120 m` `"NOT FIELD-TESTED"` + dynamic `available_class_models`), and `/telemetry`.
  - `app/services/routing_service.py`: Full **NOAA General Solar Position Equations** (`date` default `2027-01-11`, `hour`, lat `12.6089511° N`, lon `80.1895901° E`) + straight-line sequence estimates (`shortest_path`/`shaded_path` and heat-savings claims removed).
  - `app/services/groq_service.py` & `app/services/tts_service.py`: `2.5s` async timeout into Pancha Rathas `OFFLINE_QA_BANK` and `45` pre-synthesized EN/TA/HI MP3s ([`src/backend/static/audio_cache/`](../src/backend/static/audio_cache/)).
  - `app/services/vision_knowledge.py`: Sourced metadata for the 4 active carving card classes (`draupadi_ratha`, `elephant`, `bhima_ratha`, `dharmaraja_ratha`; index `0` is `background`); maps `__train_1.jpg` photos and Commons links cleanly and never guesses on empty/background labels.
  - `init_db.py`: Seeds the 5 Pancha Rathas stops (`Draupadi -> Arjuna -> Nakula-Sahadeva -> Bhima -> Dharmaraja`) from OSM centroids, 4 straight-line compound edges (`6.3 m`, `13.5 m`, `17.3 m`, `18.5 m`), 4 cards, and 4 quests.
  - `train_classifier.py`, `generate_ssl_certs.py`, `test_suite.py`, `benchmark_kpis.py`.
- [`src/frontend_webxr/`](../src/frontend_webxr/):
  - Locally vendored `three.min.js`, `GLTFLoader.js`, `DRACOLoader.js` + `draco/` WASM decoder, `tf.min.js`, `qrcode.min.js`, Font Awesome `6.5.1` (`src/frontend_webxr/vendor/`).
  - `js/visionEngine.js`: Verifies exact 5-class order against `carving_signatures.json` and `model_classes.json`; displays `"Vision model not installed"` while `model.json` is absent.
  - `js/shadeMap.js`, `js/locationTracker.js`, `js/tourManager.js`: Auto-frames the compact 5-monument compound map (`way/103082949`), renders an **illustrative NOAA solar azimuth compass** (`SUN` button & slider), supports `"I'M HERE"` / map tap progression even with GPS permission denied, and evaluates the optional `120 m` compound check (`NOT FIELD-TESTED`).
  - `js/arScene.js` & `js/spatialAudio.js`: Loads [`draupadi_ratha.glb`](../src/frontend_webxr/assets/models/draupadi_ratha.glb), [`elephant.glb`](../src/frontend_webxr/assets/models/elephant.glb), [`bhima_ratha.glb`](../src/frontend_webxr/assets/models/bhima_ratha.glb), and [`dharmaraja_ratha.glb`](../src/frontend_webxr/assets/models/dharmaraja_ratha.glb) labeled `"Model by Team Lunar Aurora - stylised"` / `"Not a survey-accurate reconstruction."` (`Grand_Solstice_Sun_Temple.glb` hidden everywhere; stops without a WebXR `.glb` display verified Facts Only).
- [`tools/blender/`](../tools/blender/):
  - Reproducible headless Blender 5.2 build scripts (`build_draupadi.py`, `build_elephant.py`, `build_bhima.py`, `build_arjuna.py`, `build_dharmaraja.py`), kiosk `exports/arjuna_ratha.glb`, and binary FBX 7400 exports in `exports_unity/`.
- [`src/kiosk_unity/`](../src/kiosk_unity/):
  - Unity `6000.6.9f1` standalone Windows x64 project (`No-SRD simulation mode`; `SRDISPLAY_SDK_PRESENT` undefined).
  - `HolographicMonumentPreview.cs` (`5` Pancha Rathas `"Illustrative model"` shapes), `KioskNetworkBridge.cs` polling `/api/site/telemetry`, and `KioskUIManager.cs` mirroring controls to **`Operator HUD (second display)`**.

## Core API Endpoints
- `GET /ticket`, `GET /qr`, `POST /api/ticket/create`: Single-site QR pass issuance in `EN`, `TA`, or `HI`.
- `POST /api/session/start`, `/advance`, `/checkin`, `/end`, `/riddle`, `GET /api/session/{session_id}/blueprint`: 5-stop compound session progression & `+45 XP` riddles.
- `GET /api/routing/solar-status?date=YYYY-MM-DD&hour=HH.H`, `GET /api/routing/path`, `GET /api/routing/take-a-rest`: Illustrative NOAA sun indicator & straight-line compound estimates.
- `GET /api/site/overview` & `/telemetry`: Compound centroids, `120 m` optional site check, dynamic `available_class_models`, NOAA indicator, and active visitor counts.
- `POST /api/vision/identify`: Matches the 4 active card classes without guessing.
- `POST /api/tour/{session_id}/photo` & `/journal`: Watermarked AR snapshots + `fpdf2` PDF journals.

## Tooling Disclosure
Developed by Team Lunar Aurora with **Antigravity** used as an AI coding assistant during system debugging, Blender scripting, refactoring, and verification.
