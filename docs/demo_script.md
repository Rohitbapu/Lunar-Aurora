# 3-Minute Live Jury Demo Script & Backup Video Plan (`docs/demo_script.md`)

**Total Live Duration:** `3:00` (`180 seconds`)  
**Site:** Pancha Rathas Monolithic Complex, Mahabalipuram (Single-Site UNESCO Monument Guide)

**Pre-Demo Check (2 minutes before jury arrives):**
1. From [`src/backend/`](../src/backend/), run `python generate_ssl_certs.py --ip <LAN_IP> && python start_servers.py` (starts HTTP `:8000` & self-signed LAN HTTPS `:8443`).
2. Launch Unity standalone kiosk on Windows once built on a licensed Unity `6000.6.9f1` host (`.\LunarAurora_Kiosk.exe -windowed` on single-screen laptops, or `3840x2160` fullscreen + secondary operator display), confirming **`No-SRD simulation mode`** and **`ONLINE NOAA`** appear on **`Operator HUD (second display)`**.
3. Place the printed matte A4 Pancha Rathas carving cards ([`docs/carving_cards/print_carving_cards.html`](carving_cards/print_carving_cards.html)) on the table and pre-open two browser tabs: `http://localhost:8000/ticket` and `https://localhost:8443/app/?demo=1`.

---

## 1. Step-by-Step 3-Minute Live Demo Flow

### `0:00 – 0:30` | Single-Site Ticketing, Multilingual QR & Zero-CDN WebXR Launch
- **Presenter Actions:**
  1. On `http://localhost:8000/ticket`, enter a juror's name, choose **English (`EN`)**, **Tamil (`TA`)**, or **Hindi (`HI`)**, and generate a single-site Pancha Rathas pass.
  2. Scan the QR code on an Android phone over LAN Wi-Fi (`https://<LAN-IP>:8443`) OR switch immediately to the pre-opened laptop tab (`https://localhost:8443/app/?demo=1`).
- **What the Jury Sees:** Instant local QR generation (`qrcode.min.js`) with zero external CDNs, personalized Draupadi Ratha northern-gate welcome banner, language selector (`EN`/`TA`/`HI`), and unobstructed rear camera viewport.
- **Exact Fallback (Hardware / Network Failure):**
  - *External internet blocked:* Operates 100% offline over a local laptop Wi-Fi hotspot (all JS/WASM/fonts + `45` EN/TA/HI MP3 clips are self-hosted).
  - *Self-signed LAN HTTPS warning or Wi-Fi hiccup:* Switch directly to the laptop Chrome tab (`http://localhost:8000/app/?demo=1`).

---

### `0:30 – 1:10` | Indoor `DEMO MODE`, 5-Stop Sequence, **`I'M HERE`**, Audio & **`3D GUIDE`**
- **Presenter Actions:**
  1. Point out **`DEMO MODE (±2.5m)`** and the 5 monument buttons (`1 Draupadi`, `2 Arjuna`, `3 Nakula-Sahadeva`, `4 Bhima`, `5 Dharmaraja`).
  2. Tap `2 Arjuna` and **`I'M HERE`** in the bottom dock (or the check-in buttons inside the Compound Map), noting that GPS is completely optional (`120 m` site check is **`NOT FIELD-TESTED`**; the small compound advances by tap, **`I'M HERE`**, or card scan).
  3. Toggle **`3D GUIDE`** (top-right pill) and tap **`RIDDLE`** (`+45 XP`), playing EN/TA/HI audio + live subtitles. Mention that Wikipedia sources disagree on the Nandi monolith's placement (`UNVERIFIED`).
- **What the Jury Sees:** Stop progression (`Stop 1/5` to `5/5`) with straight-line distance estimates (`6.3 m` to `18.5 m`), XP updates, corner wireframe avatar pulsing with speech, and `#yt-subtitle-box` synced captions.
- **Exact Fallback (Hardware / Network Failure):**
  - *Location permission denied:* App continues seamlessly with zero modal blocks; tap **`I'M HERE`** or **`NEXT`**.
  - *No `GROQ_API_KEY` or audio muted:* Tap **`ASK`** -> `"Who built Pancha Rathas?"`; backend trips its `2.5s` timeout into `OFFLINE_QA_BANK` and displays full subtitles visually.

---

### `1:10 – 1:50` | Compound Map & **Illustrative NOAA Solar Indicator**
- **Presenter Actions:**
  1. Open the Compound Map (top HUD map icon) or tap **`SUN`** in the bottom dock.
  2. Set date to **`2027-01-11`** and scrub the IST hour slider from **`09:00` -> `12:00` -> `16:00`**.
- **What the Jury Sees:** Auto-framed SVG layout of all 5 OSM building centroids (`way/576022681` to `way/576022688`), live yellow position beacon, rotating solar azimuth compass vector, and NOAA elevation/azimuth readings (`30.75° -> 55.23° -> 25.23°`; `125.36° -> 173.33° -> 238.13°`) explicitly labeled **illustrative sun-position indicator only** (no walk-time or heat-savings percentages).
- **Exact Fallback (Hardware / Network Failure):**
  - *Webcam unavailable:* Compound map, straight-line sequence edges, NOAA slider, and check-in grid work completely independently of camera hardware.

---

### `1:50 – 2:30` | Honest Card Scanning (`SCAN RELIC`), Draco `.glb` Models & PDF Travel Journal
- **Presenter Actions:**
  1. Show a printed Pancha Rathas matte card (`DR-01`, `EL-01`, `BH-01`, `DH-01`; held-out `H` cards kept separate for evaluation) and tap **`SCAN RELIC`**.
  2. State transparently if `model.json` is not trained yet: HUD displays **`"Vision model not installed"`** and never guesses.
  3. Inspect 3D via **`Photo + Facts`** across all 5 stops (`Draupadi -> draupadi_ratha.glb`, `Arjuna -> arjuna_ratha.glb`, `Nakula-Sahadeva -> elephant.glb` with explicit Wikipedia placement disclosure noting the model shows the adjacent elephant, `Bhima -> bhima_ratha.glb`, `Dharmaraja -> dharmaraja_ratha.glb`), showing **`"Model by Team Lunar Aurora - stylised"`** and **`"Not a survey-accurate reconstruction."`** plus Wireframe/Solid cross-fade (`Grand_Solstice_Sun_Temple.glb` hidden everywhere).
  4. Tap **`SNAP`**, then **`End` -> `Download PDF Travel Journal`**.
- **What the Jury Sees:** Verified Draco `.glb` geometry decoded offline (`1,448–9,768` tris) for every stop independent of vision classes, honest attribution/placement notes, watermarked capture, and instant `.pdf` souvenir (`fpdf2`).
- **Exact Fallback (Hardware / Network Failure):**
  - *Glare / camera denied indoors:* Present the physical A4 cards (noting credit/CC BY-SA attribution backs) while using Demo Drawer buttons and downloading the PDF journal directly.

---

### `2:30 – 3:00` | Unity 6 Tabletop Kiosk (**`No-SRD simulation mode`**) & Limitations Disclosure
- **Presenter Actions:**
  1. Switch to `LunarAurora_Kiosk.exe -windowed` (when built on a licensed Unity host).
  2. Press keys `1`–`5` to inspect the 5 procedural **`"Illustrative model"`** Pancha Rathas structures (`Draupadi`, `Arjuna`, `Nakula Sahadeva`, `Bhima`, `Dharmaraja`), press `E` to explode `Dharmaraja Ratha`, and scrub the **NOAA Date & IST Hour** slider to rotate `SolsticeSunLight` in sync with WebXR.
  3. Close transparently with [`docs/known_limitations.md`](known_limitations.md): **`No-SRD simulation mode`** until Sony plugin + hardware (`SRDISPLAY_SDK_PRESENT` undefined), untrained classifier awaiting `data/cards/` capture, `APPROXIMATE` model proportions, and pending Android field metrics in [`docs/device_test_checklist.md`](device_test_checklist.md).
- **Exact Fallback (Hardware / Network Failure):**
  - *Backend offline:* Kiosk transitions to `SERVER OFFLINE - STANDBY` while `[1-5]` model switching, `E` explode, and orbit keep working.
  - *Venue PC lacks Unity executable build (unlicensed build host):* Show the compiled C# kiosk architecture alongside Chrome WebXR Draco 3D inspection cleanly.

---

## 2. 60-Second Pre-Recorded Backup Video Plan

Record one `1080p @ 30fps` screen + camera MP4 (`backup_demo_60s.mp4`, stored locally outside git) **before** judging in case venue Wi-Fi or display hardware fails:

| Segment | Content to Capture | Spoken Focus |
| :---: | :--- | :--- |
| **`0:00 – 0:12`** | Issue a pass on `/ticket`, show Android Chrome opening `https://<LAN-IP>:8443/app/` with DevTools confirming zero external CDNs. | Single-site Pancha Rathas pass & offline WebXR stack. |
| **`0:12 – 0:26`** | Show `?demo=1` (`1 Draupadi`–`5 Dharmaraja`), tap **`I'M HERE`** & **`RIDDLE`** (`+45 XP`), toggle **`3D GUIDE`**, show EN/TA/HI subtitles. | Compact 5-stop guide without unreliable per-stop GPS geofences. |
| **`0:26 – 0:40`** | Open Compound Map & tap **`SUN`**, scrub **`2027-01-11`** (`09:00 -> 12:00 -> 16:00`) watching the illustrative solar azimuth compass & NOAA readouts update. | Transparent NOAA solar position indicator + ODbL centroids. |
| **`0:40 – 0:50`** | Show printed matte card sheet, `"Vision model not installed"` honesty, Draco `.glb` `"Model by Team Lunar Aurora - stylised"` inspection, **`SNAP`**, and PDF journal export. | Offline Draco 3D, Wikimedia/Wikipedia citations & honest fallbacks. |
| **`0:50 – 0:60`** | Show Unity Kiosk **`No-SRD simulation mode`**, `[1-5]` illustrative Pancha Rathas structures, and **`Operator HUD (second display)`**. | Dual-mode Unity 6 kiosk prepared for Sony ELF-SR1 plugin hookup. |
