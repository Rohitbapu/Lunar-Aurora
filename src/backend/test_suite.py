import io
import math
import base64
from urllib.parse import urlparse, parse_qs
from PIL import Image
from fastapi.testclient import TestClient
from app.main import app
from init_db import seed_database


def _make_sample_jpeg_b64() -> str:
    buf = io.BytesIO()
    Image.new("RGB", (64, 48), color=(14, 42, 68)).save(buf, format="JPEG")
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


TINY_JPEG_B64 = _make_sample_jpeg_b64()

PANCHA_CARD_CLASSES = [
    "draupadi_ratha",
    "elephant",
    "bhima_ratha",
    "dharmaraja_ratha",
]


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * r * math.asin(math.sqrt(a))


def run_tests():
    seed_database(force_reset=True)
    client = TestClient(app)

    print("1. Testing Root, Health, Favicon & Pancha Rathas Overview:")
    assert client.get("/").status_code == 200
    assert client.get("/health").status_code == 200
    assert client.get("/favicon.ico").status_code == 200
    ov = client.get("/api/site/overview")
    assert ov.status_code == 200 and "Pancha Rathas" in ov.json()["site_name"]
    nodes = ov.json()["nodes"]
    edges = ov.json()["edges"]
    assert len(nodes) == 5 and len(edges) == 4
    assert all("OpenStreetMap" in (n.get("coordinate_source") or "") for n in nodes)
    assert all("arrival_radius_m" not in n for n in nodes)
    assert all("Straight-line" in (e.get("distance_source") or "") for e in edges)
    assert all(n.get("model_asset_url") is None for n in nodes)
    avail_models = ov.json().get("available_class_models", {})
    avail_stop_models = ov.json().get("available_stop_models", {})
    assert "Grand_Solstice_Sun_Temple" not in str(avail_models) and "Grand_Solstice_Sun_Temple" not in str(avail_stop_models)
    assert set(avail_models.keys()) == {"draupadi_ratha", "elephant", "bhima_ratha", "dharmaraja_ratha"}
    assert avail_stop_models == {
        "draupadi_ratha": "/app/assets/models/draupadi_ratha.glb",
        "arjuna_ratha": "/app/assets/models/arjuna_ratha.glb",
        "nakula_sahadeva_ratha": "/app/assets/models/elephant.glb",
        "bhima_ratha": "/app/assets/models/bhima_ratha.glb",
        "dharmaraja_ratha": "/app/assets/models/dharmaraja_ratha.glb",
    }

    geo = ov.json().get("site_geofence")
    assert geo is not None and geo["radius_m"] == 120.0
    assert geo["status"] == "NOT FIELD-TESTED"
    assert geo["message"] == "You appear to be at the Pancha Rathas"
    print("   -> OK (5 OSM monument centroids, 4 straight-line edges, 120m site geofence verified)")

    print("2. Testing Ticketing Counter Portal & URL-Encoded QR URL (EN/TA/HI):")
    r_ticket_page = client.get("/ticket")
    assert r_ticket_page.status_code == 200 and "Pancha Rathas" in r_ticket_page.text
    r_create_ticket = client.post("/api/ticket/create", json={"customer_name": "Priya Patel", "preferred_language": "en"})
    assert r_create_ticket.status_code == 200
    ticket_data = r_create_ticket.json()
    parsed = parse_qs(urlparse(ticket_data["https_url"]).query)
    assert parsed["name"][0] == "Priya Patel"
    print(f"   -> OK (Ticket #{ticket_data['ticket_id']})")

    print("3. Testing Personalized Session Start (Stop 1 Draupadi Ratha), Riddle & Audio Failsafe:")
    session_id = ticket_data["session_id"]
    r_start = client.post("/api/session/start", json={"session_id": session_id, "customer_name": "Priya Patel", "generate_audio": True})
    assert r_start.status_code == 200
    sess = r_start.json()
    assert sess["current_step"] == 1
    assert "Draupadi Ratha" in sess["current_stop"]["title"]
    assert "Pancha Rathas" in sess["current_stop"]["personalized_welcome"]
    assert sess["current_stop"]["source"].startswith("https://")
    assert "walking_time_mins" not in sess["current_stop"]
    r_riddle = client.post("/api/session/riddle", json={
        "session_id": session_id,
        "step_number": 1,
        "answer": sess["current_stop"]["riddle"]["answer"]
    })
    assert r_riddle.status_code == 200 and r_riddle.json()["correct"] is True
    assert r_riddle.json()["xp_awarded"] == 45
    print("   -> OK (Session Start at Draupadi Ratha + Sourced Riddle +45 XP verified)")

    print("4. Testing Sequential Stop Order (Draupadi -> Arjuna -> Nakula-Sahadeva -> Bhima -> Dharmaraja):")
    expected_order = ["Draupadi Ratha", "Arjuna Ratha", "Nakula Sahadeva Ratha", "Bhima Ratha", "Dharmaraja Ratha"]
    assert expected_order[0] in sess["current_stop"]["title"]
    for idx in range(1, len(expected_order)):
        r_adv = client.post("/api/session/advance", json={"session_id": session_id})
        assert r_adv.status_code == 200
        adv = r_adv.json()
        assert adv["current_step"] == idx + 1
        assert expected_order[idx] in adv["stop"]["title"]
        assert adv["stop"]["source"].startswith("https://")
        assert adv["stop"]["audio_url"].startswith("/static/audio")
        if idx in (1, 2):  # Arjuna (Stop 2) and Nakula-Sahadeva (Stop 3) have no card assigned
            assert adv["stop"]["target_relic_code"] is None
        if idx in (1, 4):  # Nandi placement UNVERIFIED disclosure on Arjuna & Dharmaraja
            assert "UNVERIFIED" in adv["stop"]["personalized_welcome"]
    # Explicit failsafe timeout check: force <1ms timeout on unsaved phrase -> must fall back to /static/audio_cache/
    import asyncio
    from app.services.tts_service import tts_service
    fb_url = asyncio.run(tts_service.generate_speech("Unique timeout probe string 9999", "en", fallback_cache_key="stop_1", timeout_sec=0.0001))
    assert fb_url == "/static/audio_cache/stop_1_en.mp3", f"Expected precache fallback, got {fb_url}"
    print(f"   -> OK (5-stop sequence + cardless Arjuna/Nakula-Sahadeva + Nandi placement UNVERIFIED + timeout fallback='{fb_url}' checks passed)")

    print("5. Testing 5-Stop Blueprint Data, Manual I'M HERE & Single 120m Site Geofence:")
    r_bp = client.get(f"/api/session/{session_id}/blueprint")
    assert r_bp.status_code == 200 and r_bp.json()["total_steps"] == 5
    stops = r_bp.json()["stops"]
    assert all(s["source"] and s["source"].startswith("https://") for s in stops)
    assert all("arrival_radius_m" not in s and "walking_time_mins" not in s for s in stops)
    assert all(s["model_asset_url"] is None for s in stops)

    # Site-level 120m compound check (1 inside point, 1 outside point)
    m_per_deg_lat = 111320.0
    d_in = _haversine_m(geo["latitude"] + 50.0 / m_per_deg_lat, geo["longitude"], geo["latitude"], geo["longitude"])
    d_out = _haversine_m(geo["latitude"] + 200.0 / m_per_deg_lat, geo["longitude"], geo["latitude"], geo["longitude"])
    assert d_in <= geo["radius_m"] and d_out > geo["radius_m"]
    print(f"   Site Geofence Check: inside={d_in:.2f}m <= {geo['radius_m']}m ('{geo['message']}'), outside={d_out:.2f}m > {geo['radius_m']}m -> NONE")

    # Manual check-in to Stop 4 (Bhima Ratha) and back to Stop 5
    r_chk = client.post("/api/session/checkin", json={"session_id": session_id, "step_number": 4})
    assert r_chk.status_code == 200 and r_chk.json()["current_step"] == 4
    client.post("/api/session/checkin", json={"session_id": session_id, "step_number": 5})
    print("   -> OK (blueprint, manual I'M HERE check-in & 120m site check verified)")

    print("6. Testing Illustrative NOAA Solar Telemetry & Meeus Solar Position Equations:")
    r_tel = client.get("/api/site/telemetry?hour=12.0&date=2027-01-11")
    assert r_tel.status_code == 200
    tel = r_tel.json()
    assert tel["found"] is True
    assert tel["date"] == "2027-01-11"
    assert tel["solar_model"] == "NOAA General Solar Position Equations"
    assert tel["is_illustrative"] is True
    assert "heat_exposure_saved_pct" not in tel
    assert "shaded_path" not in tel and "shortest_path" not in tel

    noaa_ref = [
        (9.0, 30.68, 125.18),
        (12.0, 55.31, 173.07),
        (16.0, 25.40, 238.16),
    ]
    print("   Hour(IST) | NOAA Elev | Ref Elev | Diff  | NOAA Azim | Ref Azim | Diff  | Decl   | EoT(m) | HA")
    for h, ref_el, ref_az in noaa_ref:
        r_sol = client.get(f"/api/routing/solar-status?date=2027-01-11&hour={h}")
        assert r_sol.status_code == 200
        s = r_sol.json()
        el, az = s["solar_elevation_deg"], s["solar_azimuth_deg"]
        el_diff = abs(el - ref_el)
        az_diff = abs(az - ref_az)
        assert el_diff < 0.5 and az_diff < 0.5, f"Solar mismatch at {h}: {s}"
        print(
            f"   {h:9.1f} | {el:9.2f} | {ref_el:8.2f} | {el_diff:5.2f} | "
            f"{az:9.2f} | {ref_az:8.2f} | {az_diff:5.2f} | "
            f"{s['declination_deg']:6.2f} | {s['equation_of_time_min']:6.2f} | {s['hour_angle_deg']:6.2f}"
        )
    assert client.get("/api/routing/solar-status?date=invalid-date").status_code == 400
    print("   -> OK (illustrative NOAA indicator & Meeus comparison verified, no shade savings claimed)")

    print("7. Testing All 4 Pancha Rathas Card Classes, Scavenger Unlock & No-Guessing Check:")
    for card_cls in PANCHA_CARD_CLASSES:
        r_cls = client.post("/api/vision/identify", json={
            "detected_labels": [card_cls],
            "session_id": session_id,
            "language": "en"
        })
        assert r_cls.status_code == 200
        art = r_cls.json()["artifact"]
        assert art["code"] == card_cls and art["confidence_match"] is True
        assert art["source"] and art["source"].startswith("https://")
        assert art["image_url"] == f"/static/cards/{card_cls}__train_1.jpg"
        assert art["photo_source"] and art["photo_source"].startswith("https://commons.wikimedia.org/")
        r_img = client.get(art["image_url"])
        assert r_img.status_code == 200 and len(r_img.content) > 10000

    for invalid in ([], ["background"], ["shore_temple_vimana"]):
        r_empty = client.post("/api/vision/identify", json={
            "detected_labels": invalid,
            "current_step": 1,
            "session_id": session_id,
            "language": "en"
        })
        assert r_empty.status_code == 200
        assert r_empty.json()["artifact"]["confidence_match"] is False
        assert r_empty.json()["artifact"]["code"] == "unregistered_feature"
    print("   -> OK (4 card classes verified + background/empty/retired classes never match)")

    print("7b. Testing 5-Class Order Sync (carving_signatures.json, model_classes.json, train_classifier):")
    import json
    from pathlib import Path
    import train_classifier as tc

    vm_dir = Path(__file__).resolve().parent.parent / "frontend_webxr" / "assets" / "vision_model"
    sig_raw = json.loads((vm_dir / "carving_signatures.json").read_text(encoding="utf-8"))["classes"]
    sig_ids = [c["id"] for c in sorted(sig_raw, key=lambda x: x["class_index"])]
    mc_ids = json.loads((vm_dir / "model_classes.json").read_text(encoding="utf-8"))["classes"]
    ordered_ids = [c["id"] for c in tc.load_ordered_classes()]
    assert sig_ids == tc.EXPECTED_CLASSES
    assert mc_ids == tc.EXPECTED_CLASSES
    assert ordered_ids == tc.EXPECTED_CLASSES
    mismatch_failed = False
    try:
        import tempfile
        bad = ["background", "elephant", "draupadi_ratha", "bhima_ratha", "dharmaraja_ratha"]
        with tempfile.TemporaryDirectory() as td:
            tmp_mc = Path(td) / "model_classes.json"
            tmp_mc.write_text(json.dumps({"classes": bad}), encoding="utf-8")
            tc.load_ordered_classes(
                signatures_path=str(vm_dir / "carving_signatures.json"),
                model_classes_path=str(tmp_mc),
            )
    except ValueError as err:
        mismatch_failed = "mismatch" in str(err).lower()
    assert mismatch_failed is True, "train_classifier must fail loudly on class-order mismatch"
    # Verify dual held-out split keeps train-card sessions, (a) heldout session, and (b) heldout card disjoint
    fake_paths = []
    fake_labels = []
    fake_groups = []
    for cls_i, cls_id in enumerate(tc.EXPECTED_CLASSES):
        for s_name in ("session_01", "session_02", "session_03", "heldout"):
            fake_paths.append(f"data/cards/{cls_id}/{s_name}/frame_0000.jpg")
            fake_labels.append(cls_i)
            fake_groups.append(f"{cls_id}::{s_name}")
    tr_idx, sess_idx, card_idx = tc.split_by_capture_session(fake_paths, fake_labels, fake_groups, tc.EXPECTED_CLASSES)
    assert set(tr_idx).isdisjoint(set(sess_idx)) and set(tr_idx).isdisjoint(set(card_idx)) and set(sess_idx).isdisjoint(set(card_idx))
    assert len(card_idx) == len(tc.EXPECTED_CLASSES)
    print(f"   -> OK ({ordered_ids} synced + ValueError guard + dual held-out session/card split verified)")

    print("8. Testing Multilingual Chat & Offline Pancha Rathas Q&A Fallback:")
    r_chat = client.post("/api/chat", json={
        "message": "Who built the Pancha Rathas?",
        "customer_name": "Priya Patel",
        "current_step": 1,
        "session_id": session_id,
        "language": "en",
        "generate_audio": False
    })
    assert r_chat.status_code == 200
    assert "Pancha Rathas" in r_chat.json()["reply"]
    assert "en.wikipedia.org/wiki/Pancha_Rathas" in r_chat.json()["reply"]
    assert len(client.get(f"/api/session/{session_id}").json()["chat_history"]) >= 2
    print("   -> OK")

    print("9. Testing AR Memory Photo Snapshot (Optional Geotag + EXIF) & Single-Site PDF Travel Journal Export:")
    from PIL import Image
    from PIL.ExifTags import IFD
    r_photo = client.post(f"/api/tour/{session_id}/photo", json={
        "stop_step": 1,
        "stop_title": "Draupadi Ratha",
        "image_base64": TINY_JPEG_B64
    })
    assert r_photo.status_code == 200 and r_photo.json()["saved"] is True and r_photo.json()["geotagged"] is False

    r_geo = client.post(f"/api/tour/{session_id}/photo", json={
        "stop_step": 1,
        "stop_title": "Draupadi Ratha",
        "image_base64": TINY_JPEG_B64,
        "latitude": 12.6090056,
        "longitude": 80.1897208,
        "accuracy_m": 2.5,
        "geotag_source": "demo_osm_centroid"
    })
    assert r_geo.status_code == 200 and r_geo.json()["geotagged"] is True
    with Image.open(r_geo.json()["filepath"]) as gimg:
        gps_ifd = gimg.getexif().get_ifd(IFD.GPSInfo)
        assert gps_ifd and gps_ifd[1] == "N" and gps_ifd[3] == "E"

    # Verify Tamil & Hindi subtitles match spoken localized scripts across all 5 stops + farewell
    from app.services.localized_scripts import FAREWELL_MESSAGES, HINDI_STOP_SCRIPTS, TAMIL_STOP_SCRIPTS
    for lang_code, expected_map in (("ta", TAMIL_STOP_SCRIPTS), ("hi", HINDI_STOP_SCRIPTS)):
        rs_loc = client.post("/api/session/start", json={
            "customer_name": "Kavi",
            "preferred_language": lang_code,
            "generate_audio": False
        }).json()
        assert rs_loc["current_stop"]["personalized_welcome"] == expected_map[1]
        for st_num in range(1, 6):
            r_chk = client.post("/api/session/checkin", json={"session_id": rs_loc["session_id"], "step_number": st_num}).json()
            assert r_chk["stop"]["personalized_welcome"] == expected_map[st_num]
        r_loc_end = client.post("/api/session/end", json={"session_id": rs_loc["session_id"]}).json()
        assert r_loc_end["farewell_message"] == FAREWELL_MESSAGES[lang_code]

    r_end = client.post("/api/session/end", json={"session_id": session_id})
    assert r_end.status_code == 200 and r_end.json()["status"] == "completed"
    assert "4.13" not in r_end.json()["farewell_message"] and "trail" not in r_end.json()["farewell_message"].lower()
    r_pdf = client.post(f"/api/tour/{session_id}/journal", json={})
    assert r_pdf.status_code == 200
    assert r_pdf.headers["content-type"].startswith("application/pdf")
    assert r_pdf.content.startswith(b"%PDF")
    print(f"   -> OK (Optional EXIF GPS geotag + TA/HI 5-stop subtitle parity + PDF Journal {len(r_pdf.content)} B verified)")

    print("10. Testing LAN Focus Sync (GET/POST, Stop 1..5 Validation & Echo Suppression):")
    from app.routers.site import reset_focus_state_for_tests
    reset_focus_state_for_tests()

    f0 = client.get("/api/site/focus")
    assert f0.status_code == 200 and f0.json()["seq"] == 0 and f0.json()["stop_step"] == 1
    assert "updated_at" in f0.json() and f0.json()["source"] == "phone"

    # Invalid stop_step (<1, >5) and invalid source rejected cleanly
    assert client.post("/api/site/focus", json={"stop_step": 0, "source": "phone"}).status_code == 422
    assert client.post("/api/site/focus", json={"stop_step": 6, "source": "kiosk"}).status_code == 422
    assert client.post("/api/site/focus", json={"stop_step": 2, "source": "invalid_client"}).status_code == 422

    # Valid updates increment seq monotonically
    f1 = client.post("/api/site/focus", json={"stop_step": 4, "source": "phone"}).json()
    f2 = client.post("/api/site/focus", json={"stop_step": 2, "source": "kiosk"}).json()
    f3 = client.post("/api/site/focus", json={"stop_step": 2, "source": "phone"}).json()
    assert f1["seq"] == 1 and f1["stop_step"] == 4 and f1["source"] == "phone"
    assert f2["seq"] == 2 and f2["stop_step"] == 2 and f2["source"] == "kiosk"
    assert f3["seq"] == 3 and f3["stop_step"] == 2 and f3["source"] == "phone"
    assert client.get("/api/site/focus").json()["seq"] == 3

    # Verify phone & kiosk echo-suppression rule (ignore own source + stale seq; accept remote source only)
    def client_should_apply(local_role: str, last_seq: int, payload: dict):
        if payload["seq"] <= last_seq:
            return False, last_seq
        new_seq = payload["seq"]
        return (payload["source"] != local_role), new_seq

    apply_p_on_p, seq_p = client_should_apply("phone", 0, f1)
    assert apply_p_on_p is False and seq_p == 1, "Phone must ignore echo of its own POST"
    apply_p_on_k, seq_p = client_should_apply("phone", seq_p, f2)
    assert apply_p_on_k is True and seq_p == 2, "Phone must apply kiosk update with newer seq"
    apply_p_stale, _ = client_should_apply("phone", seq_p, f2)
    assert apply_p_stale is False, "Client must ignore duplicate/stale seq"
    apply_k_on_k, seq_k = client_should_apply("kiosk", 1, f2)
    assert apply_k_on_k is False and seq_k == 2, "Kiosk must ignore echo of its own POST"
    apply_k_on_p, seq_k = client_should_apply("kiosk", seq_k, f3)
    assert apply_k_on_p is True and seq_k == 3, "Kiosk must apply phone update with newer seq"

    reset_focus_state_for_tests()
    print("   -> OK (GET/POST /api/site/focus, 422 validation, monotonic seq, and bidirectional echo suppression verified)")

    print("\n[SUCCESS] ALL 11 PANCHA RATHAS SINGLE-SITE BACKEND TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
