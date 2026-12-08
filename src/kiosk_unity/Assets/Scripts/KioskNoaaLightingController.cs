using System;
using UnityEngine;

namespace LunarAurora.Kiosk
{
    /// <summary>
    /// Illustrative NOAA General Solar Position lighting controller for the Pancha Rathas compound.
    /// Synchronizes directional sun angle & soft shadows with /api/site/telemetry when online, and
    /// computes the identical pure-NOAA elevation/azimuth offline without blocking interaction.
    /// </summary>
    public class KioskNoaaLightingController : MonoBehaviour
    {
        public const double PANCHA_LAT_DEG = 12.6089511;
        public const double PANCHA_LON_DEG = 80.1895901;
        public const double IST_OFFSET_HOURS = 5.5;

        [Header("Scene Lighting References")]
        public Light directionalSunLight;
        public Material skyboxMaterial;
        public KioskNetworkBridge networkBridge;

        [Header("Illustrative NOAA Date & Time (IST)")]
        public string simulatedDate = "2027-01-11";
        [Range(6.0f, 18.0f)]
        public float simulatedHour = 12.0f;
        public bool useLiveBackendTelemetry = true;

        public float EffectiveElevationDeg { get; private set; } = 55.23f;
        public float EffectiveAzimuthDeg { get; private set; } = 173.33f;
        public bool UsingBackendTelemetry { get; private set; } = false;

        private float lastQueryPushTime = -5f;

        void Awake()
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length; i++)
            {
                string a = args[i] ?? "";
                if (string.Equals(a, "-hour", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                {
                    if (float.TryParse(args[i + 1], out float parsedH))
                    {
                        simulatedHour = Mathf.Clamp(parsedH, 5.5f, 18.5f);
                    }
                }
                else if (string.Equals(a, "-date", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                {
                    if (!string.IsNullOrWhiteSpace(args[i + 1])) simulatedDate = args[i + 1].Trim();
                }
            }
            if (networkBridge != null)
            {
                networkBridge.queryDate = simulatedDate;
                networkBridge.queryHour = simulatedHour;
            }
        }

        void Start()
        {
            if (skyboxMaterial != null)
            {
                RenderSettings.skybox = skyboxMaterial;
            }
            if (directionalSunLight != null)
            {
                RenderSettings.sun = directionalSunLight;
            }
            ApplySolarLighting();
        }

        public void SetSolarDateTime(string dateStr, float hourIst, bool pushBackend)
        {
            if (!string.IsNullOrEmpty(dateStr)) simulatedDate = dateStr.Trim();
            simulatedHour = Mathf.Clamp(hourIst, 5.5f, 18.5f);

            if (pushBackend && networkBridge != null && Time.unscaledTime - lastQueryPushTime > 0.12f)
            {
                lastQueryPushTime = Time.unscaledTime;
                networkBridge.SetSolarQuery(simulatedDate, simulatedHour, true);
            }
            ApplySolarLighting();
        }

        void Update()
        {
            ApplySolarLighting();
        }

        public void ApplySolarLighting()
        {
            if (directionalSunLight == null) return;

            float elDeg;
            float azDeg;

            if (useLiveBackendTelemetry && networkBridge != null && networkBridge.backendConnected)
            {
                elDeg = networkBridge.currentSolarElevation;
                azDeg = networkBridge.currentSolarAzimuth;
                UsingBackendTelemetry = true;
            }
            else
            {
                ComputeNoaaSolarPosition(simulatedDate, simulatedHour, out elDeg, out azDeg);
                UsingBackendTelemetry = false;
            }

            EffectiveElevationDeg = elDeg;
            EffectiveAzimuthDeg = azDeg;

            // Unity world axes: +X East, +Y Up, +Z North (NOAA azimuth clockwise from North)
            float elRad = elDeg * Mathf.Deg2Rad;
            float azRad = azDeg * Mathf.Deg2Rad;
            Vector3 toSunDir = new Vector3(
                Mathf.Cos(elRad) * Mathf.Sin(azRad),
                Mathf.Sin(elRad),
                Mathf.Cos(elRad) * Mathf.Cos(azRad)
            );
            if (toSunDir.sqrMagnitude < 0.0001f) toSunDir = Vector3.up;

            if (skyboxMaterial != null && RenderSettings.skybox != skyboxMaterial)
            {
                RenderSettings.skybox = skyboxMaterial;
            }
            if (RenderSettings.sun != directionalSunLight)
            {
                RenderSettings.sun = directionalSunLight;
            }

            // Directional light points FROM sun TOWARD scene (-toSunDir)
            Vector3 lightForward = -toSunDir.normalized;
            directionalSunLight.transform.rotation = Quaternion.LookRotation(lightForward, Vector3.up);
            directionalSunLight.shadows = LightShadows.Soft;

            float normEl = Mathf.Clamp01(elDeg / 60.0f);
            Color warmSunset = new Color(1.00f, 0.56f, 0.26f);
            Color middaySun = new Color(1.00f, 0.94f, 0.84f);
            directionalSunLight.color = Color.Lerp(warmSunset, middaySun, Mathf.SmoothStep(0.05f, 0.65f, normEl));
            directionalSunLight.intensity = elDeg <= 0.2f ? 0.12f : Mathf.Lerp(0.84f, 1.24f, normEl);

            // Soft horizon coastal haze tuned to sun angle (blends far sand dunes smoothly into skybox)
            RenderSettings.ambientLight = Color.Lerp(new Color(0.30f, 0.26f, 0.28f), new Color(0.49f, 0.54f, 0.61f), normEl);
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogStartDistance = Mathf.Lerp(42f, 68f, normEl);
            RenderSettings.fogEndDistance = Mathf.Lerp(175f, 235f, normEl);
            RenderSettings.fogColor = Color.Lerp(new Color(0.88f, 0.62f, 0.42f), new Color(0.76f, 0.85f, 0.93f), normEl);

            if (skyboxMaterial != null && skyboxMaterial.HasProperty("_AtmosphereThickness"))
            {
                skyboxMaterial.SetFloat("_AtmosphereThickness", Mathf.Lerp(1.42f, 0.66f, normEl));
                skyboxMaterial.SetFloat("_Exposure", Mathf.Lerp(0.85f, 1.06f, normEl));
            }
        }

        public static void ComputeNoaaSolarPosition(string dateStr, float hourIst, out float elevationDeg, out float azimuthDeg)
        {
            DateTime dt;
            if (!DateTime.TryParse(dateStr, out dt))
            {
                dt = new DateTime(2027, 1, 11);
            }
            double hour = Math.Max(0.0, Math.Min(24.0, hourIst));
            int dayOfYear = dt.DayOfYear;
            int daysInYear = DateTime.IsLeapYear(dt.Year) ? 366 : 365;

            double gamma = (2.0 * Math.PI / daysInYear) * (dayOfYear - 1.0 + (hour - 12.0) / 24.0);
            double eqTimeMin = 229.18 * (
                0.000075
                + 0.001868 * Math.Cos(gamma)
                - 0.032077 * Math.Sin(gamma)
                - 0.014615 * Math.Cos(2.0 * gamma)
                - 0.040849 * Math.Sin(2.0 * gamma)
            );
            double declRad = (
                0.006918
                - 0.399912 * Math.Cos(gamma)
                + 0.070257 * Math.Sin(gamma)
                - 0.006758 * Math.Cos(2.0 * gamma)
                + 0.000907 * Math.Sin(2.0 * gamma)
                - 0.002697 * Math.Cos(3.0 * gamma)
                + 0.00148 * Math.Sin(3.0 * gamma)
            );

            double timeOffsetMin = eqTimeMin + 4.0 * PANCHA_LON_DEG - 60.0 * IST_OFFSET_HOURS;
            double trueSolarTimeMin = (hour * 60.0 + timeOffsetMin) % 1440.0;
            if (trueSolarTimeMin < 0) trueSolarTimeMin += 1440.0;
            double haDeg = trueSolarTimeMin / 4.0 - 180.0;

            double latRad = PANCHA_LAT_DEG * (Math.PI / 180.0);
            double haRad = haDeg * (Math.PI / 180.0);

            double cosZenith = Math.Sin(latRad) * Math.Sin(declRad) + Math.Cos(latRad) * Math.Cos(declRad) * Math.Cos(haRad);
            cosZenith = Math.Max(-1.0, Math.Min(1.0, cosZenith));
            double zenithRad = Math.Acos(cosZenith);
            elevationDeg = (float)Math.Max(0.0, 90.0 - zenithRad * (180.0 / Math.PI));

            double sinZenith = Math.Sin(zenithRad);
            if (Math.Abs(Math.Cos(latRad) * sinZenith) < 1e-9)
            {
                azimuthDeg = 180.0f;
            }
            else
            {
                double cosAz = (Math.Sin(declRad) - Math.Sin(latRad) * cosZenith) / (Math.Cos(latRad) * sinZenith);
                cosAz = Math.Max(-1.0, Math.Min(1.0, cosAz));
                double az = Math.Acos(cosAz) * (180.0 / Math.PI);
                azimuthDeg = (float)(haDeg > 0.0 ? 360.0 - az : az);
            }
        }
    }
}
