# Phase 1 Deviation Note — Scope & Architecture Refinements

**Project:** Lunar Aurora — XR Innovation Challenge 2026  
**Baseline Reference:** July 2, 2026 Phase 1 Registration Summary (`media_1795694937809_32eb5d18.pdf`) & requirements audit [`docs/requirements_traceability.md`](requirements_traceability.md)

This note formally documents every intentional engineering deviation between the Phase 1 multi-monument outline and the verified Stage 6 single-site **Pancha Rathas** delivery, together with verifiable code evidence.

---

## 1. Seven-Monument Kilometre Trail -> Single-Site Pancha Rathas Compound (`5` Rathas)
- **Phase 1 Proposal:** Walk visitor routes across seven distant Mahabalipuram monuments (`Shore Temple` through `Mahishasuramardini Mandapa`, ~`4.1 km`).
- **Delivered Scope (`src/backend/init_db.py`, `src/backend/app/routers/site.py`):** Focused strictly on a single ticketed enclosure (`Pancha Rathas`, UNESCO 1984, OpenStreetMap `way/103082949`) covering all five monolithic shrines in sequence: **Draupadi -> Arjuna -> Nakula-Sahadeva -> Bhima -> Dharmaraja**, anchored to OpenStreetMap building centroids (`way/576022681..688`).
- **Reason:** Concentrates depth on verified architecture, multilingual audio, and 3D modeling without relying on synthetic inter-monument street geometry.

## 2. Per-Stop GPS Auto-Arrival & Walk-Time Claims -> Manual Progression + Two-Laptop Focus Sync
- **Phase 1 Proposal:** Per-stop GPS geofence circles (`arrival_radius_m`) and walking-minute estimates.
- **Delivered Scope (`src/frontend_webxr/js/locationTracker.js`, `src/frontend_webxr/js/tourManager.js`, `src/backend/app/routers/site.py`):** Retired per-stop `arrival_radius_m` triggers and walking-time calculations because all five rathas sit only `6.3–18.5 m` straight-line distance apart inside a small walkable courtyard (where consumer phone GPS jitter overlaps stops). Progression runs via **`I'M HERE`**, **`NEXT`**, map node taps, and **live bidirectional focus sync (`GET`/`POST /api/site/focus`)** between the Unity kiosk and WebXR phone, with one optional site-level `120 m` compound check (`NOT FIELD-TESTED`).

## 3. Solar Shade Routing (`% Heat Saved`) -> Illustrative NOAA Sun Indicator & Sunset Shadows
- **Phase 1 Proposal:** Dijkstra shortest-vs-shaded routing claiming quantified `% heat exposure saved` and cave rest-stop navigation.
- **Delivered Scope (`src/backend/app/services/routing_service.py`, `src/kiosk_unity/Assets/Scripts/KioskNoaaLightingController.cs`):** Removed all unverified heat-reduction percentages and shaded-route claims (`GET /api/routing/take-a-rest` reports `found: false`). Kept verified pure-Python/C# **NOAA General Solar Position Equations** (`<= 0.26°` of Meeus at `09:00`, `12:00`, `16:00` IST) strictly as an **illustrative sun-position indicator** driving the WebXR azimuth compass and real-time Unity soft directional shadows (`12:00` -> `17:15 Sunset`).

## 4. Tabletop Card Recognition Retired From Active UI (Kept as Documented Untrained Prototype)
- **Phase 1 Proposal:** Camera-based carving classification across site cards via TF.js.
- **Delivered Scope (`src/frontend_webxr/index.html`, `src/frontend_webxr/js/app.js`, `src/backend/train_classifier.py`):** Because physical card video captures (`data/cards/`) were never recorded (`model.json` absent), claiming live CV during judging would be misleading. **`SCAN RELIC` was retired from the default dock UI** (`style="display: none;"`, accessible via `?vision=1`) in favor of **`3D VIEW`**, which displays all 5 verified stop `.glb` models immediately without fragile inference. The 5-class training pipeline (`carving_signatures.json`, `docs/carving_cards/print_carving_cards.html`) remains tested (`test_suite.py` Test 7b) as an explicit untrained prototype.

## 5. Unity Desktop Kiosk Expanded to Interactive Compound Scene (`No-SRD Simulation Mode`)
- **Phase 1 Proposal:** Hardware Sony ELF-SR1 stereoscopic hologram kiosk connected via Sony SRD SDK.
- **Delivered Scope (`src/kiosk_unity/`):** Without the proprietary `SRDisplayUnityPlugin` installed, Stage 6 delivers an interactive multi-monument **3D Pancha Rathas Compound Kiosk** (`LunarAurora_Kiosk.exe` built in Unity `6000.6.9f1`, `53,173` tris, `12` CC0 PBR/card textures `<= 2048 px`, damped orbit camera, click/fly-to for all 5 rathas + stylised `Lion`, `Elephant`, `Nandi?`, Wikimedia photo/fact side panel, offline mode fallback, and `1.20 ms` / `1.53 ms` P95 GPU timing in `1600x900` windowed `No-SRD simulation mode`).

## 6. Stop-Indexed Watermarked PDF Snapshots (GPS EXIF Geotagging Not Built)
- **Phase 1 Proposal:** PDF travel journal with geotagged photos.
- **Delivered Scope (`src/backend/app/routers/tour.py`, `src/backend/app/services/session_service.py`):** Produces instant `fpdf2` PDF travel journals embedding watermarked snapshots tagged with stop number, monument name, and UTC timestamp; raw GPS latitude/longitude EXIF embedding was not implemented (`docs/known_limitations.md` Section 5).

## 7. MathWorks Hook Deferred
- **Delivered Scope (`docs/ax.md` Section 3):** Solar geometry runs directly in pure Python (`routing_service.py`) and C# (`KioskNoaaLightingController.cs`) with no MATLAB runtime dependency (`0` external toolboxes required during live demo).
