from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.entities import RelicArtifact

# Stage 3 Wikimedia Commons train_1 copies served via /static/cards (docs/carving_cards/images/)
CARD_IMAGE_MAP: Dict[str, str] = {
    "draupadi_ratha": "/static/cards/draupadi_ratha__train_1.jpg",
    "elephant": "/static/cards/elephant__train_1.jpg",
    "bhima_ratha": "/static/cards/bhima_ratha__train_1.jpg",
    "dharmaraja_ratha": "/static/cards/dharmaraja_ratha__train_1.jpg",
}

CARD_PHOTO_SOURCES: Dict[str, Dict[str, str]] = {
    "draupadi_ratha": {
        "author": "Samrajclicks",
        "license": "CC BY-SA 4.0",
        "url": "https://commons.wikimedia.org/wiki/File:Draupathi_Ratha_-_3.jpg",
    },
    "elephant": {
        "author": "Srikamakoti kaykay",
        "license": "CC BY-SA 4.0",
        "url": "https://commons.wikimedia.org/wiki/File:Elephant_Mahabalipuram.jpg",
    },
    "bhima_ratha": {
        "author": "Samrajclicks",
        "license": "CC BY-SA 4.0",
        "url": "https://commons.wikimedia.org/wiki/File:Bhima%E2%80%99s_Ratha_-_6.jpg",
    },
    "dharmaraja_ratha": {
        "author": "Shankarguru08",
        "license": "CC BY-SA 4.0",
        "url": "https://commons.wikimedia.org/wiki/File:Dharmaraja_Ratha_front_view.jpg",
    },
}


class VisionKnowledgeService:
    def _serialize(self, relic: RelicArtifact, confident: bool = True) -> Dict[str, Any]:
        photo_meta = CARD_PHOTO_SOURCES.get(relic.code, {})
        return {
            "code": relic.code,
            "name": relic.name,
            "style": relic.architectural_style,
            "period": relic.period,
            "story": relic.story,
            "fun_fact": relic.fun_fact,
            "audio_narrative": relic.audio_narrative,
            "image_url": CARD_IMAGE_MAP.get(relic.code),
            "photo_source": photo_meta.get("url"),
            "photo_author": photo_meta.get("author"),
            "photo_license": photo_meta.get("license"),
            "source": relic.source,
            "confidence_match": confident,
        }

    def match_detection(
        self,
        db: Session,
        detected_labels: List[str],
        current_step: Optional[int] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Matches verified classifier class IDs strictly against the 4 Pancha Rathas RelicArtifacts:
        draupadi_ratha, elephant, bhima_ratha, dharmaraja_ratha.
        Never guesses from current_step when vision labels are empty or background.
        """
        detected_list = [lbl.lower().strip() for lbl in detected_labels if lbl]
        relics = db.query(RelicArtifact).all()
        if not relics:
            return None

        relic_by_code = {r.code: r for r in relics}

        for lbl in detected_list:
            if lbl in relic_by_code:
                return self._serialize(relic_by_code[lbl], confident=True)

        return {
            "code": "unregistered_feature",
            "name": "Unrecognized Monument Feature",
            "style": "Not matched to a registered Pancha Rathas card",
            "period": "Unknown",
            "story": (
                "No registered Pancha Rathas carving card matched cleanly. "
                "Point at one of the 4 printed cards (Draupadi Ratha, Monolithic Elephant, Bhima Ratha, or Dharmaraja Ratha) and tap SCAN RELIC."
            ),
            "fun_fact": "",
            "audio_narrative": "",
            "image_url": None,
            "source": None,
            "confidence_match": False,
        }


vision_service = VisionKnowledgeService()
