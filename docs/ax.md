# Accelerator & Technical Report (`ax.md`)

**Project:** Lunar Aurora — Pancha Rathas Single-Site WebXR & Holographic Kiosk Prototype  
**Team:** Lunar Aurora — Ayyappan Ayyanan, Vikrant R M, Rohit Bapu S B (Sethu Institute of Technology)  
**Target Event:** XR Innovation Challenge 2026 (Phase 2 Deadline: Dec 25, 2026 | Finale: Jan 11, 2027)  
**Target Site:** Pancha Rathas Monolithic Complex, Mahabalipuram (`12.6089511° N, 80.1895901° E`, Tamil Nadu, India; UNESCO World Heritage site `1984`, https://whc.unesco.org/en/list/249/)

---

## 1. Current Implementation Status (Honest Audit)
1. **Single-Site Mobile WebXR Frontend ([`src/frontend_webxr/`](../src/frontend_webxr/)):** Served over local HTTP (`:8000`) and self-signed LAN HTTPS (`:8443`). Tracks all **5 Pancha Rathas stops** (`Draupadi -> Arjuna -> Nakula-Sahadeva -> Bhima -> Dharmaraja`), an interactive compound map (`shadeMap.js`), illustrative NOAA solar indicator sliders, QR ticketing (`/ticket`, `/qr`), binaural WebAudio panner (`spatialAudio.js`), stop riddles (`+45 XP`), watermarked snapshots, and `fpdf2` PDF Travel Journals.
2. **Progression & Optional Site Check ([`locationTracker.js`](../src/frontend_webxr/js/locationTracker.js)):** Per-stop GPS geofence radii are retired because all five structures sit within metres of each other inside one fence. Progression uses **`I'M HERE`**, **`NEXT`**, SVG node tap, and card scans; an optional **`120 m`** compound-centroid check (`"You appear to be at the Pancha Rathas (NOT FIELD-TESTED)"`) operates only as an informational indicator while the app remains 100% usable with location permission denied.
3. **Computer Vision Classifier ([`visionEngine.js`](../src/frontend_webxr/js/visionEngine.js) + [`train_classifier.py`](../src/backend/train_classifier.py)):** Configured for 5 ordered classes (`background`, `draupadi_ratha`, `elephant`, `bhima_ratha`, `dharmaraja_ratha`) synced across `carving_signatures.json`, `model_classes.json`, and `train_classifier.py` with strict mismatch validation, separate **(a) held-out SESSION** and **(b) held-out CARD** metric reporting, and `<= 3.0 pp` TF.js export parity check. **Classifier weights (`model.json`) are not trained yet** pending real card video shoots per [`docs/training_guide.md`](training_guide.md); tapping `SCAN RELIC` displays `"Vision model not installed"`.
4. **3D Assets ([`tools/blender/`](../tools/blender/) & [`src/frontend_webxr/assets/models/`](../src/frontend_webxr/assets/models/)):** Five stylised Blender 5.2 Draco `.glb` models serve all 5 tour stops independently of vision classes (`draupadi_ratha.glb` `1,448` tris, `arjuna_ratha.glb` `5,504` tris, `elephant.glb` `9,768` tris at Stop 3 with honest placement disclosure, `bhima_ratha.glb` `6,620` tris, `dharmaraja_ratha.glb` `8,764` tris) with `"Model by Team Lunar Aurora - stylised"` / `"Not a survey-accurate reconstruction."`, alongside binary `.fbx` exports in `tools/blender/exports_unity/`. `Grand_Solstice_Sun_Temple.glb` stays permanently hidden across every UI path.
5. **Unity 6 Kiosk ([`src/kiosk_unity/`](../src/kiosk_unity/)):** Updated for the 5 Pancha Rathas **`"Illustrative model"`** procedural shapes and illustrative NOAA telemetry, keeping **`No-SRD simulation mode`** wording (`SRDISPLAY_SDK_PRESENT` undefined) and **`Operator HUD (second display)`**. All 6 C# scripts compiled cleanly against Unity `6000.6.9f1` assemblies (`0` errors), while standalone `.exe` packaging exited `198` (`No valid Unity Editor license found`), leaving `.fbx` import and `.exe` rebuild untested.

---

## 2. Real OpenStreetMap Geometry & Illustrative NOAA Solar Position

### 2.1 Verified OpenStreetMap Coordinates & Straight-Line Sequence (`ODbL 1.0`)
Compound boundary centroid (`12.6089511° N, 80.1895901° E`, `way/103082949`) and all five building centroids come from OpenStreetMap. Because no interior footways exist inside `way/103082949` in OSM, inter-monument distances are Haversine **straight-line estimates** (zero walk-time claims; the compound is small and walkable):

| Stop | Structure | OSM Object ID (ODbL) | Lat / Lon | Coordinate Type | Next Straight-Line Estimate |
| :---: | :--- | :--- | :---: | :--- | :---: |
| `1` | **Draupadi Ratha** | `way/576022681` | `12.6090056, 80.1897208` | Building centroid | `~6.3 m` to Stop 2 |
| `2` | **Arjuna Ratha** | `way/576022684` | `12.6089619, 80.1896833` | Building centroid | `~13.5 m` to Stop 3 |
| `3` | **Nakula Sahadeva Ratha** *(+ beside Elephant)* | `way/576022679` | `12.6089935, 80.1895634` | Building centroid *(Wikipedia geo coord ~1 km NE is wrong)* | `~17.3 m` to Stop 4 |
| `4` | **Bhima Ratha** | `way/576022690` | `12.6088419, 80.1895974` | Building centroid | `~18.5 m` to Stop 5 |
| `5` | **Dharmaraja Ratha** | `way/576022688` | `12.6086972, 80.1895126` | Building centroid | End of sequence (`~55.6 m` total straight-line sum) |

*(Note: Standalone animal sculpture coordinates inside the compound are unmapped in OSM; Nandi bull placement relative to Arjuna/Draupadi vs Dharmaraja is marked `UNVERIFIED` in narration because cited Wikipedia articles disagree.)*

### 2.2 Illustrative NOAA General Solar Position Equations (`routing_service.py`)
Solar angles are calculated at **`12.6089511° N, 80.1895901° E`** (`IST UTC+5:30`), defaulting to **`2027-01-11`**, and presented purely as an **illustrative sun-position indicator** (shaded-vs-sunny route comparisons and heat-reduction claims were retired because the open-air compound is small and lacks physical radiometer data):

| IST Hour | NOAA Elevation | Meeus Ref Elevation | NOAA Azimuth | Meeus Ref Azimuth | Declination | EoT (min) | Hour Angle |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `09:00` | `30.75°` | `30.68°` (`0.07°` diff) | `125.36°` | `125.18°` (`0.18°` diff) | `-21.95°` | `-7.08` | `-49.08°` |
| `12:00` | `55.23°` | `55.31°` (`0.08°` diff) | `173.33°` | `173.07°` (`0.26°` diff) | `-21.93°` | `-7.13` | `-4.09°` |
| `16:00` | `25.23°` | `25.40°` (`0.17°` diff) | `238.13°` | `238.16°` (`0.03°` diff) | `-21.90°` | `-7.20` | `55.89°` |

---

## 3. API Route & Payload Notes
- `GET /api/site/overview`: Returns `site_geofence` (`radius_m: 120.0`, `"You appear to be at the Pancha Rathas"`, `"NOT FIELD-TESTED"`), 5 OSM `nodes`, 4 straight-line `edges`, `available_class_models` (`draupadi_ratha`, `elephant`, `bhima_ratha`, `dharmaraja_ratha`), and `available_stop_models` (all 5 stops mapped independently of vision classes).
- `GET /api/site/telemetry?date=YYYY-MM-DD&hour=HH.H`: Returns illustrative NOAA solar angles, `is_illustrative: true`, `sun_intensity`, `sun_guidance`, active compound counts (`active_visitor_nodes` / `active_tourists_total`), and 4 compound `edges`.
- `GET /api/routing/path`, `GET /api/routing/solar-status`, `GET /api/routing/take-a-rest`: Return straight-line distance estimates and the illustrative NOAA solar indicator (`take-a-rest` reports `found: false` with open-air compound note; no fake shelter route).
- `POST /api/session/start`, `/advance`, `/checkin`, `/riddle`, `/end`: Single-site 5-stop session progression and `45` pre-cached EN/TA/HI MP3 fallback (`2.5s` Edge-TTS timeout).

---

## 4. Measured Backend KPIs (`benchmark_results_20261205_152922.json`, 20 Iterations)

| Benchmark | Mean Latency | P95 Latency | Status |
| :--- | :---: | :---: | :--- |
| Compound straight-line sequence lookup | `0.26 ms` | `0.29 ms` | MEASURED |
| NOAA solar calculation (`2027-01-11 12:00 IST`) | `0.01 ms` | `0.01 ms` | MEASURED |
| Cached-audio hit (`GET /static/audio_cache/stop_1_en.mp3`) | `3.56 ms` | `3.65 ms` | MEASURED |
| Online AI latency (`Groq + Edge-TTS`) | — | — | `NOT MEASURED - no API key` |
| Vision metadata lookup (`POST /api/vision/identify`) | `5.43 ms` | `5.73 ms` | MEASURED |
| NOAA site telemetry (`GET /api/site/telemetry`) | `3.15 ms` | `3.65 ms` | MEASURED |
| PDF Travel Journal export (`POST /api/tour/{sid}/journal`) | `15.66 ms` | `16.64 ms` | MEASURED |
| API test suite pass rate (`test_suite.py`) | `10/10 (100.0%)` in `2476.69 ms` | — | MEASURED |

Hardware/device fields (`mobile_fps`, `qr_to_ar_launch_ms`, `vision_on_device_ms`, `unity_frame_time_ms`) remain **`MEASURE ON DEVICE`** (tracked in [`docs/device_test_checklist.md`](device_test_checklist.md)).

---

## 5. Development Tooling Disclosure
Portions of architecture refactoring, NOAA solar implementation, Blender procedural scripting, OSM coordinate verification, documentation updates, and verification harnesses were developed with assistance from **Antigravity** (AI coding assistant).
