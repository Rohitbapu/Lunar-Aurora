import calendar
import math
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from app.models.entities import POINode, PathEdge, TourSession

DEFAULT_DEMO_DATE = "2027-01-11"
PANCHA_RATHAS_LAT_DEG = 12.6089511
PANCHA_RATHAS_LON_DEG = 80.1895901
IST_OFFSET_HOURS = 5.5
IST_TZ = timezone(timedelta(hours=5, minutes=30))


class RoutingService:
    def calculate_solar_position_details(
        self,
        hour: Optional[float] = None,
        date_str: Optional[str] = DEFAULT_DEMO_DATE,
        latitude_deg: float = PANCHA_RATHAS_LAT_DEG,
        longitude_deg: float = PANCHA_RATHAS_LON_DEG,
        tz_offset_hours: float = IST_OFFSET_HOURS,
    ) -> Dict[str, Any]:
        """
        Computes illustrative NOAA General Solar Position Equations
        (fractional year, equation of time, solar declination, true solar time,
        hour angle, solar elevation, and solar azimuth clockwise from North)
        at Pancha Rathas compound centroid (12.6089511 N, 80.1895901 E, IST).
        """
        effective_date = (date_str or DEFAULT_DEMO_DATE).strip()
        try:
            dt = datetime.strptime(effective_date, "%Y-%m-%d")
        except ValueError as exc:
            raise ValueError(f"Invalid date '{date_str}'. Expected YYYY-MM-DD.") from exc

        if hour is None:
            now_ist = datetime.now(IST_TZ)
            hour = now_ist.hour + now_ist.minute / 60.0 + now_ist.second / 3600.0
        else:
            hour = max(0.0, min(24.0, float(hour)))

        day_of_year = dt.timetuple().tm_yday
        days_in_year = 366 if calendar.isleap(dt.year) else 365

        gamma = (2.0 * math.pi / days_in_year) * (day_of_year - 1 + (hour - 12.0) / 24.0)

        eq_time_min = 229.18 * (
            0.000075
            + 0.001868 * math.cos(gamma)
            - 0.032077 * math.sin(gamma)
            - 0.014615 * math.cos(2.0 * gamma)
            - 0.040849 * math.sin(2.0 * gamma)
        )

        decl_rad = (
            0.006918
            - 0.399912 * math.cos(gamma)
            + 0.070257 * math.sin(gamma)
            - 0.006758 * math.cos(2.0 * gamma)
            + 0.000907 * math.sin(2.0 * gamma)
            - 0.002697 * math.cos(3.0 * gamma)
            + 0.00148 * math.sin(3.0 * gamma)
        )
        decl_deg = math.degrees(decl_rad)

        time_offset_min = eq_time_min + 4.0 * longitude_deg - 60.0 * tz_offset_hours
        true_solar_time_min = (hour * 60.0 + time_offset_min) % 1440.0
        hour_angle_deg = true_solar_time_min / 4.0 - 180.0

        lat_rad = math.radians(latitude_deg)
        ha_rad = math.radians(hour_angle_deg)

        cos_zenith = (
            math.sin(lat_rad) * math.sin(decl_rad)
            + math.cos(lat_rad) * math.cos(decl_rad) * math.cos(ha_rad)
        )
        cos_zenith = max(-1.0, min(1.0, cos_zenith))
        zenith_rad = math.acos(cos_zenith)
        raw_elevation_deg = 90.0 - math.degrees(zenith_rad)
        elevation_deg = max(0.0, raw_elevation_deg)

        sin_zenith = math.sin(zenith_rad)
        if abs(math.cos(lat_rad) * sin_zenith) < 1e-9:
            azimuth_deg = 180.0
        else:
            cos_azimuth = (
                math.sin(decl_rad) - math.sin(lat_rad) * cos_zenith
            ) / (math.cos(lat_rad) * sin_zenith)
            cos_azimuth = max(-1.0, min(1.0, cos_azimuth))
            az_deg = math.degrees(math.acos(cos_azimuth))
            azimuth_deg = (360.0 - az_deg) if hour_angle_deg > 0.0 else az_deg

        return {
            "date": dt.strftime("%Y-%m-%d"),
            "hour": round(hour, 4),
            "latitude_deg": latitude_deg,
            "longitude_deg": longitude_deg,
            "tz_offset_hours": tz_offset_hours,
            "day_of_year": day_of_year,
            "fractional_year_rad": round(gamma, 6),
            "equation_of_time_min": round(eq_time_min, 3),
            "declination_deg": round(decl_deg, 3),
            "hour_angle_deg": round(hour_angle_deg, 3),
            "solar_elevation_deg": round(elevation_deg, 2),
            "raw_solar_elevation_deg": round(raw_elevation_deg, 2),
            "solar_azimuth_deg": round(azimuth_deg, 2),
        }

    def calculate_solar_position(
        self,
        hour: float = None,
        latitude_deg: float = PANCHA_RATHAS_LAT_DEG,
        date_str: str = DEFAULT_DEMO_DATE,
        longitude_deg: float = PANCHA_RATHAS_LON_DEG,
    ) -> Tuple[float, float]:
        details = self.calculate_solar_position_details(
            hour=hour,
            date_str=date_str,
            latitude_deg=latitude_deg,
            longitude_deg=longitude_deg,
        )
        return details["solar_elevation_deg"], details["solar_azimuth_deg"]

    def get_sun_indicator(
        self,
        hour: Optional[float] = None,
        date_str: str = DEFAULT_DEMO_DATE,
    ) -> Dict[str, Any]:
        details = self.calculate_solar_position_details(hour=hour, date_str=date_str)
        elev = details["solar_elevation_deg"]
        if elev <= 0.0:
            intensity = "NIGHT / BELOW HORIZON"
            guidance = "Illustrative indicator: sun below horizon (compound closed after dusk)."
        elif elev > 50.0:
            intensity = "HIGH SOLAR ANGLE"
            guidance = "Illustrative NOAA indicator: high midday sun across the open-air compound."
        elif elev > 25.0:
            intensity = "MODERATE SOLAR ANGLE"
            guidance = "Illustrative NOAA indicator: angled sunlight casting longer granite shadows."
        else:
            intensity = "LOW SOLAR ANGLE"
            guidance = "Illustrative NOAA indicator: low morning/late-afternoon sun angle."

        return {
            **details,
            "solar_model": "NOAA General Solar Position Equations",
            "is_illustrative": True,
            "indicator_note": "Illustrative NOAA sun-position indicator only (elevation and azimuth). No route shade savings or physical irradiance claims.",
            "sun_intensity": intensity,
            "sun_guidance": guidance,
        }

    def get_compound_sequence_distance(
        self,
        db: Session,
        start_id: int = 1,
        target_id: int = 5,
        hour: Optional[float] = None,
        date_str: str = DEFAULT_DEMO_DATE,
    ) -> Dict[str, Any]:
        """
        Returns straight-line Haversine distance between requested compound stops (no interior OSM footways)
        alongside the illustrative NOAA solar indicator. No shaded-vs-sunny route savings claimed.
        """
        nodes = {n.id: n for n in db.query(POINode).order_by(POINode.id).all()}
        if start_id not in nodes or target_id not in nodes:
            raise ValueError(f"Start ID {start_id} or Target ID {target_id} not found in compound.")

        edges = db.query(PathEdge).all()
        edge_dist = {}
        for e in edges:
            edge_dist[(e.source_id, e.target_id)] = e.distance_meters
            edge_dist[(e.target_id, e.source_id)] = e.distance_meters

        step_dir = 1 if target_id >= start_id else -1
        path_ids = list(range(start_id, target_id + step_dir, step_dir))
        total_dist = 0.0
        for i in range(len(path_ids) - 1):
            total_dist += edge_dist.get((path_ids[i], path_ids[i + 1]), 0.0)

        solar_info = self.get_sun_indicator(hour=hour, date_str=date_str)
        return {
            "found": True,
            "path_node_ids": path_ids,
            "path_nodes": [
                {
                    "id": nid,
                    "name": nodes[nid].name,
                    "slug": nodes[nid].slug,
                    "x": nodes[nid].x,
                    "y": nodes[nid].y,
                }
                for nid in path_ids
            ],
            "total_distance_meters": round(total_dist, 1),
            "distance_note": "straight-line estimate (no interior OSM footways mapped inside compound)",
            "compound_note": "Small, walkable Pancha Rathas compound",
            "solar_state": solar_info,
        }

    def get_compound_telemetry(
        self,
        db: Session,
        hour: Optional[float] = None,
        date_str: str = DEFAULT_DEMO_DATE,
    ) -> Dict[str, Any]:
        """
        Single-site NOAA solar indicator + live active visitor counts consumed by
        WebXR UI and the Unity 6 Kiosk (No-SRD simulation mode / Operator HUD).
        """
        solar_info = self.get_sun_indicator(hour=hour, date_str=date_str)
        nodes = db.query(POINode).order_by(POINode.id).all()
        edges = db.query(PathEdge).all()

        active_sessions = db.query(TourSession).filter(TourSession.status == "in_progress").all()
        active_counts: Dict[str, int] = {}
        for sess in active_sessions:
            key = str(sess.current_step)
            active_counts[key] = active_counts.get(key, 0) + 1

        return {
            "found": True,
            "site_name": "Pancha Rathas Complex, Mahabalipuram",
            "compound_note": "Small, walkable monolithic complex (straight-line inter-monument estimates; no interior OSM paths)",
            **solar_info,
            "nodes_count": len(nodes),
            "edges": [
                {
                    "source_id": e.source_id,
                    "target_id": e.target_id,
                    "distance_meters": e.distance_meters,
                    "distance_source": e.distance_source,
                }
                for e in edges
            ],
            "active_visitor_nodes": active_counts,
            "active_tourists_total": len(active_sessions),
        }


routing_service = RoutingService()
