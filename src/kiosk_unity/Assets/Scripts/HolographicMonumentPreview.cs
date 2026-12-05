using System.Collections.Generic;
using UnityEngine;

namespace LunarAurora.Kiosk
{
    public enum HeritageExhibitType
    {
        DraupadiRatha = 0,
        ArjunaRatha = 1,
        NakulaSahadevaRatha = 2,
        BhimaRatha = 3,
        DharmarajaRatha = 4
    }

    /// <summary>
    /// Procedural illustrative 3D shapes for the 5 Pancha Rathas structures scaled for the Kiosk viewport.
    /// Explicitly labeled "Illustrative model" — NOT survey scans or date-specific reconstructions.
    /// </summary>
    public class HolographicMonumentPreview : MonoBehaviour
    {
        [Header("Exhibit Control")]
        public HeritageExhibitType activeExhibit = HeritageExhibitType.DraupadiRatha;
        public bool autoRotate = true;
        public float rotationSpeed = 14.0f;

        [Header("Exploded Layer Inspection")]
        public bool isExploded = false;
        public float animationSpeed = 3.5f;

        [Header("Directional Light & NOAA Telemetry")]
        public Light directionalSunLight;
        public string simulatedDate = "2027-01-11";
        [Range(6.0f, 18.0f)]
        public float simulatedHour = 12.0f;
        public bool animateSunCycle = true;
        public KioskNetworkBridge telemetryBridge;
        private float lastBridgePushHour = -1.0f;

        private Transform exhibitContainer;
        private GameObject[] exhibitRoots = new GameObject[5];

        private Transform dharmarajaSpireGroup;
        private Transform dharmarajaPillarsGroup;
        private Vector3 spireBaseLocalPos;

        private Transform[] visitorPins = new Transform[5];

        private float currentYaw = 25f;
        private float currentPitch = 8f;
        private bool isDragging = false;
        private Vector3 lastMousePos;

        private Material sandstoneMat;
        private Material darkGraniteMat;
        private Material accentGoldMat;
        private Material glowingCyanMat;

        void Start()
        {
            CreateMaterials();

            GameObject containerObj = new GameObject("ExhibitTurntableRoot");
            containerObj.transform.SetParent(this.transform, false);
            containerObj.transform.localPosition = new Vector3(-0.02f, -0.02f, 0f);
            exhibitContainer = containerObj.transform;

            BuildDraupadiRathaIllustrative();
            BuildArjunaRathaIllustrative();
            BuildNakulaSahadevaRathaIllustrative();
            BuildBhimaRathaIllustrative();
            BuildDharmarajaRathaIllustrative();
            BuildCompoundPlinthRing();
            BuildLiveCrowdTelemetryPins();

            SelectExhibit(activeExhibit);
        }

        void Update()
        {
            HandleManualInspection();

            if (autoRotate && !isDragging && exhibitContainer != null)
            {
                currentYaw += rotationSpeed * Time.deltaTime;
            }
            if (exhibitContainer != null)
            {
                exhibitContainer.localRotation = Quaternion.Euler(currentPitch, currentYaw, 0f);
            }

            HandleExplodedView();
            UpdateTelemetryVisuals();

            if (directionalSunLight != null)
            {
                if (animateSunCycle)
                {
                    simulatedHour += Time.deltaTime * 0.45f;
                    if (simulatedHour > 18.0f) simulatedHour = 6.0f;
                }
                if (telemetryBridge != null && Mathf.Abs(simulatedHour - lastBridgePushHour) >= 0.25f)
                {
                    lastBridgePushHour = simulatedHour;
                    telemetryBridge.SetSolarQuery(simulatedDate, simulatedHour, true);
                }
                UpdateSunLightAngle();
            }
        }

        public void SelectExhibit(HeritageExhibitType exhibit)
        {
            activeExhibit = exhibit;
            for (int i = 0; i < exhibitRoots.Length; i++)
            {
                if (exhibitRoots[i] != null) exhibitRoots[i].SetActive(i == (int)exhibit);
            }
        }

        public string GetActiveExhibitTitle()
        {
            switch (activeExhibit)
            {
                case HeritageExhibitType.DraupadiRatha: return "Illustrative model: Draupadi Ratha (procedural)";
                case HeritageExhibitType.ArjunaRatha: return "Illustrative model: Arjuna Ratha (procedural)";
                case HeritageExhibitType.NakulaSahadevaRatha: return "Illustrative model: Nakula Sahadeva Ratha (procedural)";
                case HeritageExhibitType.BhimaRatha: return "Illustrative model: Bhima Ratha (procedural)";
                case HeritageExhibitType.DharmarajaRatha: return "Illustrative model: Dharmaraja Ratha (procedural)";
                default: return "Illustrative model";
            }
        }

        public void ToggleExplodedView() => isExploded = !isExploded;

        void HandleManualInspection()
        {
            if (Input.GetMouseButtonDown(0))
            {
                if (Input.mousePosition.x > 460 || Input.mousePosition.y < Screen.height - 390)
                {
                    isDragging = true;
                    lastMousePos = Input.mousePosition;
                }
            }
            else if (Input.GetMouseButtonUp(0)) isDragging = false;

            if (isDragging && Input.GetMouseButton(0))
            {
                Vector3 delta = Input.mousePosition - lastMousePos;
                lastMousePos = Input.mousePosition;
                currentYaw -= delta.x * 0.35f;
                currentPitch = Mathf.Clamp(currentPitch + delta.y * 0.25f, -20f, 35f);
            }

            float scroll = Input.GetAxis("Mouse ScrollWheel");
            if (Mathf.Abs(scroll) > 0.001f && exhibitContainer != null)
            {
                float s = Mathf.Clamp(exhibitContainer.localScale.x + scroll * 0.25f, 0.7f, 1.35f);
                exhibitContainer.localScale = new Vector3(s, s, s);
            }
        }

        void HandleExplodedView()
        {
            if (dharmarajaSpireGroup != null)
            {
                Vector3 target = isExploded ? spireBaseLocalPos + Vector3.up * 0.055f : spireBaseLocalPos;
                dharmarajaSpireGroup.localPosition = Vector3.Lerp(dharmarajaSpireGroup.localPosition, target, Time.deltaTime * animationSpeed);
            }
            if (dharmarajaPillarsGroup != null)
            {
                float targetScale = isExploded ? 1.22f : 1.0f;
                float s = Mathf.Lerp(dharmarajaPillarsGroup.localScale.x, targetScale, Time.deltaTime * animationSpeed);
                dharmarajaPillarsGroup.localScale = new Vector3(s, 1f, s);
            }
        }

        void UpdateSunLightAngle()
        {
            if (telemetryBridge != null && telemetryBridge.backendConnected)
            {
                float elevDeg = telemetryBridge.currentSolarElevation;
                float azimDeg = telemetryBridge.currentSolarAzimuth;
                float elRad = elevDeg * Mathf.Deg2Rad;
                float azRad = azimDeg * Mathf.Deg2Rad;

                // World coords: +X East, +Y Up, +Z North (azimuth clockwise from North)
                Vector3 sunDir = new Vector3(
                    Mathf.Cos(elRad) * Mathf.Sin(azRad),
                    Mathf.Sin(elRad),
                    Mathf.Cos(elRad) * Mathf.Cos(azRad)
                );
                if (elevDeg <= 0.1f)
                {
                    directionalSunLight.intensity = 0.08f;
                }
                else
                {
                    directionalSunLight.intensity = Mathf.Lerp(0.45f, 1.55f, Mathf.Clamp01(elevDeg / 65.0f));
                    directionalSunLight.transform.rotation = Quaternion.LookRotation(-sunDir.normalized, Vector3.up);
                }
                return;
            }

            // Offline standby: neutral fixed key lighting until backend NOAA endpoint is reachable
            directionalSunLight.intensity = 1.15f;
            directionalSunLight.transform.rotation = Quaternion.Euler(50f, -30f, 0f);
        }

        void UpdateTelemetryVisuals()
        {
            if (telemetryBridge != null)
            {
                for (int i = 0; i < 5; i++)
                {
                    if (visitorPins[i] == null) continue;
                    int count = telemetryBridge.activeVisitorCountsPerStop[i];
                    float bob = Mathf.Sin(Time.time * 3.0f + i) * 0.0025f;
                    float scale = count > 0 ? Mathf.Clamp(1.0f + count * 0.35f, 1.0f, 2.2f) : 0.65f;
                    visitorPins[i].localScale = new Vector3(0.006f * scale, 0.012f * scale, 0.006f * scale);
                    Vector3 p = visitorPins[i].localPosition;
                    visitorPins[i].localPosition = new Vector3(p.x, -0.025f + bob, p.z);
                }
            }
        }

        void CreateMaterials()
        {
            Shader std = Shader.Find("Standard")
                ?? Shader.Find("Unlit/Color")
                ?? Resources.GetBuiltinResource<Material>("Default-Material.mat")?.shader;
            if (std == null)
            {
                GameObject tmp = GameObject.CreatePrimitive(PrimitiveType.Cube);
                std = tmp.GetComponent<Renderer>()?.sharedMaterial?.shader;
                Destroy(tmp);
            }
            if (std == null) return;

            sandstoneMat = new Material(std) { color = new Color(0.76f, 0.64f, 0.48f) };
            darkGraniteMat = new Material(std) { color = new Color(0.28f, 0.26f, 0.29f) };
            accentGoldMat = new Material(std) { color = new Color(0.85f, 0.68f, 0.28f) };
            glowingCyanMat = new Material(std) { color = new Color(0.0f, 0.90f, 1.0f) };
            if (glowingCyanMat.HasProperty("_EmissionColor"))
            {
                glowingCyanMat.EnableKeyword("_EMISSION");
                glowingCyanMat.SetColor("_EmissionColor", new Color(0.0f, 0.75f, 1.0f) * 1.4f);
            }
        }

        void CreatePart(PrimitiveType type, Transform parent, string name, Vector3 pos, Vector3 scale, Material mat, Vector3 euler = default)
        {
            GameObject obj = GameObject.CreatePrimitive(type);
            obj.name = name;
            obj.transform.SetParent(parent, false);
            obj.transform.localPosition = pos;
            obj.transform.localScale = scale;
            if (euler != default) obj.transform.localRotation = Quaternion.Euler(euler);
            Renderer rend = obj.GetComponent<Renderer>();
            if (rend != null && mat != null) rend.material = mat;
        }

        void BuildCompoundPlinthRing()
        {
            GameObject ringRoot = new GameObject("IllustrativeCompoundDisc");
            ringRoot.transform.SetParent(exhibitContainer, false);
            CreatePart(PrimitiveType.Cylinder, ringRoot.transform, "TurntableDisc", new Vector3(0, -0.060f, 0), new Vector3(0.24f, 0.004f, 0.24f), darkGraniteMat);
        }

        void BuildLiveCrowdTelemetryPins()
        {
            GameObject pinsRoot = new GameObject("LiveCrowdTelemetryPins");
            pinsRoot.transform.SetParent(exhibitContainer, false);
            // Relative Pancha Rathas compound pin layout (Stops 1..5)
            Vector3[] stopCoords = {
                new Vector3(0.055f, -0.025f, 0.065f),   // 1 Draupadi
                new Vector3(0.038f, -0.025f, 0.030f),   // 2 Arjuna
                new Vector3(-0.045f, -0.025f, 0.048f),  // 3 Nakula Sahadeva
                new Vector3(0.005f, -0.025f, -0.020f),  // 4 Bhima
                new Vector3(-0.035f, -0.025f, -0.085f)  // 5 Dharmaraja
            };
            for (int i = 0; i < 5; i++)
            {
                GameObject pin = GameObject.CreatePrimitive(PrimitiveType.Capsule);
                pin.name = $"VisitorPin_Stop{i + 1}";
                pin.transform.SetParent(pinsRoot.transform, false);
                pin.transform.localPosition = stopCoords[i];
                pin.transform.localScale = new Vector3(0.005f, 0.010f, 0.005f);
                var pinRend = pin.GetComponent<Renderer>();
                if (pinRend != null && glowingCyanMat != null) pinRend.material = glowingCyanMat;
                visitorPins[i] = pin.transform;
            }
        }

        void BuildDraupadiRathaIllustrative()
        {
            GameObject root = new GameObject("Illustrative_DraupadiRatha");
            root.transform.SetParent(exhibitContainer, false);
            exhibitRoots[0] = root;

            CreatePart(PrimitiveType.Cube, root.transform, "ApronPlinth", new Vector3(0, -0.050f, 0), new Vector3(0.11f, 0.012f, 0.12f), darkGraniteMat);
            CreatePart(PrimitiveType.Cube, root.transform, "SanctumWalls", new Vector3(0, -0.018f, 0), new Vector3(0.075f, 0.052f, 0.075f), sandstoneMat);
            CreatePart(PrimitiveType.Cube, root.transform, "WestStep", new Vector3(0, -0.040f, 0.052f), new Vector3(0.032f, 0.012f, 0.022f), sandstoneMat);
            // Curvilinear Bangla hut cupola placeholder
            CreatePart(PrimitiveType.Sphere, root.transform, "BanglaCupola", new Vector3(0, 0.020f, 0), new Vector3(0.088f, 0.055f, 0.088f), accentGoldMat);
            CreatePart(PrimitiveType.Cylinder, root.transform, "RoofFinialCap", new Vector3(0, 0.050f, 0), new Vector3(0.022f, 0.008f, 0.022f), darkGraniteMat);
        }

        void BuildArjunaRathaIllustrative()
        {
            GameObject root = new GameObject("Illustrative_ArjunaRatha");
            root.transform.SetParent(exhibitContainer, false);
            exhibitRoots[1] = root;

            CreatePart(PrimitiveType.Cube, root.transform, "UpapithaPlinth", new Vector3(0, -0.050f, 0), new Vector3(0.12f, 0.014f, 0.14f), darkGraniteMat);
            CreatePart(PrimitiveType.Cube, root.transform, "GroundHall", new Vector3(0, -0.020f, 0), new Vector3(0.085f, 0.044f, 0.085f), sandstoneMat);
            CreatePart(PrimitiveType.Cube, root.transform, "Tier1Hara", new Vector3(0, 0.012f, 0), new Vector3(0.068f, 0.020f, 0.068f), darkGraniteMat);
            CreatePart(PrimitiveType.Cube, root.transform, "Tier2Hara", new Vector3(0, 0.028f, 0), new Vector3(0.050f, 0.015f, 0.050f), sandstoneMat);
            CreatePart(PrimitiveType.Cylinder, root.transform, "OctagonalShikhara", new Vector3(0, 0.048f, 0), new Vector3(0.036f, 0.016f, 0.036f), accentGoldMat);
        }

        void BuildNakulaSahadevaRathaIllustrative()
        {
            GameObject root = new GameObject("Illustrative_NakulaSahadevaRatha");
            root.transform.SetParent(exhibitContainer, false);
            exhibitRoots[2] = root;

            CreatePart(PrimitiveType.Cube, root.transform, "RockBase", new Vector3(-0.015f, -0.050f, 0), new Vector3(0.095f, 0.012f, 0.135f), darkGraniteMat);
            CreatePart(PrimitiveType.Cube, root.transform, "ApsidalHall", new Vector3(-0.015f, -0.018f, 0.010f), new Vector3(0.064f, 0.046f, 0.082f), sandstoneMat);
            // Gajaprishta elephant-back apsidal vault placeholder
            CreatePart(PrimitiveType.Capsule, root.transform, "GajaprishtaVault", new Vector3(-0.015f, 0.018f, -0.005f), new Vector3(0.056f, 0.048f, 0.062f), accentGoldMat, new Vector3(90f, 0f, 0f));
            // Adjacent Monolithic Elephant illustrative silhouette beside the apsidal ratha
            CreatePart(PrimitiveType.Cube, root.transform, "ElephantPlinth", new Vector3(0.062f, -0.048f, 0), new Vector3(0.035f, 0.008f, 0.055f), darkGraniteMat);
            CreatePart(PrimitiveType.Sphere, root.transform, "ElephantBody", new Vector3(0.062f, -0.024f, -0.004f), new Vector3(0.028f, 0.032f, 0.042f), sandstoneMat);
            CreatePart(PrimitiveType.Cylinder, root.transform, "ElephantTrunk", new Vector3(0.062f, -0.030f, 0.018f), new Vector3(0.008f, 0.016f, 0.008f), sandstoneMat);
        }

        void BuildBhimaRathaIllustrative()
        {
            GameObject root = new GameObject("Illustrative_BhimaRatha");
            root.transform.SetParent(exhibitContainer, false);
            exhibitRoots[3] = root;

            CreatePart(PrimitiveType.Cube, root.transform, "RockPlinth", new Vector3(0, -0.050f, 0), new Vector3(0.18f, 0.012f, 0.11f), darkGraniteMat);
            CreatePart(PrimitiveType.Cube, root.transform, "OblongBody", new Vector3(0, -0.020f, 0), new Vector3(0.145f, 0.042f, 0.082f), sandstoneMat);
            CreatePart(PrimitiveType.Cube, root.transform, "HaraCornice", new Vector3(0, 0.008f, 0), new Vector3(0.155f, 0.014f, 0.090f), darkGraniteMat);
            // Barrel-vaulted Sala-Shikhara placeholder
            CreatePart(PrimitiveType.Cylinder, root.transform, "SalaVaultRoof", new Vector3(0, 0.028f, 0), new Vector3(0.066f, 0.072f, 0.066f), accentGoldMat, new Vector3(0f, 0f, 90f));
        }

        void BuildDharmarajaRathaIllustrative()
        {
            GameObject root = new GameObject("Illustrative_DharmarajaRatha");
            root.transform.SetParent(exhibitContainer, false);
            exhibitRoots[4] = root;

            CreatePart(PrimitiveType.Cube, root.transform, "GranitePlinth", new Vector3(0, -0.052f, 0), new Vector3(0.14f, 0.012f, 0.14f), darkGraniteMat);
            CreatePart(PrimitiveType.Cube, root.transform, "SanctumBody", new Vector3(0, -0.018f, 0), new Vector3(0.105f, 0.044f, 0.105f), sandstoneMat);

            GameObject spireObj = new GameObject("StructuralSpirePlaceholder");
            spireObj.transform.SetParent(root.transform, false);
            dharmarajaSpireGroup = spireObj.transform;
            spireBaseLocalPos = Vector3.zero;

            float[] widths = { 0.092f, 0.074f, 0.056f };
            for (int i = 0; i < widths.Length; i++)
            {
                CreatePart(
                    PrimitiveType.Cube, spireObj.transform, $"Tier_{i}",
                    new Vector3(0, 0.014f + i * 0.015f, 0),
                    new Vector3(widths[i], 0.014f, widths[i]),
                    i % 2 == 0 ? darkGraniteMat : sandstoneMat
                );
            }
            CreatePart(PrimitiveType.Sphere, spireObj.transform, "OctagonalShikhara", new Vector3(0, 0.066f, 0), new Vector3(0.042f, 0.032f, 0.042f), accentGoldMat);

            GameObject pillarsObj = new GameObject("ColonnadePostsPlaceholder");
            pillarsObj.transform.SetParent(root.transform, false);
            dharmarajaPillarsGroup = pillarsObj.transform;
            for (int i = -1; i <= 1; i++)
            {
                for (int j = -1; j <= 1; j++)
                {
                    if (i == 0 && j == 0) continue;
                    CreatePart(PrimitiveType.Cylinder, pillarsObj.transform, $"ColonnadePost_{i}_{j}",
                        new Vector3(i * 0.046f, -0.022f, j * 0.046f),
                        new Vector3(0.008f, 0.020f, 0.008f), sandstoneMat);
                }
            }
        }
    }
}
