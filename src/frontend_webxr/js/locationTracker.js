/**
 * Real-Time Site-Level GPS Helper & Pancha Rathas Demo Simulator for Lunar Aurora
 * - Per-stop GPS arrival_radius_m is RETIRED (structures are a few metres apart inside a compact granite compound).
 * - Stop progression uses tap, I'M HERE check-in, and card scan only.
 * - Includes ONE optional site-level geofence (~120 m around OSM compound centroid; NOT FIELD-TESTED).
 * - App remains 100% usable with location permission denied.
 */
class LocationTracker {
  constructor() {
    this.watchId = null;
    this.currentLat = null;
    this.currentLon = null;
    this.accuracyMeters = null;
    // OpenStreetMap way/103082949 compound polygon centroid (ODbL)
    this.originLat = 12.6089511;
    this.originLon = 80.1895901;
    this.isTracking = false;
    this.hasGpsFix = false;
    this.isSimulated = false;
    this.demoModeActive = false;
    this.simulatedHour = 12.0;
    this.simulatedDate = '2027-01-11';
    this.permissionState = 'unknown';

    this.userSiteX = 0;
    this.userSiteY = 0;

    // Single optional site-level check (~120 m radius; NOT FIELD-TESTED), updated from /api/site/overview
    this.siteGeofence = {
      name: "Pancha Rathas Complex",
      latitude: 12.6089511,
      longitude: 80.1895901,
      radiusM: 120.0,
      status: "NOT FIELD-TESTED",
      message: "You appear to be at the Pancha Rathas",
    };

    // 5 Pancha Rathas building centroids from OpenStreetMap (ODbL)
    this.stopsReference = [
      { step: 1, name: "Draupadi Ratha", x: 14.20, y: 6.07, lat: 12.6090056, lon: 80.1897208 },
      { step: 2, name: "Arjuna Ratha", x: 10.12, y: 1.20, lat: 12.6089619, lon: 80.1896833 },
      { step: 3, name: "Nakula Sahadeva Ratha", x: -2.90, y: 4.72, lat: 12.6089935, lon: 80.1895634 },
      { step: 4, name: "Bhima Ratha", x: 0.79, y: -12.16, lat: 12.6088419, lon: 80.1895974 },
      { step: 5, name: "Dharmaraja Ratha", x: -8.42, y: -28.25, lat: 12.6086972, lon: 80.1895126 }
    ];
    this.siteGeometryLoaded = false;

    this.onLocationUpdated = null;
    this.onSiteGeofenceEvaluated = null;
  }

  /**
   * Populates stop coordinates and optional 120m site geofence from /api/site/overview.
   */
  loadSiteGeometryFromApi(overview) {
    if (!overview || typeof overview !== 'object') return false;
    if (overview.site_geofence) {
      const g = overview.site_geofence;
      this.siteGeofence = {
        name: g.name || "Pancha Rathas Complex",
        latitude: Number.isFinite(Number(g.latitude)) ? Number(g.latitude) : this.originLat,
        longitude: Number.isFinite(Number(g.longitude)) ? Number(g.longitude) : this.originLon,
        radiusM: Number.isFinite(Number(g.radius_m)) ? Number(g.radius_m) : 120.0,
        status: g.status || "NOT FIELD-TESTED",
        message: g.message || "You appear to be at the Pancha Rathas",
      };
      this.originLat = this.siteGeofence.latitude;
      this.originLon = this.siteGeofence.longitude;
    }

    const items = Array.isArray(overview.nodes) ? overview.nodes : [];
    let updated = 0;
    for (const item of items) {
      const step = Number(item.id || item.step_number);
      const target = this.stopsReference.find(s => s.step === step);
      if (!target) continue;
      if (item.name) target.name = item.name;
      if (Number.isFinite(Number(item.latitude))) target.lat = Number(item.latitude);
      if (Number.isFinite(Number(item.longitude))) target.lon = Number(item.longitude);
      if (Number.isFinite(Number(item.x))) target.x = Number(item.x);
      if (Number.isFinite(Number(item.y))) target.y = Number(item.y);
      updated++;
    }
    this.siteGeometryLoaded = updated > 0;
    return this.siteGeometryLoaded;
  }

  _haversineMeters(lat1, lon1, lat2, lon2) {
    const R = 6371000.0;
    const p1 = (lat1 * Math.PI) / 180.0;
    const p2 = (lat2 * Math.PI) / 180.0;
    const dp = ((lat2 - lat1) * Math.PI) / 180.0;
    const dl = ((lon2 - lon1) * Math.PI) / 180.0;
    const a = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
    return 2.0 * R * Math.asin(Math.sqrt(a));
  }

  /**
   * Optional compound-level proximity check (~120 m around OSM compound centroid).
   * Labelled NOT FIELD-TESTED. Does NOT auto-advance stops.
   */
  checkSiteGeofence(lat, lon) {
    if (!Number.isFinite(lat) || !Number.isFinite(lon)) return null;
    const g = this.siteGeofence;
    const distM = this._haversineMeters(lat, lon, g.latitude, g.longitude);
    return {
      inside: distM <= g.radiusM,
      distanceMeters: distM,
      radiusMeters: g.radiusM,
      message: g.message,
      status: g.status,
    };
  }

  async checkPermissionStatus() {
    if (this.demoModeActive) return 'denied';
    if (navigator.permissions && navigator.permissions.query) {
      try {
        const result = await navigator.permissions.query({ name: 'geolocation' });
        this.permissionState = result.state;
        if (result.state === 'granted' && !this.demoModeActive) {
          this.requestGpsFix();
        } else if (result.state === 'denied') {
          this.handleGpsError({ code: 1 });
        }
        result.onchange = () => {
          this.permissionState = result.state;
          if (result.state === 'granted' && !this.demoModeActive) {
            this.requestGpsFix();
          } else if (result.state === 'denied') {
            this.handleGpsError({ code: 1 });
          }
        };
        return result.state;
      } catch (e) {}
    }
    return 'unknown';
  }

  requestGpsFix(highAccuracy = true) {
    if (this.demoModeActive) return;
    if (!navigator.geolocation) {
      this.useSimulatedGps();
      return;
    }

    const gpsLabel = document.getElementById('gps-coords-label');
    if (gpsLabel && !this.hasGpsFix) gpsLabel.textContent = "GPS: Locating...";

    navigator.geolocation.getCurrentPosition(
      (pos) => {
        this.isSimulated = false;
        this.handleGpsUpdate(pos);
        this.startContinuousWatch(highAccuracy);
      },
      (err) => {
        if (highAccuracy && (err.code === 2 || err.code === 3)) {
          this.requestGpsFix(false);
          return;
        }
        this.handleGpsError(err);
      },
      { enableHighAccuracy: highAccuracy, maximumAge: highAccuracy ? 1000 : 10000, timeout: 8000 }
    );
  }

  startContinuousWatch(highAccuracy = true) {
    if (this.watchId !== null) return;
    this.watchId = navigator.geolocation.watchPosition(
      (pos) => {
        if (!this.isSimulated) this.handleGpsUpdate(pos);
      },
      (err) => { if (err.code === 1) this.handleGpsError(err); },
      { enableHighAccuracy: highAccuracy, maximumAge: 2500, timeout: 12000 }
    );
    this.isTracking = true;
  }

  handleGpsUpdate(position) {
    const lat = position.coords.latitude;
    const lon = position.coords.longitude;
    const accuracy = Math.round(position.coords.accuracy || 10);

    this.hasGpsFix = true;
    this.permissionState = 'granted';
    this.currentLat = lat;
    this.currentLon = lon;
    this.accuracyMeters = accuracy;

    if (this.originLat === null) {
      this.originLat = lat;
      this.originLon = lon;
    }

    const deltaLatMeters = (lat - this.originLat) * 111320.0;
    const deltaLonMeters = (lon - this.originLon) * (111320.0 * Math.cos((lat * Math.PI) / 180.0));
    this.userSiteX = deltaLonMeters;
    this.userSiteY = deltaLatMeters;

    this.evaluateSiteGeofence();

    const gpsLabel = document.getElementById('gps-coords-label');
    if (gpsLabel) gpsLabel.textContent = `GPS: ±${accuracy}m`;

    if (this.onLocationUpdated) {
      this.onLocationUpdated({
        lat: this.currentLat,
        lon: this.currentLon,
        accuracy: this.accuracyMeters,
        siteX: this.userSiteX,
        siteY: this.userSiteY
      });
    }
  }

  handleGpsError(error) {
    const gpsLabel = document.getElementById('gps-coords-label');
    this.hasGpsFix = false;
    if (error && error.code === 1) {
      this.permissionState = 'denied';
      if (gpsLabel && !this.demoModeActive) gpsLabel.textContent = "GPS: Off (use I'M HERE)";
    } else {
      if (gpsLabel && !this.demoModeActive) gpsLabel.textContent = "GPS: Unavailable";
    }
    this.syncToCurrentStop();
  }

  useSimulatedGps() {
    this.hasGpsFix = true;
    this.isSimulated = true;
    this.accuracyMeters = 2.5;
    this.syncToCurrentStop();
  }

  syncToCurrentStop() {
    if (!this.isSimulated && this.currentLat !== null) return;
    if (typeof window !== 'undefined' && window.tourManager && window.tourManager.currentStopData) {
      const s = window.tourManager.currentStopData;
      this.userSiteX = Number.isFinite(Number(s.x)) ? Number(s.x) : 14.20;
      this.userSiteY = Number.isFinite(Number(s.y)) ? Number(s.y) : 6.07;
    }
  }

  activateDemoMode(initialStep = 1) {
    this.demoModeActive = true;
    this.isSimulated = true;
    if (this.watchId !== null && typeof navigator !== 'undefined' && navigator.geolocation) {
      navigator.geolocation.clearWatch(this.watchId);
      this.watchId = null;
    }
    return this.teleportToStop(initialStep, false);
  }

  /**
   * Jury Table Indoor Demo Mode: places visitor pin at target Pancha Rathas monument.
   */
  teleportToStop(stepNumber, showNotice = true) {
    const target = this.stopsReference.find(s => s.step === Number(stepNumber));
    if (!target) return null;

    this.demoModeActive = true;
    this.isSimulated = true;
    this.hasGpsFix = true;
    this.accuracyMeters = 2.5;
    this.currentLat = target.lat;
    this.currentLon = target.lon;
    this.userSiteX = target.x;
    this.userSiteY = target.y;

    if (typeof document !== 'undefined') {
      const gpsLabel = document.getElementById('gps-coords-label');
      if (gpsLabel) gpsLabel.textContent = `DEMO MODE (±2.5m)`;
    }

    if (this.onLocationUpdated) {
      this.onLocationUpdated({
        lat: this.currentLat,
        lon: this.currentLon,
        accuracy: 2.5,
        siteX: this.userSiteX,
        siteY: this.userSiteY
      });
    }

    if (showNotice && typeof showNotification === 'function') {
      showNotification(`DEMO MODE: Viewing Stop ${target.step} (${target.name})`);
    }
    return target;
  }

  evaluateSiteGeofence() {
    if (!Number.isFinite(this.currentLat) || !Number.isFinite(this.currentLon)) return null;
    const result = this.checkSiteGeofence(this.currentLat, this.currentLon);
    if (this.onSiteGeofenceEvaluated) {
      this.onSiteGeofenceEvaluated(result);
    }
    return result;
  }

  getDistanceToStop(stepNumber) {
    const target = this.stopsReference.find(s => s.step === stepNumber);
    if (!target) return 50;
    return Math.round(Math.hypot(this.userSiteX - target.x, this.userSiteY - target.y));
  }
}

window.locationTracker = new LocationTracker();
