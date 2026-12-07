import os
import threading
from datetime import datetime, timezone
from typing import Dict, Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.entities import POINode, PathEdge
from app.services.routing_service import routing_service, PANCHA_RATHAS_LAT_DEG, PANCHA_RATHAS_LON_DEG

router = APIRouter(prefix="/api/site", tags=["Pancha Rathas Complex"])

_focus_lock = threading.Lock()
_focus_state: Dict[str, object] = {
    "stop_step": 1,
    "source": "phone",
    "seq": 0,
    "updated_at": datetime.now(timezone.utc).isoformat(),
}


class FocusUpdateRequest(BaseModel):
    stop_step: int = Field(..., ge=1, le=5, description="Active Pancha Rathas monument step (1..5)")
    source: Literal["phone", "kiosk"] = Field(..., description="Originating client ('phone' or 'kiosk')")


def reset_focus_state_for_tests() -> None:
    """Resets in-memory LAN focus state cleanly for reproducible test runs."""
    with _focus_lock:
        _focus_state["stop_step"] = 1
        _focus_state["source"] = "phone"
        _focus_state["seq"] = 0
        _focus_state["updated_at"] = datetime.now(timezone.utc).isoformat()

VALID_CLASS_MODEL_IDS = (
    "draupadi_ratha",
    "elephant",
    "bhima_ratha",
    "dharmaraja_ratha",
)
VALID_STOP_MODEL_FILES = {
    "draupadi_ratha": "draupadi_ratha.glb",
    "arjuna_ratha": "arjuna_ratha.glb",
    "nakula_sahadeva_ratha": "elephant.glb",
    "bhima_ratha": "bhima_ratha.glb",
    "dharmaraja_ratha": "dharmaraja_ratha.glb",
}
MODELS_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..", "frontend_webxr", "assets", "models")
)


def get_available_class_models() -> Dict[str, str]:
    """Return URL map only for verified vision card <class_id>.glb files present on disk."""
    available: Dict[str, str] = {}
    for class_id in VALID_CLASS_MODEL_IDS:
        filename = f"{class_id}.glb"
        if os.path.isfile(os.path.join(MODELS_DIR, filename)):
            available[class_id] = f"/app/assets/models/{filename}"
    return available


def get_available_stop_models() -> Dict[str, str]:
    """Return stop-level 3D model URL map independent of vision card classes."""
    available: Dict[str, str] = {}
    for stop_slug, filename in VALID_STOP_MODEL_FILES.items():
        if os.path.isfile(os.path.join(MODELS_DIR, filename)):
            available[stop_slug] = f"/app/assets/models/{filename}"
    return available


@router.get("/nodes")
def get_site_nodes(db: Session = Depends(get_db)):
    return db.query(POINode).order_by(POINode.id).all()


@router.get("/edges")
def get_site_edges(db: Session = Depends(get_db)):
    return db.query(PathEdge).all()


@router.get("/overview")
def get_site_overview(db: Session = Depends(get_db)):
    nodes = db.query(POINode).order_by(POINode.id).all()
    edges = db.query(PathEdge).all()
    return {
        "site_name": "Pancha Rathas Complex, Mahabalipuram (Single-Site UNESCO Monument Guide)",
        "compound_note": "Small, walkable monolithic compound (no OSM interior footways; distances are straight-line estimates).",
        "total_poi_count": len(nodes),
        "total_paths_count": len(edges),
        "site_geofence": {
            "name": "Pancha Rathas Complex",
            "latitude": PANCHA_RATHAS_LAT_DEG,
            "longitude": PANCHA_RATHAS_LON_DEG,
            "radius_m": 120.0,
            "coordinate_source": "OpenStreetMap way/103082949 polygon centroid (ODbL)",
            "status": "NOT FIELD-TESTED",
            "message": "You appear to be at the Pancha Rathas",
        },
        "available_class_models": get_available_class_models(),
        "available_stop_models": get_available_stop_models(),
        "nodes": nodes,
        "edges": edges,
    }


@router.get("/telemetry")
def get_site_telemetry(
    hour: Optional[float] = Query(None, ge=0.0, le=24.0, description="Hour of day in IST (0-24) for illustrative NOAA solar calculation"),
    date: str = Query("2027-01-11", description="Date in YYYY-MM-DD (defaults to 2027-01-11)"),
    db: Session = Depends(get_db),
):
    """
    Illustrative NOAA solar position telemetry + active compound counts consumed by
    WebXR UI and the Unity 6 Kiosk (No-SRD simulation mode / Operator HUD).
    """
    try:
        return routing_service.get_compound_telemetry(db, hour=hour, date_str=date)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/focus")
def get_site_focus():
    """Returns current shared compound focus stop (1..5), source ('phone'|'kiosk'), timestamp, and monotonic seq."""
    with _focus_lock:
        return dict(_focus_state)


@router.post("/focus")
def set_site_focus(req: FocusUpdateRequest):
    """Updates shared compound focus for phone <-> Unity kiosk LAN sync."""
    with _focus_lock:
        next_seq = int(_focus_state["seq"]) + 1
        _focus_state["stop_step"] = int(req.stop_step)
        _focus_state["source"] = req.source
        _focus_state["seq"] = next_seq
        _focus_state["updated_at"] = datetime.now(timezone.utc).isoformat()
        return dict(_focus_state)
