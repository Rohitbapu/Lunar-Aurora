# 3-Minute Live Jury Demo Script & Backup Video Plan (`docs/demo_script.md`)

**Total Live Duration:** `3:00` (`180 seconds`)  
**Site:** Pancha Rathas Monolithic Complex, Mahabalipuram (Single-Site UNESCO Monument Guide)

**Pre-Demo Check (2 minutes before jury arrives):**
1. **Laptop B (Backend + Phone WebXR Host):** From [`src/backend/`](../src/backend/), run `python generate_ssl_certs.py --ip <LAPTOP-B-IP> && python start_servers.py` (starts HTTP `:8000` for kiosk LAN sync + self-signed LAN HTTPS `:8443` for mobile WebXR).
2. **Laptop A (Unity 6 Kiosk Display):** Launch `LunarAurora_Kiosk.exe -windowed -backend http://<LAPTOP-B-IP>:8000` (or fullscreen `3840x2160` on Dual Screen), confirming **`No-SRD simulation mode`**, **`LAN SYNC: ONLINE`**, and **`ONLINE NOAA`** appear cleanly in the top bar.
3. Pre-open two browser tabs on Laptop B (`http://localhost:8000/ticket` and `http://localhost:8000/app/?demo=1`) and keep the printed A4 Pancha Rathas card sheet ([`docs/carving_cards/print_carving_cards.html`](carving_cards/print_carving_cards.html)) as optional visual reference (card classification is retired from active UI).

---

## 1. Step-by-Step 3-Minute Live Demo Flow

### `0:00 – 0:30` | Single-Site Ticketing, Multilingual QR & Zero-CDN WebXR Launch
- **Presenter Actions:**
  1. On `http://localhost:8000/ticket`, enter a juror's name, pick **English (`EN`)**, **Tamil (`TA`)**, or **Hindi (`HI`)**, and generate a single-site Pancha Rathas QR pass.
  2. Scan the QR code on an Android phone over LAN Wi-Fi (`https://<LAPTOP-B-IP>:8443`) OR switch immediately to the pre-opened laptop tab (`http://localhost:8000/app/?demo=1`).
- **What the Jury Sees:** Instant local QR generation (`qrcode.min.js`) with zero external CDNs, Draupadi Ratha welcome subtitle, language selector, and clean rear-camera WebXR viewport with **`3D VIEW`** as the primary dock action.
- **Exact Fallback (Hardware / Network Failure):**
  - *External internet blocked:* Works 100% offline over a local hotspot (all vendor JS/WASM/fonts + `45` EN/TA/HI MP3 clips are bundled).
  - *Phone HTTPS TLS warning / Wi-Fi issue:* Present directly from Chrome on Laptop B (`http://localhost:8000/app/?demo=1`).

---

### `0:30 – 1:10` | Interactive Unity Compound Kiosk <-> Phone Bidirectional Focus Sync
- **Presenter Actions:**
  1. On **Laptop A** (Unity Kiosk), orbit around the Pancha Rathas compound (`5` OSM-placed rathas + stylised `Lion`, `Elephant`, and `Nandi?`), click **`5. Dharmaraja Ratha (OSM)`** in the sidebar (or click the Dharmaraja mesh in the 3D scene). Point out **Laptop B / Phone** automatically jumping to Stop 5 (`Dharmaraja Ratha`) within `1.5 s` via `GET/POST /api/site/focus` with **no loopback echo**.
  2. Now on **Phone / WebXR**, tap **`I'M HERE`** on Stop 1 (**Draupadi Ratha**) or tap **`NEXT`** in the bottom dock -> **Laptop A** smoothly orbits and flies directly to Draupadi Ratha (`Lion` at its base), updates the side panel with 3 sourced Wikipedia facts, `"Samrajclicks (CC BY-SA 4.0)"` Wikimedia photo, source link button, and `"Stylised model by Team Lunar Aurora, not survey-accurate"`.
  3. Toggle **`3D GUIDE`** on the phone (`EN/TA/HI` audio + synced `#yt-subtitle-box`) and tap **`RIDDLE`** (`+45 XP`), explicitly noting Nandi's placement is marked **`UNVERIFIED`** where Wikipedia articles disagree.
- **Exact Fallback (Hardware / Network Failure):**
  - *LAN drops between Laptop A and Laptop B:* Unity switches to **`SERVER OFFLINE (LOCAL MODE)`** while orbit, `[1–8]` fly-to buttons, NOAA sunset lighting, and photo panels remain 100% interactive locally.
  - *Location permission denied:* Progression relies on tap / `I'M HERE` / `NEXT` / Kiosk sync; `120 m` geofence check is completely optional (`NOT FIELD-TESTED`).

---

### `1:10 – 1:50` | Illustrative NOAA Sun Lighting & Shadows (Shared Sun Geometry)
- **Presenter Actions:**
  1. On **Laptop A**, scrub the **Illustrative NOAA Sun Indicator** time slider from **`12:00`** (`Elev 55.2° | Azim 173.3°`) to **`17:15 Sunset`** (`Elev 9.1° | Azim 245.0°`) for **`2027-01-11`**.
  2. In parallel on Phone WebXR, tap **`SUN`** to scrub the same compound SVG compass.
- **What the Jury Sees:** Real-time warm golden directional shadows stretching northeast across the compound ground and monuments, explicitly labeled **`(illustrative only)`** with zero fabricated route heat-savings or walk-time claims.
- **Exact Fallback (Hardware / Network Failure):**
  - *Backend offline:* `KioskNoaaLightingController.cs` computes the identical NOAA equations locally in C#.

---

### `1:50 – 2:30` | Stop-Level **`3D VIEW`**, Offline Q&A & PDF Travel Journal
- **Presenter Actions:**
  1. Tap **`3D VIEW`** (`#btn-inspect-3d`) in Phone WebXR across stops (`draupadi_ratha.glb`, `arjuna_ratha.glb`, `elephant.glb` shown beside Nakula-Sahadeva with placement note, `bhima_ratha.glb`, `dharmaraja_ratha.glb`) and slide between **`Wireframe`** and **`Solid`**. State transparently that tabletop carving-card CV is retired from the active UI because physical cards were not filmed (the `train_classifier.py` pipeline remains an untrained prototype behind `?vision=1`).
  2. Tap **`ASK`** -> `"Who built Pancha Rathas?"` (`2.5 s` timeout triggers `OFFLINE_QA_BANK`), tap **`SNAP`**, then **`End` -> `Download PDF Travel Journal`**.
- **Exact Fallback (Hardware / Network Failure):**
  - *No `GROQ_API_KEY` or webcam unavailable:* Offline Q&A + cached MP3 playback + PDF export run identically without external API keys.

---

### `2:30 – 3:00` | Honest Engineering Limitations Disclosure
- **Presenter Actions:**
  1. Point out live telemetry on Unity's top bar (`~1.2 ms` mean / `1.53 ms` P95 in `-windowed 1600x900` on `RTX 5060 Ti`).
  2. Disclose limitations clearly referencing [`docs/known_limitations.md`](known_limitations.md) & [`docs/phase1_deviation_note.md`](phase1_deviation_note.md): **`No-SRD simulation mode`** pending Sony ELF-SR1 SDK, untrained card vision retired from demo, stylised procedural geometry (`53,173` tris) with open sand horizon, GPS EXIF geotags not built in PDF photos, and real smartphone hardware checks pending in [`docs/device_test_checklist.md`](device_test_checklist.md).

---

## 2. 60-Second Pre-Recorded Backup Video Plan

Record one `1080p @ 30fps` screen + camera MP4 (`backup_demo_60s.mp4`, stored locally outside git) **before** judging in case venue Wi-Fi or laptops fail:

| Segment | Content to Capture | Spoken Focus |
| :---: | :--- | :--- |
| **`0:00 – 0:12`** | Issue pass on `/ticket`, launch WebXR (`/app/?demo=1`) showing zero external CDNs & `3D VIEW` primary button. | Single-site Pancha Rathas pass & offline WebXR stack. |
| **`0:12 – 0:28`** | Side-by-side Laptop A (Unity) & Laptop B (WebXR): click Dharmaraja on Unity -> phone jumps to Stop 5; click `I'M HERE` on Draupadi -> Unity flies to Stop 1. | Two-laptop LAN focus sync with echo suppression & offline badge. |
| **`0:28 – 0:42`** | Drag Unity NOAA time slider `12:00 -> 17:15 Sunset`, show stretched compound shadows alongside WebXR **`SUN`** compass. | Illustrative NOAA solar indicator (`12.6090° N, 80.1896° E`). |
| **`0:42 – 0:52`** | Phone **`3D VIEW`** slider (`draupadi_ratha.glb` -> `dharmaraja_ratha.glb`), offline **`ASK`**, **`SNAP`**, PDF Travel Journal. | Stylised Draco 3D inspection, offline failover & PDF summary. |
| **`0:52 – 0:60`** | Show Unity GPU FPS readout & honest labels (`No-SRD simulation mode`, `Stylised model`, `UNVERIFIED` Nandi disclosure). | Engineering rigor & honest limitations disclosure. |
