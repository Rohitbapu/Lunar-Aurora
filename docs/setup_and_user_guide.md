# Setup, Deployment & Jury Demo Guide

## 1. Prerequisites
- **Python 3.11+** with dependencies in [`src/backend/requirements.txt`](../src/backend/requirements.txt).
- **Training Dependencies (only when ready to train the 5-class classifier):** [`src/backend/requirements-train.txt`](../src/backend/requirements-train.txt).
- **Optional `GROQ_API_KEY` environment variable:** Without an API key, live Groq AI latency is skipped (`NOT MEASURED - no API key`), while sessions operate offline via the `2.5s` Edge-TTS failsafe, `OFFLINE_QA_BANK`, and **`45`** pre-cached EN/TA/HI MP3s in [`src/backend/static/audio_cache/`](../src/backend/static/audio_cache/).
- **Unity `6000.6.9f1` (optional):** Required only to recompile [`src/kiosk_unity/`](../src/kiosk_unity/) on a licensed Unity Editor host (`LunarAurora_Kiosk.exe` outputs into gitignored `src/kiosk_unity/Builds/Windows_SonySRDisplay/`).

---

## 2. Backend Setup, Tests & Benchmarks
Run inside your Python environment from [`src/backend/`](../src/backend/):

```powershell
# 1. Seed the 5 Pancha Rathas stops, 4 straight-line edges, 4 carving cards, and 4 quests
python init_db.py

# 2. (Optional) Regenerate the 45 offline EN/TA/HI audio cache MP3s
python pre_cache_audio.py

# 3. Run all 9 API tests + 5-class order sync check + NOAA Meeus comparison (09:00, 12:00, 16:00 IST)
python test_suite.py

# 4. Run 20-iteration backend KPI benchmarks (writes timestamped benchmark_results_<ts>.json)
python benchmark_kpis.py

# 5. Generate/refresh TLS certs with your LAN IP SAN for mobile camera HTTPS (:8443)
python generate_ssl_certs.py --ip <YOUR_LAN_IP>

# 6. Start HTTP (:8000) and HTTPS (:8443) servers
python start_servers.py
```

---

## 3. Running Mobile WebXR & Jury Table Demo Mode
1. Open `http://localhost:8000/ticket` (or scan `/qr` over LAN Wi-Fi).
2. Issue a pass in **English (`EN`)**, **Tamil (`TA`)**, or **Hindi (`HI`)** and launch `https://<LAN-IP>:8443/app/...` on mobile Chrome (accept the local self-signed development certificate warning for camera/orientation access).
3. **Indoors at a Jury Table? Open Demo Mode (`?demo=1` or triple-tap the top GPS pill):**
   - **Stops `1–5` (`Draupadi -> Arjuna -> Nakula-Sahadeva -> Bhima -> Dharmaraja`):** Step across all 5 Pancha Rathas monuments (`6.3 m` to `18.5 m` straight-line estimates; zero walk-time or GPS dependency).
   - **Illustrative NOAA Sun Indicator (`SUN` / Map Modal):** Adjust date (defaults to **`2027-01-11`**) and IST hour (`06:00–18:00`) to visualize solar elevation, azimuth, and solar compass direction (**illustrative indicator only**).
   - **3D Models & Printed Cards:** Tap **`Photo + Facts`** on Stops `1–5` to inspect all 5 Draco `.glb` models (`draupadi_ratha.glb`, `arjuna_ratha.glb`, `elephant.glb` at Nakula-Sahadeva with Wikipedia placement wording, `bhima_ratha.glb`, `dharmaraja_ratha.glb`) with `"Model by Team Lunar Aurora - stylised"` / `"Not a survey-accurate reconstruction."`. `Grand_Solstice_Sun_Temple.glb` stays hidden across all UI paths. Print [`docs/carving_cards/print_carving_cards.html`](carving_cards/print_carving_cards.html) (4 A4 matte pages, 12 cards) for real capture. Until trained from filmed card videos, `visionEngine.js` reports **`"Vision model not installed"`**. See [`docs/device_test_checklist.md`](device_test_checklist.md) for Android field tests.

---

## 4. Running the Unity 6 Kiosk (`No-SRD Simulation Mode`)
1. Start the FastAPI backend (`python start_servers.py`) so `GET /api/site/telemetry` responds on `http://localhost:8000`.
2. Build in a licensed Unity `6000.6.9f1` Editor (`Lunar Aurora -> Build Kiosk Standalone EXE`, keeping [`MainKioskScene.unity`](../src/kiosk_unity/Assets/Scenes/MainKioskScene.unity) intact).
3. **Display Modes:**
   - Default launch opens **`3840x2160` fullscreen** (`FullScreenWindow`) for exhibition kiosks.
   - Pass **`-windowed`** (or `--windowed`) for desktop development:
     ```powershell
     .\LunarAurora_Kiosk.exe -windowed
     ```
4. Because Sony's `SRDisplayUnityPlugin` is not installed (`SRDISPLAY_SDK_PRESENT` undefined), the kiosk runs in **`No-SRD simulation mode`** with **`Operator HUD (second display)`** on Display 1 when present.
5. **Controls:** Keys `1`–`5` switch procedural **`"Illustrative model"`** Pancha Rathas shapes, `E` toggles exploded layers on Dharmaraja Ratha, the **NOAA Date & IST Hour Slider** queries `/api/site/telemetry?date=...&hour=...`, and `H`/`O` toggle HUD overlays.

---

## 5. Training the 5-Class Carving Classifier (After Video Capture)
See full capture and parity gate instructions in **[`docs/training_guide.md`](training_guide.md)**:
1. Print [`docs/carving_cards/print_carving_cards.html`](carving_cards/print_carving_cards.html) on A4 matte cardstock (keeping `H` held-out cards separate from `train_1`/`train_2`).
2. Record `<class>__session_01..04.mp4` (`train_1` + `train_2`) plus `heldout` (different day/lighting) and `background` clips covering blank cardstock, card backs, tables, and studio surroundings. Do **not** generate synthetic training data.
3. Extract frames (`0.25s` interval) & train on Windows CPU or WSL2 (`requirements-train.txt`):
   ```powershell
   python tools/extract_frames.py path/to/videos_folder
   cd src/backend
   python train_classifier.py
   ```
