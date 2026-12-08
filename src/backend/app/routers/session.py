from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.session_service import session_service
from app.services.localized_scripts import get_localized_stop_welcome
from app.services.routing_service import PANCHA_RATHAS_LAT_DEG, PANCHA_RATHAS_LON_DEG
from app.models.entities import BlueprintStop, TourSession, POINode

router = APIRouter(prefix="/api/session", tags=["Tour Session & Compound Progression"])


class StartSessionRequest(BaseModel):
    ticket_id: Optional[str] = None
    session_id: Optional[str] = None
    customer_name: Optional[str] = "Traveler"
    preferred_language: str = "en"
    generate_audio: bool = True


class AdvanceStopRequest(BaseModel):
    session_id: str


class EndSessionRequest(BaseModel):
    session_id: str


class RiddleAnswerRequest(BaseModel):
    session_id: str
    step_number: int
    answer: str


class ManualCheckInRequest(BaseModel):
    session_id: str
    step_number: int


@router.post("/start")
async def start_or_resume_tour(req: StartSessionRequest, db: Session = Depends(get_db)):
    """Initializes or resumes a personalized Pancha Rathas single-site tour session."""
    session_data = None
    if req.session_id or req.ticket_id:
        session_data = await session_service.get_or_resume_session(
            db, req.session_id, req.ticket_id, generate_audio=req.generate_audio
        )

    if not session_data:
        ticket = session_service.create_ticket(db, req.customer_name or "Honored Traveler", req.preferred_language)
        session_data = await session_service.get_or_resume_session(
            db, session_id=ticket["session_id"], generate_audio=req.generate_audio
        )

    return session_data


@router.get("/{session_id}")
async def get_session_status(session_id: str, db: Session = Depends(get_db)):
    session_data = await session_service.get_or_resume_session(db, session_id=session_id, generate_audio=False)
    if not session_data:
        raise HTTPException(status_code=404, detail="Tour session not found")
    return session_data


@router.post("/advance")
async def advance_to_next_stop(req: AdvanceStopRequest, db: Session = Depends(get_db)):
    try:
        return await session_service.advance_stop(db, req.session_id)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/checkin")
async def manual_checkin_stop(req: ManualCheckInRequest, db: Session = Depends(get_db)):
    """Primary manual 'I'm here' / tap check-in for Stops 1..5 inside the compound."""
    try:
        return await session_service.checkin_stop(db, req.session_id, req.step_number)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/end")
async def end_tour(req: EndSessionRequest, db: Session = Depends(get_db)):
    try:
        return await session_service.end_session(db, req.session_id)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/riddle")
def submit_riddle_answer(req: RiddleAnswerRequest, db: Session = Depends(get_db)):
    try:
        return session_service.answer_riddle(db, req.session_id, req.step_number, req.answer)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{session_id}/blueprint")
def get_full_blueprint(session_id: str, db: Session = Depends(get_db)):
    """Returns all 5 stops of the Pancha Rathas compound sequence with OSM building centroids."""
    session = db.query(TourSession).filter(TourSession.session_id == session_id).first()
    stops = db.query(BlueprintStop).order_by(BlueprintStop.step_number).all()

    blueprint_list = []
    for s in stops:
        poi = db.query(POINode).filter(POINode.id == s.poi_id).first()
        is_visited = bool(session and (s.step_number in (session.visited_steps or [])))
        is_current = bool(session and (s.step_number == session.current_step))

        blueprint_list.append({
            "step_number": s.step_number,
            "poi_id": s.poi_id,
            "poi_slug": poi.slug if poi else None,
            "title": s.title,
            "subtitle": s.subtitle,
            "era": s.era,
            "poi_name": poi.name if poi else s.title,
            "x": poi.x if poi else 0.0,
            "y": poi.y if poi else 0.0,
            "latitude": poi.latitude if poi else PANCHA_RATHAS_LAT_DEG,
            "longitude": poi.longitude if poi else PANCHA_RATHAS_LON_DEG,
            "coordinate_source": poi.coordinate_source if poi else None,
            "personalized_welcome": get_localized_stop_welcome(
                s.step_number,
                session.preferred_language if session else "en",
                s.script_welcome.replace("{name}", session.customer_name if session else "Traveler"),
            ),
            "model_asset_url": None,
            "target_relic_code": s.target_relic_code,
            "source": s.source,
            "riddle": {
                "question": s.riddle_question,
                "options": s.riddle_options or [],
                "answer": s.riddle_answer,
            } if s.riddle_question else None,
            "is_visited": is_visited,
            "is_current": is_current,
            "distance_to_next": s.distance_to_next,
            "distance_note": s.distance_note,
        })

    return {
        "total_steps": len(blueprint_list),
        "current_step": session.current_step if session else 1,
        "customer_name": session.customer_name if session else "Traveler",
        "stops": blueprint_list,
    }
