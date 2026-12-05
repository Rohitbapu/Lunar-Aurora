from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.services.routing_service import routing_service

router = APIRouter(prefix="/api/routing", tags=["Illustrative Solar Indicator & Compound Geometry"])


@router.get("/path")
def get_compound_path(
    start_id: int = Query(1, description="Origin compound monument ID (1..5)"),
    target_id: int = Query(5, description="Destination compound monument ID (1..5)"),
    hour: Optional[float] = Query(None, ge=0.0, le=24.0, description="Time of day in IST decimal hours"),
    date: str = Query("2027-01-11", description="Date in YYYY-MM-DD (defaults to 2027-01-11)"),
    db: Session = Depends(get_db),
):
    """
    Returns straight-line distance estimates along the 5 Pancha Rathas monuments
    with an illustrative NOAA sun-position indicator (shaded-vs-sunny route comparison retired).
    """
    try:
        return routing_service.get_compound_sequence_distance(
            db, start_id=start_id, target_id=target_id, hour=hour, date_str=date
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/take-a-rest")
def take_a_rest(
    hour: Optional[float] = Query(None, ge=0.0, le=24.0, description="Time of day in IST decimal hours"),
    date: str = Query("2027-01-11", description="Date in YYYY-MM-DD (defaults to 2027-01-11)"),
):
    """
    Retired cave shade routing endpoint retained cleanly: Pancha Rathas is a compact open-air
    granite outcrop with no interior shade-rest routes; returns illustrative NOAA solar state.
    """
    try:
        solar = routing_service.get_sun_indicator(hour=hour, date_str=date)
        return {
            "found": False,
            "message": "Pancha Rathas is a small, open-air monolithic compound with no cave rest route; use the illustrative NOAA sun-position indicator.",
            "solar_state": solar,
        }
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))


@router.get("/solar-status")
def get_solar_status(
    hour: Optional[float] = Query(None, ge=0.0, le=24.0, description="Time of day in IST decimal hours"),
    date: str = Query("2027-01-11", description="Date in YYYY-MM-DD (defaults to 2027-01-11)"),
):
    """
    Returns illustrative NOAA General Solar Position values (declination, equation of time,
    hour angle, elevation, azimuth) for Pancha Rathas, Mahabalipuram.
    """
    try:
        return routing_service.get_sun_indicator(hour=hour, date_str=date)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
