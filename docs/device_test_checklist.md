# Android Phone & Field Site Check (`NEEDS DEVICE TEST`)

All hardware/field test results remain **blank (`[ ]` / empty cells)** until Team Lunar Aurora runs these checks on **two physical Android phones** over LAN HTTPS (`https://<LAN-IP>:8443`) and onsite inside the **Pancha Rathas** compound (`way/103082949`, Mahabalipuram).

> **Do NOT pre-fill, estimate, or copy desktop values into these blanks.**

---

## 1. Pre-Flight Setup (Server + Two Android Chrome Devices)
- [ ] Start backend from `src/backend/`: `python generate_ssl_certs.py --ip <LAN_IP> && python start_servers.py`
- [ ] Confirm both phones sit on the same LAN / mobile hotspot as the host laptop.
- [ ] Phone A & Phone B models / Android & Chrome versions recorded below:
  - **Phone A (Model / OS / Chrome):** `____________________`
  - **Phone B (Model / OS / Chrome):** `____________________`
  - **LAN IP & Port Tested:** `https://____________________:8443`

---

## 2. Core Functional Checklist (Phone A & Phone B Over HTTPS `:8443`)

| Check Item | Phone A Pass/Fail | Phone B Pass/Fail | Observed Notes / Issues |
| :--- | :---: | :---: | :--- |
| **QR Scan -> LAN HTTPS TLS Accept -> App Interactive (`QR-to-AR` stopwatch)** | `___` (`_____ ms`) | `___` (`_____ ms`) | |
| **Camera Permission & Live Rear Camera Feed (`getUserMedia`)** | | | |
| **GPS Permission Denied Test: App Remains 100% Usable via `I'M HERE` & `NEXT`** | | | |
| **Manual Check-In Button (`I'M HERE`) Updates Stop (`1/5` to `5/5`) & XP** | | | |
| **Demo Mode Toggle (`?demo=1` or triple-tap GPS pill) & `1–5` Inspection** | | | |
| **3D Draco `.glb` Display Across All 5 Stops (`Draupadi`, `Arjuna`, `Nakula-S./Elephant`, `Bhima`, `Dharmaraja`) + Labels (`stylised` / `Not survey-accurate`)** | | | |
| **Facts Only Fallback (`Stop 2 Arjuna Ratha` & `Stop 3 Nakula Sahadeva Ratha`)** | | | |
| **Corner Avatar Toggle (`3D GUIDE`) & Binaural WebAudio (`DeviceOrientationEvent`)** | | | |
| **EN / TA / HI Narration Playback + Subtitles (`#yt-subtitle-box`)** | | | |
| **HUD FPS Counter (`hud-fps-counter`) Sustained Frame Rate While Moving** | `____ FPS` | `____ FPS` | |
| **Watermark Photo Snapshot (`SNAP`) + PDF Travel Journal Export (`POST /journal`)** | | | |
| **Trained Vision Classifier (`SCAN RELIC` Latency & Accuracy — once `model.json` installed)** | `____ ms` | `____ ms` | |

---

## 3. Stopwatch QR-to-AR Launch Timing (`qr_to_ar_launch_ms`)

Start stopwatch at QR camera scan tap on `/ticket` or `/qr`; stop when rear camera feed + Stop 1 (`Draupadi Ratha`) HUD are interactive (note cold first-time TLS prompt vs repeat visit):

| Trial | Device | Cold TLS vs Repeat Visit | Measured Time (`ms`) |
| :---: | :--- | :--- | :---: |
| `1` | Phone A | | |
| `2` | Phone A | | |
| `3` | Phone B | | |
| `4` | Phone B | | |

---

## 4. Optional Site-Level 120 m Compound Check (`NOT FIELD-TESTED`)

Per-stop GPS geofence radii are retired; only ONE optional site-level check (`120.0 m` around compound centroid `12.6089511° N, 80.1895901° E`, OpenStreetMap `way/103082949`) is active. Verify inside the Pancha Rathas ticketed enclosure and well outside (`> 150 m` away):

| Test Location | Android GPS Accuracy (`± m`) | Reported Distance from Centroid (`m`) | Shows `"You appear to be at the Pancha Rathas (NOT FIELD-TESTED)"`? (`Y/N`) |
| :--- | :---: | :---: | :---: |
| **Inside Pancha Rathas compound (e.g. near Draupadi / Dharmaraja Ratha)** | | | |
| **Outside site (`> 150 m` outside northern gate)** | | | |

---

## 5. Companion Hardware / KPI Sign-Off Table (Matches `benchmark_kpis.py` Placeholders)

- `mobile_fps` (Android Chrome): `________________` (`NEEDS DEVICE TEST`)
- `qr_to_ar_launch_ms` (Android Chrome): `________________` (`NEEDS DEVICE TEST`)
- `vision_on_device_ms` (`TF.js MobileNetV2`, after card training): `________________` (`NEEDS DEVICE TEST`)
- `unity_frame_time_ms` (Sony ELF-SR1 4K Display): `________________` (`NEEDS DEVICE TEST`)
