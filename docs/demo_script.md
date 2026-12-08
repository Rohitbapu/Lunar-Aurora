# 3-Minute Live Jury Demo Script & Backup Video Plan (`docs/demo_script.md`)

**Total Live Duration:** `3:00` (`180 seconds`)  
**Site:** Pancha Rathas Monolithic Complex, Mahabalipuram (Single-Site UNESCO Monument Guide)

**Pre-Demo Check (2 minutes before jury arrives):**
1. **Laptop B (Backend + Phone WebXR Host):** From [`src/backend/`](../src/backend/), run `python generate_ssl_certs.py --ip <LAPTOP-B-IP> && python start_servers.py` (HTTP `:8000` for kiosk LAN sync + self-signed LAN HTTPS `:8443` for mobile WebXR).
2. **Laptop A (Unity 6 Kiosk Display):** Launch `LunarAurora_Kiosk.exe -backend http://<LAPTOP-B-IP>:8000` (pass `-windowed` during single-screen prep; `-4k-rt` on sub-4K panels if showcasing 4K supersampled rendering), confirming **`No-SRD sim`**, **`LAN SYNC: ONLINE`** with clock timestamp, and **`ONLINE NOAA`** in the top bar.
3. Pre-open two browser tabs on Laptop B (`http://localhost:8000/ticket` and `http://localhost:8000/app/?demo=1`) showing clickable overview pins (`Lion`, `Elephant`, `NANDI? (UNVERIFIED)`).

---

## 1. Step-by-Step 3-Minute Live Demo Flow

### `0:00 – 0:30` | Single-Site Ticketing, Multilingual QR (`EN/TA/HI`) & WebXR Launch
- **Presenter Actions:**
  1. On `http://localhost:8000/ticket`, issue a single-site Pancha Rathas QR pass in **English (`EN`)**, **Tamil (`TA`)**, or **Hindi (`HI`)** (noting that spoken MP3 clips and `#yt-subtitle-box` captions now match word-for-word in all 3 languages).
  2. Open on Android Chrome (`https://<LAPTOP-B-IP>:8443`) OR switch cleanly to the pre-opened tab (`http://localhost:8000/app/?demo=1`).
- **What the Jury Sees:** Zero-CDN local QR launch, DRAUPADI welcome narration & matching language subtitles, and **`3D VIEW`** as the primary dock button.
- **Exact Fallback:** If phone LAN TLS/Wi-Fi glitches, stay cleanly on Laptop B Chrome (`http://localhost:8000/app/?demo=1`).

---

### `0:30 – 1:15` | Unity Guided Tour, Clickable Pins & Bidirectional Two-Laptop Sync
- **Presenter Actions:**
  1. On **Laptop A**, point out the **OSM `way/103082949` perimeter fence**, stylised coastal casuarina grove, and clickable 3D pins (`Lion`, `Elephant`, `NANDI? (UNVERIFIED)`).
  2. Press **`GUIDED TOUR [T]`** on Unity: the camera smoothly flies `1 -> 2 -> ...` across stops, displaying the centered `GUIDED TOUR` banner and **driving Phone WebXR (`Laptop B`) narration in sync**. Cancel anytime with **`Escape`** or clicking a monument.
  3. On **Phone / WebXR**, tap **`I'M HERE`** on Stop 5 (**Dharmaraja Ratha**) or **`NEXT`**: **Laptop A** immediately flies to Dharmaraja showing its Wikimedia card (`Shankarguru08 CC BY-SA 4.0`), seamless bedrock terrain, `UNVERIFIED` Nandi disclosure, and updated `LAN SYNC: ONLINE (seq ... • phone • HH:mm:ss)`.
- **Exact Fallback:** If Wi-Fi drops, show Unity's **`LAN SYNC: OFFLINE (Local Mode)`** badge keeping `[1–8]`, orbit, `30 s` idle attract orbit, and NOAA sun slider interactive cleanly.

---

### `1:15 – 1:50` | Illustrative NOAA Sunset Lighting & Soft Shadows Shared Across Devices
- **Presenter Actions:**
  1. Scrub the **Illustrative NOAA Sun Indicator** on Unity from **`12:00`** (`Elev 55.2° | Azim 173.3°`) to **`17:15 Sunset`** (`Elev 9.1° | Azim 245.0°`) for **`2027-01-11`**.
  2. Toggle **`SUN`** on WebXR to confirm matching elevation & azimuth angles.
- **What the Jury Sees:** Long golden shadows sweeping NE across the compound plinths, fence posts, and far dunes, framed through Unity `ACES` Color Grading + soft AO, transparently labelled `(illustrative only)`.

---

### `1:50 – 2:30` | Stop-Level **`3D VIEW`**, Offline Q&A & Optional-Geotag PDF Journal
- **Presenter Actions:**
  1. Tap **`3D VIEW`** on Phone WebXR to inspect the procedural Draco `.glb` models (`"Model by Team Lunar Aurora - stylised"` / Wireframe-to-Solid slider). Mention transparently that tabletop card CV is retired from active UI behind `?vision=1` (`model.json` not trained).
  2. Tap **`ASK`** (`OFFLINE_QA_BANK` fallback), tap **`SNAP`** (noting optional GPS EXIF geotag when location is granted, omitted cleanly when denied), then **`End` -> `Download PDF Travel Journal`**.

---

### `2:30 – 3:00` | Honest Engineering Benchmarks & Limitations
- **Presenter Actions:** Point to Unity's live GPU counter (`~2.67 ms` mean at `1080p` fullscreen / `~9.98 ms` mean at `3840x2160` 4K-RT on `RTX 5060 Ti`), [`docs/known_limitations.md`](known_limitations.md), and [`docs/ax.md`](ax.md): `No-SRD simulation mode`, `tools/matlab/solar_position_check.m` (`NOT RUN`), stylised procedural silhouettes, and real Android field checks pending in [`docs/device_test_checklist.md`](device_test_checklist.md).

---

## 2. 60-Second Pre-Recorded Backup Video Plan
1. **`0:00 – 0:12`:** Issue Tamil (`TA`) QR pass on `/ticket`, open WebXR `/app/?demo=1` showing matching Tamil subtitles + **`3D VIEW`**.
2. **`0:12 – 0:30`:** Split-screen Laptop A + Laptop B: click `GUIDED TOUR [T]` -> Arjuna flies & phone narrates; tap Stop 5 on phone -> Unity flies to Dharmaraja (`LAN SYNC` timestamp updates).
3. **`0:30 – 0:44`:** Drag Unity NOAA slider `12:00 -> 17:15 Sunset` showing stretched fence & temple shadows.
4. **`0:44 – 0:54`:** Mobile **`3D VIEW`** + offline **`ASK`** + **`SNAP`** + PDF Travel Journal download.
5. **`0:54 – 0:60`:** Disclose `No-SRD simulation mode`, retired card classifier, `UNVERIFIED` Nandi placement, and `RTX 5060 Ti` timings.
