%% STATUS: NOT RUN (Reference NOAA General Solar Position Equations script for MATLAB)
% Team Lunar Aurora - Pancha Rathas Single-Site Guide (Mahabalipuram)
% Coordinates: Pancha Rathas compound centroid (OSM way/103082949, ODbL)
%   Latitude  = 12.6089511 deg N
%   Longitude = 80.1895901 deg E
%   Timezone  = IST (UTC+5.5)
%
% Mirrors the exact NOAA General Solar Position Equations running in Python at:
%   src/backend/app/services/routing_service.py
% and in C# offline fallback at:
%   src/kiosk_unity/Assets/Scripts/KioskNoaaLightingController.cs
%
% NOTE: This MATLAB .m file is provided as an external MathWorks positioning &
% validation artifact and has NOT BEEN EXECUTED in MATLAB in this repository.

PANCHA_LAT_DEG = 12.6089511;
PANCHA_LON_DEG = 80.1895901;
IST_OFFSET_HOURS = 5.5;

date_iso = '2027-01-11';
dt = datetime(date_iso, 'InputFormat', 'yyyy-MM-dd');
day_of_year = day(dt, 'dayofyear');
days_in_year = 365 + double(mod(year(dt), 4) == 0 && (mod(year(dt), 100) ~= 0 || mod(year(dt), 400) == 0));

hours_ist = [9.0, 12.0, 16.0];

fprintf('%% Illustrative NOAA Solar Position Check (%s, NOT RUN log output)\n', date_iso);
fprintf('%% Hour_IST | Elev_deg | Azim_deg | Decl_deg | EoT_min\n');

for k = 1:numel(hours_ist)
    hr = hours_ist(k);
    gamma = (2.0 * pi / days_in_year) * (day_of_year - 1.0 + (hr - 12.0) / 24.0);

    eqtime = 229.18 * (0.000075 + 0.001868 * cos(gamma) - 0.032077 * sin(gamma) ...
        - 0.014615 * cos(2 * gamma) - 0.040849 * sin(2 * gamma));

    decl_rad = 0.006918 - 0.399912 * cos(gamma) + 0.070257 * sin(gamma) ...
        - 0.006758 * cos(2 * gamma) + 0.000907 * sin(2 * gamma) ...
        - 0.002697 * cos(3 * gamma) + 0.00148 * sin(3 * gamma);

    time_offset = eqtime + 4.0 * PANCHA_LON_DEG - 60.0 * IST_OFFSET_HOURS;
    tst = mod(hr * 60.0 + time_offset, 1440.0);
    ha_deg = (tst / 4.0) - 180.0;
    if ha_deg < -180.0
        ha_deg = ha_deg + 360.0;
    end
    ha_rad = deg2rad(ha_deg);
    lat_rad = deg2rad(PANCHA_LAT_DEG);

    cos_zenith = max(-1.0, min(1.0, sin(lat_rad) * sin(decl_rad) + cos(lat_rad) * cos(decl_rad) * cos(ha_rad)));
    zenith_rad = acos(cos_zenith);
    zenith_deg = rad2deg(zenith_rad);
    el_deg = 90.0 - zenith_deg;

    denom = max(1e-7, cos(lat_rad) * sin(zenith_rad));
    cos_az = max(-1.0, min(1.0, (sin(lat_rad) * cos_zenith - sin(decl_rad)) / denom));
    az_part = rad2deg(acos(cos_az));
    if ha_deg > 0.0
        az_deg = mod(az_part + 180.0, 360.0);
    else
        az_deg = mod(540.0 - az_part, 360.0);
    end

    fprintf('%8.1f | %8.2f | %8.2f | %8.2f | %7.2f\n', hr, el_deg, az_deg, rad2deg(decl_rad), eqtime);
end
