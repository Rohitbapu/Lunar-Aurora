# Android Phone & Two-Laptop Field Check (`NEEDS DEVICE TEST`)

All physical hardware/field checks remain **blank (`[ ]` / empty cells)** until Team Lunar Aurora runs these verification steps on **two physical Android phones** over LAN HTTPS (`https://<LAPTOP-B-IP>:8443`) + **two laptops (Laptop A Unity Kiosk + Laptop B Backend/Phone)** and onsite inside **Pancha Rathas** (`way/103082949`, Mahabalipuram).

> **Do NOT pre-fill, estimate, or copy desktop values into these blanks.** *(Desktop RTX 5060 Ti `1600x900` windowed Unity frame time is reported separately in `docs/ax.md`; Sony ELF-SR1 `3840x2160` stereo frame time remains `MEASURE ON DEVICE`.)*

---

## 1. Pre-Flight Setup (Two-Laptop LAN + Two Android Chrome Devices)
- [ ] **Laptop B (Backend Host):** From `src/backend/`, run `python generate_ssl_certs.py --ip <LAPTOP-B-IP> && python start_servers.py`
- [ ] **Laptop A (Unity Kiosk):** Run `.\LunarAurora_Kiosk.exe -windowed -backend http://<LAPTOP-B-IP>:8000`
- [ ] Confirm Laptop A and both phones sit on the same LAN / mobile hotspot as Laptop B.
- [ ] Hardware & OS details recorded below:
  - **Phone A (Model / OS / Chrome):** `____________________`
  - **Phone B (Model / OS / Chrome):** `____________________`
  - **Laptop B LAN URL Tested:** `https://____________________:8443`

---

## 2. Core Functional Checklist (Phone A & Phone B + Unity Kiosk Sync)

| Check Item | Phone A Pass/Fail | Phone B Pass/Fail | Observed Notes / Issues |
| :--- | :---: | :---: | :--- |
| **QR Scan -> LAN HTTPS TLS Accept -> App Interactive (`QR-to-AR` stopwatch)** | `___` (`_____ ms`) | `___` (`_____ ms`) | |
| **Camera Permission & Live Rear Camera Feed (`getUserMedia`)** | | | |
| **GPS Permission Denied Test: App Remains 100% Usable via `I'M HERE` & `NEXT`** | | | |
| **Two-Laptop Focus Sync (Phone `I'M HERE` / `NEXT` drives Unity Kiosk -> Kiosk click updates Phone without echo loop)** | | | |
| **Unity Kiosk Offline Fallback (`SERVER OFFLINE (LOCAL MODE)` banner when Laptop B unreachable)** | | | |
| **Bottom Dock Shows `3D VIEW` (`SCAN RELIC` hidden unless `?vision=1`)** | | | |
| **`3D VIEW` Draco `.glb` Display Across All 5 Stops (`Draupadi`, `Arjuna`, `Nakula-S./Elephant`, `Bhima`, `Dharmaraja`) + Labels (`stylised`)** | | | |
| **Corner Avatar Toggle (`3D GUIDE`) & Binaural WebAudio (`DeviceOrientationEvent`)** | | | |
| **EN / TA / HI Narration Playback + Subtitles (`#yt-subtitle-box`)** | | | |
| **HUD FPS Counter (`hud-fps-counter`) Sustained Frame Rate While Moving** | `____ FPS` | `____ FPS` | |
| **Watermark Photo Snapshot (`SNAP`) + PDF Travel Journal Export (`POST /journal`)** | | | |
| **Optional Prototyped Card Classifier (`?vision=1`, ONLY after `model.json` trained)** | `____ ms` | `____ ms` | |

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

## 5. Companion Hardware / KPI Sign-Off Table (`benchmark_kpis.py` Placeholders)

- `mobile_fps` (Android Chrome): `________________` (`NEEDS DEVICE TEST`)
- `qr_to_ar_launch_ms` (Android Chrome): `________________` (`NEEDS DEVICE TEST`)
- `vision_on_device_ms` (`TF.js MobileNetV2`, if `model.json` later trained): `________________` (`NEEDS DEVICE TEST`)
- `unity_frame_time_ms` (Sony ELF-SR1 `3840x2160` Stereoscopic Display): `________________` (`NEEDS DEVICE TEST` — *desktop `1600x900` No-SRD windowed measured `1.20 ms` mean / `1.53 ms` P95 on RTX 5060 Ti*)
