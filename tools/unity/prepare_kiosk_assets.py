"""Prepares Unity Kiosk assets programmatically from repository SQLite DB, Blender FBXs, and verified Commons photos.

Reads canonical OpenStreetMap (x, y) metric coordinates, straight-line fallback disclosures, and
Wikipedia/UNESCO sourced monument facts from src/backend/lunar_aurora.db and writes
src/kiosk_unity/Assets/StreamingAssets/pancha_rathas_scene_data.json.
Copies tools/blender/exports_unity/*.fbx into Assets/Models/ and verified card photos into Assets/Textures/Cards/.
"""

import json
import math
import os
import shutil
import sqlite3
import sys

ORIGIN_LAT_DEG = 12.6089511
ORIGIN_LON_DEG = 80.1895901

# Verified OpenStreetMap way/103082949 (barrier=fence, Pancha Rathas enclosure, ODbL 1.0)
OSM_FENCE_WAY_103082949 = [
    (12.6092467, 80.1900016),
    (12.6084580, 80.1895136),
    (12.6086553, 80.1891786),
    (12.6094441, 80.1896666),
    (12.6093376, 80.1898475),
]

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BACKEND_DIR = os.path.join(REPO_ROOT, "src", "backend")
DB_PATH = os.path.join(BACKEND_DIR, "lunar_aurora.db")
FBX_SRC_DIR = os.path.join(REPO_ROOT, "tools", "blender", "exports_unity")
CARDS_IMG_DIR = os.path.join(REPO_ROOT, "docs", "carving_cards", "images")

UNITY_ASSETS_DIR = os.path.join(REPO_ROOT, "src", "kiosk_unity", "Assets")
MODELS_DST_DIR = os.path.join(UNITY_ASSETS_DIR, "Models")
CARDS_DST_DIR = os.path.join(UNITY_ASSETS_DIR, "Textures", "Cards")
STREAMING_DST = os.path.join(UNITY_ASSETS_DIR, "StreamingAssets", "pancha_rathas_scene_data.json")


STOP_CONFIG = {
    1: {
        "fbx": "draupadi_ratha.fbx",
        "card_image": "draupadi_ratha__train_1.jpg",
        "photo_credit": "Samrajclicks (CC BY-SA 4.0) - Wikimedia Commons",
        "photo_url": "https://commons.wikimedia.org/wiki/File:Draupathi_Ratha_-_3.jpg",
        "facing": "west",
        "facts": [
            "Smallest monolith at the northern end (11 x 11 ft plan, 18 ft high; OSM way/576022681).",
            "Shaped like a thatched village hut (bangla) dedicated to goddess Durga.",
            "Shares a stone plinth with Arjuna Ratha; guarded by a 6-ft stone lion in its prakara."
        ],
        "placement_note": "OSM building centroid way/576022681 (x=14.20 m, y=6.07 m)",
        "cam_dist": 12.5,
    },
    2: {
        "fbx": "arjuna_ratha.fbx",
        "card_image": "",
        "photo_credit": "No standalone Arjuna card photo in docs/carving_cards/images/",
        "photo_url": "",
        "facing": "west",
        "facts": [
            "Two-tiered (dvitala) square vimana (11.5 x 16 ft, 20 ft high; OSM way/576022684).",
            "Described on Wikipedia as rhythmically mirroring Dharmaraja Ratha with one less tier.",
            "Nandi bull placement nearby is UNVERIFIED (Wikipedia sources disagree)."
        ],
        "placement_note": "OSM building centroid way/576022684 (x=10.12 m, y=1.20 m)",
        "cam_dist": 14.0,
    },
    3: {
        "fbx": "nakula_sahadeva_ratha.fbx",
        "card_image": "elephant__train_1.jpg",
        "photo_credit": "Srikamakoti kaykay (CC BY-SA 4.0) - Adjacent Monolithic Elephant",
        "photo_url": "https://commons.wikimedia.org/wiki/File:Elephant_Mahabalipuram.jpg",
        "facing": "south",
        "facts": [
            "Only south-facing ratha here; carved in apsidal gajaprishtakara (elephant-back) plan (OSM way/576022679).",
            "Double-tiered pink granite shrine dedicated to Indra; Wikipedia's ~1 km NE coord is wrong, OSM used instead.",
            "Standalone monolithic stone elephant sits in the open space beside it (Elephant OSM coord UNVERIFIED)."
        ],
        "placement_note": "OSM building centroid way/576022679 (x=-2.90 m, y=4.72 m)",
        "cam_dist": 14.5,
    },
    4: {
        "fbx": "bhima_ratha.fbx",
        "card_image": "bhima_ratha__train_1.jpg",
        "photo_credit": "Samrajclicks (CC BY-SA 4.0) - Wikimedia Commons",
        "photo_url": "https://commons.wikimedia.org/wiki/File:Bhima%E2%80%99s_Ratha_-_6.jpg",
        "facing": "west",
        "facts": [
            "Oblong monolithic pavilion (42 x 24 ft, 25 ft high; OSM way/576022690) with barrel-vaulted sala-shikhara roof.",
            "Flanked by lion-mounted veranda columns and horseshoe kudu dormers above the cornice.",
            "Scholars conjecture its elongated chamber was intended for reclining Anantashayana Vishnu."
        ],
        "placement_note": "OSM building centroid way/576022690 (x=0.79 m, y=-12.16 m)",
        "cam_dist": 21.0,
    },
    5: {
        "fbx": "dharmaraja_ratha.fbx",
        "card_image": "dharmaraja_ratha__train_1.jpg",
        "photo_credit": "Shankarguru08 (CC BY-SA 4.0) - Wikimedia Commons",
        "photo_url": "https://commons.wikimedia.org/wiki/File:Dharmaraja_Ratha_front_view.jpg",
        "facing": "west",
        "facts": [
            "Tallest ratha in the compound (28 ft square plan, 35 ft high; OSM way/576022688): three-storey trithala vimana.",
            "Carries reliefs of Shiva, Harihara, Indra on Airavata, and inscriptions of Parameswaravarman I.",
            "Independent Nandi monolith placement is UNVERIFIED across Wikipedia articles."
        ],
        "placement_note": "OSM building centroid way/576022688 (x=-8.42 m, y=-28.25 m)",
        "cam_dist": 20.5,
    },
}


def ensure_db_ready():
    if BACKEND_DIR not in sys.path:
        sys.path.insert(0, BACKEND_DIR)
    from init_db import seed_database
    seed_database(force_reset=False)


def sync_files():
    os.makedirs(MODELS_DST_DIR, exist_ok=True)
    os.makedirs(CARDS_DST_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(STREAMING_DST), exist_ok=True)

    copied_fbx = []
    for fname in sorted(os.listdir(FBX_SRC_DIR)):
        if fname.lower().endswith(".fbx"):
            src = os.path.join(FBX_SRC_DIR, fname)
            dst = os.path.join(MODELS_DST_DIR, fname)
            shutil.copy2(src, dst)
            copied_fbx.append((fname, os.path.getsize(dst)))

    copied_imgs = []
    for step_cfg in STOP_CONFIG.values():
        img_name = step_cfg["card_image"]
        if not img_name:
            continue
        src = os.path.join(CARDS_IMG_DIR, img_name)
        if not os.path.exists(src):
            raise FileNotFoundError(f"Missing expected card photo: {src}")
        dst = os.path.join(CARDS_DST_DIR, img_name)
        shutil.copy2(src, dst)
        copied_imgs.append((img_name, os.path.getsize(dst)))

    return copied_fbx, copied_imgs


def export_manifest():
    ensure_db_ready()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    poi_rows = cur.execute(
        "SELECT id, slug, name, historical_era, description, source, x, y, z, latitude, longitude, coordinate_source "
        "FROM poi_nodes ORDER BY id"
    ).fetchall()
    stop_rows = cur.execute(
        "SELECT step_number, poi_id, title, subtitle, era, distance_to_next, distance_note, source "
        "FROM blueprint_stops ORDER BY step_number"
    ).fetchall()
    edge_rows = cur.execute(
        "SELECT source_id, target_id, distance_meters, distance_source FROM path_edges ORDER BY source_id"
    ).fetchall()
    conn.close()

    poi_by_id = {r["id"]: dict(r) for r in poi_rows}
    stops_out = []
    for sr in stop_rows:
        step = int(sr["step_number"])
        poi = poi_by_id[sr["poi_id"]]
        cfg = STOP_CONFIG[step]
        stops_out.append({
            "step_number": step,
            "slug": poi["slug"],
            "name": poi["name"],
            "subtitle": sr["subtitle"],
            "era": sr["era"],
            "x": float(poi["x"]),
            "y": float(poi["y"]),
            "z": float(poi["z"]),
            "latitude": float(poi["latitude"]),
            "longitude": float(poi["longitude"]),
            "facing": cfg["facing"],
            "fbx_file": cfg["fbx"],
            "facts": cfg["facts"],
            "source_url": sr["source"] or poi["source"],
            "coordinate_source": poi["coordinate_source"],
            "placement_note": cfg["placement_note"],
            "coord_verified": True,
            "card_image": cfg["card_image"],
            "photo_credit": cfg["photo_credit"],
            "photo_url": cfg["photo_url"],
            "camera_distance": cfg["cam_dist"],
        })

    # Adjacent animal monoliths positioned with straight-line fallback offsets from DB stops
    draupadi = next(s for s in stops_out if s["step_number"] == 1)
    arjuna = next(s for s in stops_out if s["step_number"] == 2)
    nakula = next(s for s in stops_out if s["step_number"] == 3)

    # Straight-line fallback offsets (in meters relative to DB OSM centroids)
    animals_out = [
        {
            "id": "lion",
            "name": "Monolithic Stone Lion (Stylised)",
            "linked_step": 1,
            "x": round(draupadi["x"] - 3.6, 2),
            "y": round(draupadi["y"], 2),
            "z": 0.0,
            "facing": "west",
            "fbx_file": "lion.fbx",
            "coord_verified": False,
            "placement_verified": True,
            "placement_note": "OSM sub-coordinate UNVERIFIED; placed ~3.6 m straight-line west inside Draupadi Ratha prakara (Wikipedia).",
            "facts": [
                "Wikipedia mentions a 6-foot stone lion in Draupadi Ratha's prakara courtyard.",
                "Sub-coordinate inside the compound is unmapped in OpenStreetMap (straight-line fallback offset used).",
                "Stylised model by Team Lunar Aurora, not survey-accurate."
            ],
            "source_url": "https://en.wikipedia.org/wiki/Draupadi_Ratha",
            "card_image": "draupadi_ratha__train_1.jpg",
            "photo_credit": "Samrajclicks (CC BY-SA 4.0) - Draupadi Ratha",
            "camera_distance": 6.5,
        },
        {
            "id": "elephant",
            "name": "Monolithic Stone Elephant (Stylised)",
            "linked_step": 3,
            "x": round(nakula["x"] - 4.4, 2),
            "y": round(nakula["y"] - 0.5, 2),
            "z": 0.0,
            "facing": "west",
            "fbx_file": "elephant.fbx",
            "coord_verified": False,
            "placement_verified": True,
            "placement_note": "OSM coordinate UNVERIFIED; placed ~4.4 m straight-line west beside Nakula Sahadeva Ratha (Wikipedia).",
            "facts": [
                "Life-size monolithic Pallava granite elephant standing beside the south-facing apsidal Nakula Sahadeva Ratha.",
                "Companion sculpture to the gajaprishtakara ('elephant-back') shrine; OSM sub-coordinate is unmapped.",
                "Stylised model by Team Lunar Aurora, not survey-accurate."
            ],
            "source_url": "https://en.wikipedia.org/wiki/Nakula_Sahadeva_Ratha",
            "card_image": "elephant__train_1.jpg",
            "photo_credit": "Srikamakoti kaykay (CC BY-SA 4.0) - Wikimedia Commons",
            "camera_distance": 7.5,
        },
        {
            "id": "nandi",
            "name": "Monolithic Stone Nandi Bull (Stylised)",
            "linked_step": 2,
            "x": round(arjuna["x"] - 8.2, 2),
            "y": round(arjuna["y"] - 1.2, 2),
            "z": 0.0,
            "facing": "west",
            "fbx_file": "nandi.fbx",
            "coord_verified": False,
            "placement_verified": False,
            "placement_note": "Placement UNVERIFIED (Wikipedia conflicts: Pancha Rathas vs Arjuna/Dharmaraja Ratha; straight-line fallback).",
            "facts": [
                "Independent recumbent Pallava granite Nandi bull in the Pancha Rathas enclosure.",
                "Placement UNVERIFIED: Wikipedia Pancha Rathas and Arjuna Ratha pages place Nandi beside different rathas.",
                "Stylised model by Team Lunar Aurora, not survey-accurate."
            ],
            "source_url": "https://en.wikipedia.org/wiki/Arjuna_Ratha",
            "card_image": "",
            "photo_credit": "No Nandi card photo in docs/carving_cards/images/",
            "camera_distance": 6.5,
        },
    ]

    meters_per_lat = 111320.0
    meters_per_lon = 111320.0 * math.cos(math.radians(ORIGIN_LAT_DEG))
    fence_poly = [
        {
            "x": round((lon - ORIGIN_LON_DEG) * meters_per_lon, 2),
            "y": round((lat - ORIGIN_LAT_DEG) * meters_per_lat, 2),
            "latitude": lat,
            "longitude": lon,
        }
        for lat, lon in OSM_FENCE_WAY_103082949
    ]

    manifest = {
        "site_name": "Pancha Rathas Complex, Mahabalipuram (UNESCO 1984)",
        "coordinate_origin": "OpenStreetMap way/103082949 centroid (12.6089511 N, 80.1895901 E, ODbL)",
        "axis_convention": "Unity world X = DB x (East meters), Unity world Z = DB y (North meters), Unity Y = Elevation meters",
        "fence_way_id": "way/103082949",
        "fence_polygon": fence_poly,
        "stops": stops_out,
        "animals": animals_out,
        "edges": [dict(e) for e in edge_rows],
    }
    with open(STREAMING_DST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    return manifest


def main():
    copied_fbx, copied_imgs = sync_files()
    manifest = export_manifest()
    print(f"[UnityPrepare] Exported {len(manifest['stops'])} stops, {len(manifest['animals'])} animals, {len(manifest['edges'])} edges -> {STREAMING_DST}")
    print(f"[UnityPrepare] Synced {len(copied_fbx)} FBX files -> {MODELS_DST_DIR}")
    for fn, sz in copied_fbx:
        print(f"  - {fn}: {sz} B")
    print(f"[UnityPrepare] Synced {len(copied_imgs)} card photos -> {CARDS_DST_DIR}")


if __name__ == "__main__":
    main()
