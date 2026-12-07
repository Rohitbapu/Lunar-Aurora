from sqlalchemy import inspect
from app.database import engine, SessionLocal, init_db
from app.models.entities import Base, POINode, PathEdge, RelicArtifact, ScavengerQuest, BlueprintStop

SRC_UNESCO = "https://whc.unesco.org/en/list/249/"
SRC_PANCHA_RATHAS = "https://en.wikipedia.org/wiki/Pancha_Rathas"
SRC_DRAUPADI = "https://en.wikipedia.org/wiki/Draupadi_Ratha"
SRC_ARJUNA = "https://en.wikipedia.org/wiki/Arjuna_Ratha"
SRC_NAKULA = "https://en.wikipedia.org/wiki/Nakula_Sahadeva_Ratha"
SRC_BHIMA = "https://en.wikipedia.org/wiki/Bhima_Ratha"
SRC_DHARMARAJA = "https://en.wikipedia.org/wiki/Dharmaraja_Ratha"


def ensure_schema(force_reset: bool = False):
    """Rebuilds SQLite schema whenever columns differ from the single-site Pancha Rathas schema."""
    inspector = inspect(engine)
    existing = inspector.get_table_names()
    needs_rebuild = force_reset
    if "poi_nodes" in existing and not needs_rebuild:
        cols = {c["name"] for c in inspector.get_columns("poi_nodes")}
        # Remove retired per-stop geofence columns & confirm required columns exist
        if "arrival_radius_m" in cols or not {"source", "coordinate_source"}.issubset(cols):
            needs_rebuild = True
    if "path_edges" in existing and not needs_rebuild:
        cols = {c["name"] for c in inspector.get_columns("path_edges")}
        if "base_shade_factor" in cols or "distance_source" not in cols:
            needs_rebuild = True
    if "blueprint_stops" in existing and not needs_rebuild:
        cols = {c["name"] for c in inspector.get_columns("blueprint_stops")}
        if "walking_time_mins" in cols or "shade_rating" in cols or "distance_note" not in cols:
            needs_rebuild = True
    if "tour_sessions" in existing and not needs_rebuild:
        cols = {c["name"] for c in inspector.get_columns("tour_sessions")}
        if "solved_riddles" not in cols or "captured_photos" not in cols:
            needs_rebuild = True

    if needs_rebuild:
        print("[Database] Rebuilding schema cleanly for Pancha Rathas single-site model...")
        Base.metadata.drop_all(bind=engine)
    init_db()


def seed_database(force_reset: bool = False):
    print("[Database] Seeding Pancha Rathas Monolithic Complex, Mahabalipuram (UNESCO 1984)...")
    ensure_schema(force_reset=force_reset)
    db = SessionLocal()

    db.query(BlueprintStop).delete()
    db.query(PathEdge).delete()
    db.query(RelicArtifact).delete()
    db.query(ScavengerQuest).delete()
    db.query(POINode).delete()
    db.commit()

    # 5 Pancha Rathas building centroids from OpenStreetMap (ODbL).
    # Local (x, y) offsets are metric East/North displacements relative to compound polygon centroid (12.6089511 N, 80.1895901 E).
    # No interior footpaths exist in OSM inside fence way/103082949; edges use Haversine straight-line estimates.
    STRAIGHT_DIST_SRC = (
        "Straight-line Haversine estimate between OpenStreetMap building centroids (ODbL); "
        "no interior OSM footpaths mapped inside way/103082949"
    )

    nodes_data = [
        POINode(
            id=1,
            slug="draupadi_ratha",
            name="Draupadi Ratha",
            category="monument",
            historical_era="7th century CE (Mahendravarman I & Narasimhavarman I)",
            description=(
                "Smallest ratha at the northern end of the outcrop; square plan (11 x 11 ft, 18 ft high) shaped "
                "like a thatched hut (bangla/Kutagara), dedicated to goddess Durga, with a 6-foot stone lion in its prakara."
            ),
            source=SRC_DRAUPADI,
            x=14.20,
            y=6.07,
            z=0.0,
            latitude=12.6090056,
            longitude=80.1897208,
            coordinate_source="OpenStreetMap way/576022681 building centroid (ODbL)",
            model_asset_url=None,
        ),
        POINode(
            id=2,
            slug="arjuna_ratha",
            name="Arjuna Ratha",
            category="monument",
            historical_era="7th century CE (630-680 CE Pallava)",
            description=(
                "Two-tiered (dvitala) square vimana (11.5 x 16 ft, 20 ft high) sharing a common upapitha with Draupadi Ratha. "
                "Wikipedia describes it as akin to and rhythmically mirroring Dharmaraja Ratha with one less tier. "
                "Nandi sculpture placement: UNVERIFIED (Wikipedia articles disagree)."
            ),
            source=SRC_ARJUNA,
            x=10.12,
            y=1.20,
            z=0.0,
            latitude=12.6089619,
            longitude=80.1896833,
            coordinate_source="OpenStreetMap way/576022684 building centroid (ODbL)",
            model_asset_url=None,
        ),
        POINode(
            id=3,
            slug="nakula_sahadeva_ratha",
            name="Nakula Sahadeva Ratha",
            category="monument",
            historical_era="7th century CE Pallava",
            description=(
                "South-facing apsidal (gajaprishtakara / elephant-back) dvitala shrine carved from pink granite. "
                "A large monolithic stone elephant stands in the open space beside it (Elephant OSM coordinate UNVERIFIED)."
            ),
            source=SRC_NAKULA,
            x=-2.90,
            y=4.72,
            z=0.0,
            latitude=12.6089935,
            longitude=80.1895634,
            coordinate_source=(
                "OpenStreetMap way/576022679 building centroid (ODbL); "
                "Wikipedia geo summary (~1 km NE near Shore Temple) is wrong"
            ),
            model_asset_url=None,
        ),
        POINode(
            id=4,
            slug="bhima_ratha",
            name="Bhima Ratha",
            category="monument",
            historical_era="7th century CE Pallava",
            description=(
                "Single-tiered oblong ratha (42 x 24 ft plan, 25 ft high) with a barrel-vaulted sala-shikhara roof "
                "and lion-mounted porch pillars, conjectured to have been planned for a reclining Vishnu image."
            ),
            source=SRC_BHIMA,
            x=0.79,
            y=-12.16,
            z=0.0,
            latitude=12.6088419,
            longitude=80.1895974,
            coordinate_source="OpenStreetMap way/576022690 building centroid (ODbL)",
            model_asset_url=None,
        ),
        POINode(
            id=5,
            slug="dharmaraja_ratha",
            name="Dharmaraja Ratha",
            category="monument",
            historical_era="7th-8th century CE (Narasimhavarman I / Parameswaravarman I)",
            description=(
                "Tallest and largest monument in the compound (28 ft square plan, 35 ft high): a three-storey (trithala) "
                "pyramidal vimana with octagonal shikhara and inscriptions of Parameswaravarman I. "
                "Adjacent Nandi monolith placement: UNVERIFIED across Wikipedia articles."
            ),
            source=SRC_DHARMARAJA,
            x=-8.42,
            y=-28.25,
            z=0.0,
            latitude=12.6086972,
            longitude=80.1895126,
            coordinate_source="OpenStreetMap way/576022688 building centroid (ODbL)",
            model_asset_url=None,
        ),
    ]
    for n in nodes_data:
        db.add(n)
    db.commit()

    stops_data = [
        BlueprintStop(
            step_number=1,
            poi_id=1,
            title="Draupadi Ratha",
            subtitle="Northern Gate Welcome & Durga Hut Shrine",
            era="Late 7th century CE (UNESCO 1984)",
            script_welcome=(
                "Vanakkam and welcome to the Pancha Rathas complex at Mahabalipuram, {name}! "
                "Enter from the northern gate into this small, walkable monolithic granite compound attributed to Pallava kings Mahendravarman I and Narasimhavarman I and inscribed by UNESCO in 1984. "
                "Your first stop is the Draupadi Ratha, shaped like a thatched village hut dedicated to goddess Durga, with a 6-foot stone lion in its prakara."
            ),
            script_details=(
                "Carved top-down from granite on a shared upapitha with Arjuna Ratha, Draupadi Ratha measures 11 by 11 feet and 18 feet high, "
                "with elephant and lion heads beneath its entry door. Like all five monuments here, it remained unfinished and was never consecrated. "
                "A 6-foot stone lion sits in its prakara (separate GPS coordinate unmapped in OSM)."
            ),
            next_step_guidance="Step across the shared stone platform (~6.3 m straight-line estimate) to Stop 2: Arjuna Ratha.",
            distance_to_next=6.3,
            distance_note="straight-line estimate",
            target_relic_code="draupadi_ratha",
            badge_reward="Pancha Rathas Pilgrim Seal",
            xp_reward=50,
            riddle_question="Which deity does the hut-shaped Draupadi Ratha shrine depict inside its chamber, guarded by a 6-foot stone lion?",
            riddle_options=["Goddess Durga", "Reclining Vishnu", "Lord Ganesha"],
            riddle_answer="Goddess Durga",
            source=SRC_DRAUPADI,
        ),
        BlueprintStop(
            step_number=2,
            poi_id=2,
            title="Arjuna Ratha",
            subtitle="Two-Tiered Square Vimana (No Card)",
            era="Late 7th century CE Pallava",
            script_welcome=(
                "Here is Stop 2: Arjuna Ratha, {name}, sharing the same stone plinth beside Draupadi Ratha. "
                "Wikipedia notes that Arjuna Ratha is akin to Dharmaraja Ratha and rhythmically mirrors it on a smaller two-tiered plan with an octagonal dome. "
                "Note on the monolithic Nandi bull sculpture: its exact placement is UNVERIFIED, as Wikipedia articles place it either between Arjuna and Draupadi Rathas or adjoining Dharmaraja Ratha."
            ),
            script_details=(
                "Facing west (11.5 by 16 feet, 20 feet high), Arjuna Ratha displays fourteen exterior sculptural panels including Shiva as Vrishabhantika, Vishnu, dvarapalas, and Skanda on an elephant. "
                "Modern restorative pillars replace lost originals at its front porch. Nandi sculpture location: placement UNVERIFIED across Wikipedia sources."
            ),
            next_step_guidance="Walk northwest across the open sandy courtyard (~13.5 m straight-line estimate) to Stop 3: Nakula Sahadeva Ratha.",
            distance_to_next=13.5,
            distance_note="straight-line estimate",
            target_relic_code=None,
            badge_reward="Vimana Observer",
            xp_reward=75,
            riddle_question="How does Wikipedia describe Arjuna Ratha in relation to the larger Dharmaraja Ratha?",
            riddle_options=[
                "Similar square form with one less tier and an octagonal shikhara",
                "An underground tunnel shrine beneath the beach",
                "A structural brick temple added in the 18th century",
            ],
            riddle_answer="Similar square form with one less tier and an octagonal shikhara",
            source=SRC_ARJUNA,
        ),
        BlueprintStop(
            step_number=3,
            poi_id=3,
            title="Nakula Sahadeva Ratha",
            subtitle="South-Facing Apsidal Shrine & Adjacent Elephant",
            era="Late 7th century CE Pallava",
            script_welcome=(
                "Welcome to Stop 3: Nakula Sahadeva Ratha, {name}! Unlike the four west-facing rathas in the main row, this apsidal granite shrine faces south "
                "with a curved roof called gajaprishtakara, meaning elephant's back. Standing outside in the open space next to this ratha is the large monolithic stone elephant—tap 3D View to inspect this adjacent monolith."
            ),
            script_details=(
                "Built from pink granite in a double-tiered apsidal vesara style with simple uncarved pilasters on the entrance porch, "
                "its elephant-back silhouette echoes Buddhist chaitya halls. A standalone monolithic stone elephant stands in the open space beside it "
                "(separate Elephant GPS coordinate unverified in OSM)."
            ),
            next_step_guidance="Walk south across this small, walkable compound (~17.3 m straight-line estimate) to Stop 4: Bhima Ratha.",
            distance_to_next=17.3,
            distance_note="straight-line estimate",
            target_relic_code=None,
            badge_reward="Gajaprishta Explorer",
            xp_reward=80,
            riddle_question="Why is the curved apsidal architecture of Nakula Sahadeva Ratha known in Sanskrit as gajaprishtakara?",
            riddle_options=[
                "It resembles the curved back of an elephant",
                "It sits atop twelve brick arches",
                "It contains an active consecration tank",
            ],
            riddle_answer="It resembles the curved back of an elephant",
            source=SRC_NAKULA,
        ),
        BlueprintStop(
            step_number=4,
            poi_id=4,
            title="Bhima Ratha",
            subtitle="Oblong Barrel-Vaulted Sala-Shikhara Monolith",
            era="Late 7th century CE Pallava",
            script_welcome=(
                "You are at Stop 4: Bhima Ratha, {name}! Stretching 42 by 24 feet across a rising pink granite outcrop, "
                "it is crowned with a barrel-vaulted roof resembling a long timber hall and flanked by lion-mounted veranda columns. Tap 3D View or select Bhima Ratha on the kiosk to inspect its monument notes."
            ),
            script_details=(
                "Rising 25 feet over an incomplete ground floor, Bhima Ratha showcases horseshoe kudu dormer projections and oblong miniature shrines above its cornice. "
                "Scholars conjecture its elongated chamber plan was intended to house a reclining Anantashayana Vishnu sculpture."
            ),
            next_step_guidance="Walk south (~18.5 m straight-line estimate) to the final and tallest monument, Stop 5: Dharmaraja Ratha.",
            distance_to_next=18.5,
            distance_note="straight-line estimate",
            target_relic_code="bhima_ratha",
            badge_reward="Sala-Shikhara Scholar",
            xp_reward=90,
            riddle_question="What sculptural subject do historians conjecture was intended for Bhima Ratha's elongated oblong plan?",
            riddle_options=[
                "Reclining Vishnu (Anantashayana Vishnu)",
                "A bronze Chola Nataraja image",
                "A coastal lighthouse beacon",
            ],
            riddle_answer="Reclining Vishnu (Anantashayana Vishnu)",
            source=SRC_BHIMA,
        ),
        BlueprintStop(
            step_number=5,
            poi_id=5,
            title="Dharmaraja Ratha",
            subtitle="Three-Storey Pyramidal Vimana",
            era="7th-8th century CE Pallava",
            script_welcome=(
                "You have reached the final monument, Stop 5: Dharmaraja Ratha, {name}! Rising 35 feet across three storeys (trithala) on a 28-foot square plan, "
                "it is the tallest and most sculpted ratha, carrying carvings of Shiva, Harihara, Indra on Airavata, and inscriptions of Parameswaravarman I. "
                "Note: the Pancha Rathas overview places an independent Nandi monolith nearby in open space, while the Arjuna Ratha page places Nandi elsewhere—so Nandi placement remains UNVERIFIED."
            ),
            script_details=(
                "Supported by seated-lion pillars on open ground-floor porches and crowned with an octagonal shikhara and miniature model shrines (kudus), "
                "Dharmaraja Ratha served as an architectural prototype for later South Indian Dravidian temple towers. Exit through the northern gate whenever you are ready to export your PDF Travel Journal."
            ),
            next_step_guidance="You have completed all five monuments inside this small, walkable compound. Tap End to generate your PDF Travel Journal.",
            distance_to_next=0.0,
            distance_note="end of compound sequence",
            target_relic_code="dharmaraja_ratha",
            badge_reward="Pancha Rathas Laureate",
            xp_reward=120,
            riddle_question="How many storeys (tiers) does the pyramidal vimana of Dharmaraja Ratha have?",
            riddle_options=["Three storeys (trithala)", "Seven storeys", "One thatched roof only"],
            riddle_answer="Three storeys (trithala)",
            source=SRC_DHARMARAJA,
        ),
    ]
    for s in stops_data:
        db.add(s)
    db.commit()

    edges_data = [
        PathEdge(source_id=1, target_id=2, distance_meters=6.3, distance_source=STRAIGHT_DIST_SRC, path_type="straight_line_estimate"),
        PathEdge(source_id=2, target_id=3, distance_meters=13.5, distance_source=STRAIGHT_DIST_SRC, path_type="straight_line_estimate"),
        PathEdge(source_id=3, target_id=4, distance_meters=17.3, distance_source=STRAIGHT_DIST_SRC, path_type="straight_line_estimate"),
        PathEdge(source_id=4, target_id=5, distance_meters=18.5, distance_source=STRAIGHT_DIST_SRC, path_type="straight_line_estimate"),
    ]
    for e in edges_data:
        db.add(e)
    db.commit()

    # Exact 4 Carving Card RelicArtifacts matching classes 1..4 (class 0 = background)
    relics_data = [
        RelicArtifact(
            code="draupadi_ratha",
            name="Draupadi Ratha",
            poi_id=1,
            detection_labels=["draupadi_ratha"],
            architectural_style="Bangla Hut Monolithic Vimana (Manikkoil)",
            period="Late 7th century CE",
            story=(
                "Shaped like a thatched village hut (11 x 11 feet, 18 feet high) on the shared northern platform with Arjuna Ratha, "
                "Draupadi Ratha is dedicated to Durga and guarded by a 6-foot stone lion carved in its prakara."
            ),
            fun_fact="Unfinished bedrock and a missing finial show the monolith was never consecrated.",
            audio_narrative="Observe the curvilinear hut roof and the alternating lion and elephant heads supporting its entry platform.",
            source=SRC_DRAUPADI,
        ),
        RelicArtifact(
            code="elephant",
            name="Monolithic Elephant (Pancha Rathas)",
            poi_id=3,
            detection_labels=["elephant"],
            architectural_style="Standalone Pallava Granite Animal Monolith",
            period="7th century CE Pallava",
            story=(
                "A life-size monolithic stone elephant carved in the open space beside the apsidal Nakula Sahadeva Ratha "
                "(also described northwest of Arjuna Ratha), accompanying the elephant-back gajaprishta shrine dedicated to Indra."
            ),
            fun_fact="Unlike typical temple mounts placed facing the entrance, Wikipedia notes this elephant stands unusually beside the ratha.",
            audio_narrative="Compare the rounded back of this monolithic stone elephant with the curved apsidal roof of the nearby Nakula Sahadeva Ratha.",
            source=SRC_NAKULA,
        ),
        RelicArtifact(
            code="bhima_ratha",
            name="Bhima Ratha",
            poi_id=4,
            detection_labels=["bhima_ratha"],
            architectural_style="Oblong Barrel-Vaulted Monolith (Sala-Shikhara)",
            period="Late 7th century CE",
            story=(
                "Carved along a rectangular 42 by 24 foot footprint rising 25 feet high, Bhima Ratha pairs an elongated vaulted roof "
                "with lion-mounted columned verandas and kudu dormer projections above the cornice."
            ),
            fun_fact="Its incomplete lower hall was conjectured by scholars to house a reclining Anantashayana Vishnu image.",
            audio_narrative="Notice the long barrel-vaulted timber-prototype roof line supported on Pallava seated-lion pillars.",
            source=SRC_BHIMA,
        ),
        RelicArtifact(
            code="dharmaraja_ratha",
            name="Dharmaraja Ratha",
            poi_id=5,
            detection_labels=["dharmaraja_ratha"],
            architectural_style="Three-Storey Square Dravidian Vimana (Trithala)",
            period="7th-8th century CE Pallava",
            story=(
                "Standing 35 feet high on a 28-foot square plan, Dharmaraja Ratha is the tallest monument in Pancha Rathas, "
                "adorned with reliefs of Shiva, Harihara, Ardhanarisvara, Indra on Airavata, and inscriptions of Parameswaravarman I."
            ),
            fun_fact="Notice: Wikipedia sources place an independent monolithic Nandi either beside Dharmaraja Ratha or between Arjuna and Draupadi (placement UNVERIFIED).",
            audio_narrative="Trace the three terraced tiers culminating in the octagonal shikhara carved top-down from single granite rock.",
            source=SRC_DHARMARAJA,
        ),
    ]
    for r in relics_data:
        db.add(r)
    db.commit()

    quests_data = [
        ScavengerQuest(
            quest_id="quest_draupadi",
            title="The Thatched Stone Hut",
            riddle="At the northern end of the rock ridge, my single-tiered hut roof shelters a panel of Durga and a 6-foot lion in my courtyard.",
            target_poi_slug="draupadi_ratha",
            target_relic_code="draupadi_ratha",
            hint="Explore Stop 1 (Draupadi Ratha) in 3D View or on the kiosk",
            badge_name="Durga Shrine Seeker",
            badge_icon="fa-shield-halved",
            points=100,
            source=SRC_DRAUPADI,
        ),
        ScavengerQuest(
            quest_id="quest_elephant",
            title="The Companion Next Door",
            riddle="Standing beside the only south-facing apsidal ratha in the compound, my sculpted pink-granite form mirrors its curved gajaprishta roof.",
            target_poi_slug="nakula_sahadeva_ratha",
            target_relic_code="elephant",
            hint="Explore Stop 3 (Nakula Sahadeva Ratha & Elephant) in 3D View or on the kiosk",
            badge_name="Airavata Watcher",
            badge_icon="fa-elephant",
            points=120,
            source=SRC_NAKULA,
        ),
        ScavengerQuest(
            quest_id="quest_bhima",
            title="The Vaulted Pavilion",
            riddle="Unlike the square towers beside me, my oblong 42-foot granite body wears an arched sala-shikhara roof.",
            target_poi_slug="bhima_ratha",
            target_relic_code="bhima_ratha",
            hint="Explore Stop 4 (Bhima Ratha) in 3D View or on the kiosk",
            badge_name="Vault Architect",
            badge_icon="fa-archway",
            points=130,
            source=SRC_BHIMA,
        ),
        ScavengerQuest(
            quest_id="quest_dharmaraja",
            title="Crown of Three Storeys",
            riddle="Rising 35 feet with inscriptions of Parameswaravarman I, I stand tallest at the southern edge of the Pancha Rathas row.",
            target_poi_slug="dharmaraja_ratha",
            target_relic_code="dharmaraja_ratha",
            hint="Explore Stop 5 (Dharmaraja Ratha) in 3D View or on the kiosk",
            badge_name="Trithala Chronicler",
            badge_icon="fa-landmark",
            points=150,
            source=SRC_DHARMARAJA,
        ),
    ]
    for q in quests_data:
        db.add(q)
    db.commit()

    print("[Database] Seeded 5 Pancha Rathas Stops, 4 Straight-Line Edges, 4 Carving Cards, and 4 Quests!")
    db.close()


if __name__ == "__main__":
    seed_database(force_reset=True)
