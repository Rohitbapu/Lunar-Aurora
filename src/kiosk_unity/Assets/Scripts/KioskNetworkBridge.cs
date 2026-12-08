using System;
using System.Collections;
using System.Text;
using System.Text.RegularExpressions;
using UnityEngine;
using UnityEngine.Networking;

namespace LunarAurora.Kiosk
{
    [Serializable]
    public class TelemetryResponse
    {
        public string site_name;
        public string compound_note;
        public string date;
        public float hour;
        public float solar_elevation_deg;
        public float solar_azimuth_deg;
        public float declination_deg;
        public float equation_of_time_min;
        public float hour_angle_deg;
        public string solar_model;
        public bool is_illustrative;
        public string indicator_note;
        public string sun_intensity;
        public string sun_guidance;
        public int active_tourists_total;
    }

    [Serializable]
    public class FocusStateResponse
    {
        public int stop_step;
        public string source;
        public int seq;
        public string updated_at;
    }

    [Serializable]
    public class FocusPostBody
    {
        public int stop_step;
        public string source;
    }

    /// <summary>
    /// Handles plain-HTTP LAN communication with FastAPI backend:
    /// - Parses CLI -backend <url> (default http://localhost:8000)
    /// - Polls GET /api/site/focus every 1.25s with monotonic seq + source echo suppression
    /// - Sends POST /api/site/focus {stop_step, source: "kiosk"} when user selects a stop
    /// - Polls GET /api/site/telemetry every 2.0s for illustrative NOAA solar angles
    /// - Operates cleanly offline without crashing when backend is unreachable
    /// </summary>
    public class KioskNetworkBridge : MonoBehaviour
    {
        [Header("Backend Connection (-backend <url> overrides)")]
        public string backendBaseUrl = "http://localhost:8000";
        public float telemetryPollIntervalSeconds = 2.0f;
        public float focusPollIntervalSeconds = 1.25f;

        [Header("NOAA Solar Query Parameters")]
        public string queryDate = "2027-01-11";
        [Range(0.0f, 24.0f)]
        public float queryHour = 12.0f;
        public bool sendQueryHour = true;

        [Header("Live Pancha Rathas Telemetry & Sync State")]
        public bool backendConnected = false;
        public bool focusSyncOnline = false;
        public int lastFocusSeq = 0;
        public int lastSyncedStopStep = 1;
        public string lastFocusSource = "phone";
        public string lastFocusTimestamp = "";
        public string lastFocusLocalTime = "";
        public string lastAttemptLocalTime = "";

        public string siteName = "Pancha Rathas Complex, Mahabalipuram";
        public string currentSolarModel = "NOAA General Solar Position Equations";
        public string currentDate = "2027-01-11";
        public float currentSolarElevation = 55.23f;
        public float currentSolarAzimuth = 173.33f;
        public float currentDeclinationDeg = -21.93f;
        public float currentEquationOfTimeMin = -7.13f;
        public float currentHourAngleDeg = -4.09f;
        public string currentSunIntensity = "OFFLINE LOCAL NOAA";
        public string sunGuidance = "Backend offline: local NOAA math active.";
        public int activeTouristsTotal = 0;
        public int[] activeVisitorCountsPerStop = new int[5];

        public event Action<int, FocusStateResponse> OnPhoneFocusChanged;

        private bool wasSyncOnline = true;
        private bool initialPollCompleted = false;
        private bool telemetryInFlight = false;
        private bool focusPollInFlight = false;
        private bool initialFocusSynced = false;
        private float lastManualFetchTime = -10.0f;

        void Awake()
        {
            ApplyBackendCliArg();
        }

        private void ApplyBackendCliArg()
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length; i++)
            {
                string a = args[i] ?? "";
                if (string.Equals(a, "-backend", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                {
                    SetBackendUrl(args[i + 1]);
                    break;
                }
                if (a.StartsWith("-backend=", StringComparison.OrdinalIgnoreCase))
                {
                    SetBackendUrl(a.Substring("-backend=".Length));
                    break;
                }
            }
            Debug.Log($"[KioskNetworkBridge] Using backend URL: {backendBaseUrl}");
        }

        public void SetBackendUrl(string rawUrl)
        {
            if (string.IsNullOrWhiteSpace(rawUrl)) return;
            backendBaseUrl = rawUrl.Trim().TrimEnd('/');
        }

        void Start()
        {
            StartCoroutine(PollTelemetryLoop());
            StartCoroutine(PollFocusLoop());
        }

        public void SetSolarQuery(string dateStr, float hourVal, bool forceFetchNow = false)
        {
            if (!string.IsNullOrEmpty(dateStr)) queryDate = dateStr.Trim();
            queryHour = Mathf.Clamp(hourVal, 0.0f, 24.0f);
            sendQueryHour = true;

            if (forceFetchNow && !telemetryInFlight && Time.unscaledTime - lastManualFetchTime > 0.12f)
            {
                lastManualFetchTime = Time.unscaledTime;
                StartCoroutine(FetchSiteTelemetry());
            }
        }

        public void PostFocusUpdate(int stopStep)
        {
            if (stopStep < 1 || stopStep > 5) return;
            lastSyncedStopStep = stopStep;
            StartCoroutine(SendFocusPostCoroutine(stopStep));
        }

        private IEnumerator SendFocusPostCoroutine(int stopStep)
        {
            string url = $"{backendBaseUrl}/api/site/focus";
            string jsonBody = JsonUtility.ToJson(new FocusPostBody { stop_step = stopStep, source = "kiosk" });
            byte[] bodyRaw = Encoding.UTF8.GetBytes(jsonBody);

            using (UnityWebRequest req = new UnityWebRequest(url, "POST"))
            {
                req.uploadHandler = new UploadHandlerRaw(bodyRaw);
                req.downloadHandler = new DownloadHandlerBuffer();
                req.SetRequestHeader("Content-Type", "application/json");
                req.timeout = 2;

                yield return req.SendWebRequest();

                lastAttemptLocalTime = DateTime.Now.ToString("HH:mm:ss");
                if (req.result == UnityWebRequest.Result.Success)
                {
                    focusSyncOnline = true;
                    lastFocusLocalTime = lastAttemptLocalTime;
                    FocusStateResponse resp = JsonUtility.FromJson<FocusStateResponse>(req.downloadHandler.text);
                    if (resp != null && resp.seq > lastFocusSeq)
                    {
                        lastFocusSeq = resp.seq;
                        lastFocusSource = resp.source;
                        lastFocusTimestamp = resp.updated_at;
                        initialFocusSynced = true;
                    }
                    Debug.Log($"[KioskNetworkBridge] POST /api/site/focus stop={stopStep} seq={(resp != null ? resp.seq : -1)}");
                }
                else
                {
                    focusSyncOnline = false;
                }
            }
        }

        private IEnumerator PollFocusLoop()
        {
            while (true)
            {
                if (!focusPollInFlight)
                {
                    yield return FetchSiteFocus();
                }
                yield return new WaitForSecondsRealtime(focusPollIntervalSeconds);
            }
        }

        private IEnumerator FetchSiteFocus()
        {
            focusPollInFlight = true;
            string url = $"{backendBaseUrl}/api/site/focus";
            using (UnityWebRequest req = UnityWebRequest.Get(url))
            {
                req.timeout = 2;
                yield return req.SendWebRequest();

                lastAttemptLocalTime = DateTime.Now.ToString("HH:mm:ss");
                if (req.result == UnityWebRequest.Result.Success)
                {
                    if (!focusSyncOnline || !initialPollCompleted)
                    {
                        Debug.Log($"[KioskNetworkBridge] LAN SYNC ONLINE ({backendBaseUrl} at {lastAttemptLocalTime})");
                    }
                    initialPollCompleted = true;
                    focusSyncOnline = true;
                    lastFocusLocalTime = lastAttemptLocalTime;
                    try
                    {
                        FocusStateResponse resp = JsonUtility.FromJson<FocusStateResponse>(req.downloadHandler.text);
                        if (resp != null && resp.stop_step >= 1 && resp.stop_step <= 5)
                        {
                            if (!initialFocusSynced)
                            {
                                initialFocusSynced = true;
                                bool shouldApplyBoot = resp.seq > lastFocusSeq && string.Equals(resp.source, "phone", StringComparison.OrdinalIgnoreCase);
                                if (resp.seq > lastFocusSeq) lastFocusSeq = resp.seq;
                                lastFocusSource = resp.source;
                                lastFocusTimestamp = resp.updated_at;
                                if (shouldApplyBoot)
                                {
                                    lastSyncedStopStep = resp.stop_step;
                                    Debug.Log($"[KioskNetworkBridge] Focus sync applied from phone -> stop {resp.stop_step} (seq={resp.seq})");
                                    OnPhoneFocusChanged?.Invoke(resp.stop_step, resp);
                                }
                            }
                            else if (resp.seq > lastFocusSeq)
                            {
                                lastFocusSeq = resp.seq;
                                lastFocusSource = resp.source;
                                lastFocusTimestamp = resp.updated_at;
                                // Echo suppression: ignore own 'kiosk' updates; fly only on 'phone' changes
                                if (string.Equals(resp.source, "phone", StringComparison.OrdinalIgnoreCase))
                                {
                                    lastSyncedStopStep = resp.stop_step;
                                    Debug.Log($"[KioskNetworkBridge] Focus sync applied from phone -> stop {resp.stop_step} (seq={resp.seq})");
                                    OnPhoneFocusChanged?.Invoke(resp.stop_step, resp);
                                }
                            }
                        }
                    }
                    catch (Exception)
                    {
                        // Ignore transient malformed payload cleanly
                    }
                }
                else
                {
                    if (focusSyncOnline || !initialPollCompleted)
                    {
                        Debug.Log($"[KioskNetworkBridge] LAN SYNC OFFLINE ({req.error} at {lastAttemptLocalTime}) -> switching to Local Mode without crash.");
                    }
                    initialPollCompleted = true;
                    focusSyncOnline = false;
                }
            }
            focusPollInFlight = false;
        }

        private IEnumerator PollTelemetryLoop()
        {
            while (true)
            {
                if (!telemetryInFlight)
                {
                    yield return FetchSiteTelemetry();
                }
                yield return new WaitForSecondsRealtime(telemetryPollIntervalSeconds);
            }
        }

        private IEnumerator FetchSiteTelemetry()
        {
            telemetryInFlight = true;
            string dateParam = UnityWebRequest.EscapeURL(string.IsNullOrEmpty(queryDate) ? "2027-01-11" : queryDate);
            string hourParam = sendQueryHour ? $"&hour={queryHour:F2}" : "";
            string url = $"{backendBaseUrl}/api/site/telemetry?date={dateParam}{hourParam}";

            using (UnityWebRequest req = UnityWebRequest.Get(url))
            {
                req.timeout = 2;
                yield return req.SendWebRequest();

                if (req.result == UnityWebRequest.Result.Success)
                {
                    try
                    {
                        string rawJson = req.downloadHandler.text;
                        TelemetryResponse data = JsonUtility.FromJson<TelemetryResponse>(rawJson);
                        if (data != null)
                        {
                            backendConnected = true;
                            if (!string.IsNullOrEmpty(data.site_name)) siteName = data.site_name;
                            currentDate = string.IsNullOrEmpty(data.date) ? queryDate : data.date;
                            currentSolarElevation = data.solar_elevation_deg;
                            currentSolarAzimuth = data.solar_azimuth_deg;
                            currentDeclinationDeg = data.declination_deg;
                            currentEquationOfTimeMin = data.equation_of_time_min;
                            currentHourAngleDeg = data.hour_angle_deg;
                            currentSolarModel = string.IsNullOrEmpty(data.solar_model) ? "NOAA General Solar Position Equations" : data.solar_model;
                            currentSunIntensity = data.sun_intensity;
                            sunGuidance = string.IsNullOrEmpty(data.sun_guidance) ? data.indicator_note : data.sun_guidance;
                            activeTouristsTotal = data.active_tourists_total;
                            ParseStopCounts(rawJson);
                        }
                    }
                    catch (Exception)
                    {
                        // Keep last good telemetry values cleanly
                    }
                }
                else
                {
                    backendConnected = false;
                }
            }
            telemetryInFlight = false;
        }

        private void ParseStopCounts(string json)
        {
            for (int i = 0; i < 5; i++) activeVisitorCountsPerStop[i] = 0;
            Match blockMatch = Regex.Match(json, "\"active_visitor_nodes\"\\s*:\\s*\\{([^}]*)\\}");
            if (!blockMatch.Success) return;

            string inner = blockMatch.Groups[1].Value;
            foreach (Match m in Regex.Matches(inner, "\"(\\d+)\"\\s*:\\s*(\\d+)"))
            {
                if (int.TryParse(m.Groups[1].Value, out int stopIdx) && int.TryParse(m.Groups[2].Value, out int count))
                {
                    if (stopIdx >= 1 && stopIdx <= 5)
                    {
                        activeVisitorCountsPerStop[stopIdx - 1] = count;
                    }
                }
            }
        }
    }
}
