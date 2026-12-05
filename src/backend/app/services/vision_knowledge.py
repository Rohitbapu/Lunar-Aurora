from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.entities import RelicArtifact

# Populated once Wikimedia Commons Stage 3 originals are downloaded
CARD_IMAGE_MAP: Dict[str, str] = {}


class VisionKnowledgeService:
    def _serialize(self, relic: RelicArtifact, confident: bool = True) -> Dict[str, Any]:
        return {
            "code": relic.code,
            "name": relic.name,
            "style": relic.architectural_style,
            "period": relic.period,
            "story": relic.story,
            "fun_fact": relic.fun_fact,
            "audio_narrative": relic.audio_narrative,
            "image_url": CARD_IMAGE_MAP.get(relic.code),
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
