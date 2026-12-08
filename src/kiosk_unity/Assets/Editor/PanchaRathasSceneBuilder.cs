using System;
using System.Collections.Generic;
using System.IO;
using LunarAurora.Kiosk;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.PostProcessing;
using UnityEngine.SceneManagement;
#if SRDISPLAY_SDK_PRESENT
using SRD.Core;
using SRD.Utils;
#endif

namespace LunarAurora.Editor
{
    /// <summary>
    /// Programmatic, rerunnable Editor builder that constructs Assets/Scenes/MainKioskScene.unity
    /// strictly from repo data (Assets/StreamingAssets/pancha_rathas_scene_data.json seeded from
    /// lunar_aurora.db & OpenStreetMap way/103082949), tools/blender/exports_unity/*.fbx, and CC0 PBR sets.
    /// Does not hand-place monuments; enforces < 150,000 scene triangles and <= 2048 px textures.
    /// </summary>
    public static class PanchaRathasSceneBuilder
    {
        private const string SCENE_PATH = "Assets/Scenes/MainKioskScene.unity";
        private const string MANIFEST_REL = "StreamingAssets/pancha_rathas_scene_data.json";
        private const int MAX_SCENE_TRIANGLES = 150000;
        private const int MAX_TEXTURE_SIZE = 2048;

#pragma warning disable 0649
        [Serializable]
        private class StopRecord
        {
            public int step_number;
            public string slug;
            public string name;
            public string subtitle;
            public string era;
            public float x;
            public float y;
            public float z;
            public string facing;
            public string fbx_file;
            public string[] facts;
            public string source_url;
            public string coordinate_source;
            public string placement_note;
            public bool coord_verified;
            public string card_image;
            public string photo_credit;
            public float camera_distance;
        }

        [Serializable]
        private class AnimalRecord
        {
            public string id;
            public string name;
            public int linked_step;
            public float x;
            public float y;
            public float z;
            public string facing;
            public string fbx_file;
            public bool coord_verified;
            public bool placement_verified;
            public string placement_note;
            public string[] facts;
            public string source_url;
            public string card_image;
            public string photo_credit;
            public float camera_distance;
        }

        [Serializable]
        private class FenceVertex
        {
            public float x;
            public float y;
            public float latitude;
            public float longitude;
        }

        [Serializable]
        private class CompoundManifest
        {
            public string site_name;
            public string fence_way_id;
            public FenceVertex[] fence_polygon;
            public StopRecord[] stops;
            public AnimalRecord[] animals;
        }
#pragma warning restore 0649

        [MenuItem("Lunar Aurora/Build Pancha Rathas Interactive Scene")]
        public static void BuildCompoundScene()
        {
            string manifestPath = Path.Combine(Application.dataPath, MANIFEST_REL);
            if (!File.Exists(manifestPath))
            {
                throw new FileNotFoundException(
                    $"Missing repo manifest at {manifestPath}. Run: python tools/unity/prepare_kiosk_assets.py"
                );
            }

            string rawJson = File.ReadAllText(manifestPath);
            CompoundManifest manifest = JsonUtility.FromJson<CompoundManifest>(rawJson);
            if (manifest == null || manifest.stops == null || manifest.stops.Length != 5)
            {
                throw new InvalidDataException("Invalid pancha_rathas_scene_data.json: expected 5 stops.");
            }

            ConfigureAssetImporters();
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

            Directory.CreateDirectory(Path.Combine(Application.dataPath, "Materials"));
            Directory.CreateDirectory(Path.Combine(Application.dataPath, "GeneratedMeshes"));
            Directory.CreateDirectory(Path.Combine(Application.dataPath, "Scenes"));

            Material graniteMonumentMat = BuildGraniteMonumentMaterial();
            Material compoundTerrainMat = BuildCompoundTerrainMaterial();
            Material fenceRailMat = BuildSimplePbrColorMaterial("Assets/Materials/FenceRailMat.mat", new Color(0.24f, 0.21f, 0.18f, 1.0f), 0.35f, 0.42f);
            Material trunkMat = BuildSimplePbrColorMaterial("Assets/Materials/CasuarinaTrunkMat.mat", new Color(0.32f, 0.25f, 0.19f, 1.0f), 0.0f, 0.14f);
            Material foliageMat = BuildSimplePbrColorMaterial("Assets/Materials/CasuarinaFoliageMat.mat", new Color(0.21f, 0.32f, 0.18f, 1.0f), 0.0f, 0.16f);
            Material skyMat = BuildProceduralSkyMaterial();
            PostProcessProfile postProfile = BuildPostProcessProfile();

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            // 1. Unified Continuous Coastal Sand & Bedrock Terrain (eliminates Dharmaraja outcrop cut seam + adds far low dunes)
            GameObject envRoot = new GameObject("PanchaRathasEnvironment");
            CreateStaticMeshObject(
                "CompoundGroundTerrain",
                envRoot.transform,
                BuildCompoundTerrainMesh(manifest.stops, manifest.animals),
                "Assets/GeneratedMeshes/CompoundGroundTerrain.asset",
                compoundTerrainMat,
                addCollider: true
            );

            // 2. Keep skybox saved in scene settings
            RenderSettings.skybox = skyMat;

            // 3. Instantiate 5 Rathas + 3 Animal Sculptures strictly from DB / straight-line manifest coords
            GameObject monumentsRoot = new GameObject("Monuments");
            List<KioskMonumentTarget> targets = new List<KioskMonumentTarget>();
            List<Bounds> monumentWorldBounds = new List<Bounds>();

            foreach (StopRecord s in manifest.stops)
            {
                KioskMonumentTarget t = InstantiateMonument(
                    monumentsRoot.transform,
                    id: s.slug,
                    stopStep: s.step_number,
                    linkedStep: s.step_number,
                    displayName: s.name,
                    era: s.era,
                    subtitle: s.subtitle,
                    xEast: s.x,
                    zNorth: s.y,
                    facing: s.facing,
                    fbxFile: s.fbx_file,
                    facts: s.facts,
                    sourceUrl: s.source_url,
                    cardImage: s.card_image,
                    photoCredit: s.photo_credit,
                    placementNote: s.placement_note,
                    coordVerified: s.coord_verified,
                    placementVerified: true,
                    camDistance: s.camera_distance,
                    graniteMat: graniteMonumentMat,
                    outBounds: out Bounds mb
                );
                targets.Add(t);
                monumentWorldBounds.Add(mb);
            }

            if (manifest.animals != null)
            {
                foreach (AnimalRecord a in manifest.animals)
                {
                    KioskMonumentTarget t = InstantiateMonument(
                        monumentsRoot.transform,
                        id: a.id,
                        stopStep: 0,
                        linkedStep: a.linked_step,
                        displayName: a.name,
                        era: "7th century CE Pallava",
                        subtitle: "Compound Monolithic Sculpture",
                        xEast: a.x,
                        zNorth: a.y,
                        facing: a.facing,
                        fbxFile: a.fbx_file,
                        facts: a.facts,
                        sourceUrl: a.source_url,
                        cardImage: a.card_image,
                        photoCredit: a.photo_credit,
                        placementNote: a.placement_note,
                        coordVerified: a.coord_verified,
                        placementVerified: a.placement_verified,
                        camDistance: a.camera_distance,
                        graniteMat: graniteMonumentMat,
                        outBounds: out Bounds ab
                    );
                    targets.Add(t);
                    monumentWorldBounds.Add(ab);
                }
            }

            // 4. OSM way/103082949 Compound Fence, Rock Scatter & Perimeter Casuarina Trees
            if (manifest.fence_polygon != null && manifest.fence_polygon.Length >= 3)
            {
                BuildOsmCompoundFence(envRoot.transform, manifest.fence_polygon, graniteMonumentMat, fenceRailMat);
            }
            BuildRockScatter(envRoot.transform, monumentWorldBounds, graniteMonumentMat);
            BuildStylisedCasuarinaTrees(envRoot.transform, manifest.fence_polygon, trunkMat, foliageMat);

            // 5. Soft Shadow Quality & Directional Sun + NOAA Controller
            QualitySettings.shadowCascades = 4;
            QualitySettings.shadowDistance = 120f;
            QualitySettings.shadowProjection = ShadowProjection.CloseFit;

            GameObject sunObj = new GameObject("NoaaDirectionalSun");
            Light sun = sunObj.AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.shadows = LightShadows.Soft;
            sun.shadowResolution = LightShadowResolution.VeryHigh;
            sun.shadowStrength = 0.86f;
            sun.shadowBias = 0.025f;
            sun.shadowNormalBias = 0.25f;

            GameObject bridgeObj = new GameObject("KioskNetworkBridge");
            KioskNetworkBridge bridge = bridgeObj.AddComponent<KioskNetworkBridge>();

            var noaaCtrl = sunObj.AddComponent<KioskNoaaLightingController>();
            noaaCtrl.directionalSunLight = sun;
            noaaCtrl.skyboxMaterial = skyMat;
            noaaCtrl.networkBridge = bridge;
            RenderSettings.sun = sun;
            noaaCtrl.ApplySolarLighting();

            // 6. Camera + Official PostProcessLayer + PostProcessVolume (Bloom, AO, ACES ColorGrading, Vignette)
            GameObject camObj = new GameObject("CompoundOrbitCamera");
            camObj.tag = "MainCamera";
            Camera cam = camObj.AddComponent<Camera>();
            cam.clearFlags = CameraClearFlags.Skybox;
            cam.allowHDR = true;
            cam.depthTextureMode |= DepthTextureMode.DepthNormals;
            cam.nearClipPlane = 0.25f;
            cam.farClipPlane = 360f;
            cam.fieldOfView = 45f;
            camObj.AddComponent<AudioListener>();

            PostProcessLayer ppl = camObj.AddComponent<PostProcessLayer>();
            string[] ppResGuids = AssetDatabase.FindAssets("t:PostProcessResources");
            if (ppResGuids != null && ppResGuids.Length > 0)
            {
                PostProcessResources ppRes = AssetDatabase.LoadAssetAtPath<PostProcessResources>(AssetDatabase.GUIDToAssetPath(ppResGuids[0]));
                if (ppRes != null)
                {
                    ppl.Init(ppRes);
                }
            }
            ppl.volumeTrigger = camObj.transform;
            ppl.volumeLayer = ~0;
            ppl.antialiasingMode = PostProcessLayer.Antialiasing.FastApproximateAntialiasing;

            GameObject ppVolObj = new GameObject("CompoundPostProcessVolume");
            ppVolObj.transform.SetParent(envRoot.transform, false);
            PostProcessVolume ppVol = ppVolObj.AddComponent<PostProcessVolume>();
            ppVol.isGlobal = true;
            ppVol.priority = 1.0f;
            ppVol.sharedProfile = postProfile;

            var srCtrl = camObj.AddComponent<SRDisplayViewerController>();
            srCtrl.fallbackHoloCamera = cam;
            srCtrl.forceNoSrdSimulation = false;
            srCtrl.srdSdkVersion = "2.6.0";

            Bounds monumentsBounds = CombineMonumentBounds(monumentWorldBounds);
            Bounds compoundTotalBounds = CombineFenceBounds(monumentsBounds, manifest.fence_polygon);
            float fitScaleX = monumentsBounds.size.x / SRDisplayViewerController.ElfSr1VolumeWidthM;
            float fitScaleY = monumentsBounds.size.y / SRDisplayViewerController.ElfSr1VolumeHeightM;
            float fitScaleZ = monumentsBounds.size.z / SRDisplayViewerController.ElfSr1VolumeDepthM;
            float overviewFitScale = Mathf.Clamp(Mathf.Max(fitScaleX, Mathf.Max(fitScaleY, fitScaleZ)) * 1.12f, 15.0f, 1000.0f);

            srCtrl.compoundMonumentsSizeMeters = monumentsBounds.size;
            srCtrl.compoundMonumentsCenter = monumentsBounds.center;
            srCtrl.compoundTotalSizeMeters = compoundTotalBounds.size;
            srCtrl.computedOverviewSrdScale = overviewFitScale;

            Debug.Log(
                $"[SRDisplayFit] DefaultBodyBounds=({SRDisplayViewerController.ElfSr1VolumeWidthM:F4}, {SRDisplayViewerController.ElfSr1VolumeHeightM:F4}, {SRDisplayViewerController.ElfSr1VolumeDepthM:F4})m | " +
                $"MonumentsBounds=({monumentsBounds.size.x:F2}, {monumentsBounds.size.y:F2}, {monumentsBounds.size.z:F2})m center={monumentsBounds.center} | " +
                $"FenceTotalBounds=({compoundTotalBounds.size.x:F2}, {compoundTotalBounds.size.y:F2}, {compoundTotalBounds.size.z:F2})m | " +
                $"ComputedOverviewScale={overviewFitScale:F1}:1 (X={fitScaleX:F1}, Y={fitScaleY:F1}, Z={fitScaleZ:F1})"
            );

            var orbitCtrl = camObj.AddComponent<KioskOrbitCameraController>();
            orbitCtrl.monumentTargets = targets.ToArray();
            orbitCtrl.overviewPivot = new Vector3(1.6f, 2.2f, -9.0f);
            orbitCtrl.overviewDistance = 51.0f;
            orbitCtrl.overviewYawDeg = 58.0f;
            orbitCtrl.overviewPitchDeg = 25.0f;
            orbitCtrl.SnapToOverview();

#if SRDISPLAY_SDK_PRESENT
            BuildScript.ConfigureSrdAndPlayerSettings();
            GameObject srdPrefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/SRDisplayUnityPlugin/Runtime/Prefabs/SRDisplayManager.prefab");
            if (srdPrefab != null)
            {
                GameObject srdInst = (GameObject)PrefabUtility.InstantiatePrefab(srdPrefab);
                srdInst.name = "SRDisplayManager";
                SRDManager srdMgr = srdInst.GetComponent<SRDManager>();
                if (srdMgr != null)
                {
                    srdMgr.SRDViewSpaceScale = overviewFitScale;
                    srdMgr.IsSRRenderingActive = true;
                    srdMgr.IsSpatialClippingActive = true;
                    srdMgr.IsCrosstalkCorrectionActive = true;
                    srdMgr.IsHighImageQualityMode = true;
                }
                Vector3 localVolCenter = new Vector3(0f, SRDisplayViewerController.ElfSr1VolumeHeightM * 0.5f, SRDisplayViewerController.ElfSr1VolumeDepthM * 0.5f);
                Vector3 flatFwd = Vector3.ProjectOnPlane(camObj.transform.forward, Vector3.up);
                Quaternion srdRot = flatFwd.sqrMagnitude > 0.001f ? Quaternion.LookRotation(flatFwd.normalized, Vector3.up) : Quaternion.identity;
                srdInst.transform.rotation = srdRot;
                srdInst.transform.position = orbitCtrl.overviewPivot - srdRot * (localVolCenter * overviewFitScale);
                srdInst.transform.localScale = Vector3.one * overviewFitScale;

                Camera[] srdCams = srdInst.GetComponentsInChildren<Camera>(true);
                foreach (Camera sc in srdCams)
                {
                    sc.clearFlags = CameraClearFlags.Skybox;
                    sc.allowHDR = true;
                    sc.nearClipPlane = 0.05f;
                    sc.farClipPlane = 800f;
                    sc.depthTextureMode |= DepthTextureMode.DepthNormals;
                }
                AudioListener[] srdListeners = srdInst.GetComponentsInChildren<AudioListener>(true);
                foreach (AudioListener al in srdListeners)
                {
                    al.enabled = false; // CompoundOrbitCamera keeps the single active AudioListener
                }
                Transform watcherAnchor = srdInst.transform.Find("Presence/WatcherAnchor");
                if (watcherAnchor != null) srCtrl.watcherTargetTransform = watcherAnchor;
                Debug.Log($"[SceneBuilder] Instantiated Sony SRDisplayManager.prefab (SRDViewSpaceScale={overviewFitScale:F1}).");
            }
            else
            {
                Debug.LogWarning("[SceneBuilder] SRDisplayManager.prefab not found inside Assets/SRDisplayUnityPlugin/Runtime/Prefabs/.");
            }
#endif

            // 7. UI & Operator Display Stub
            GameObject uiObj = new GameObject("KioskUIManager");
            var uiMgr = uiObj.AddComponent<KioskUIManager>();
            uiMgr.srDisplayController = srCtrl;
            uiMgr.orbitCamera = orbitCtrl;
            uiMgr.noaaLighting = noaaCtrl;
            uiMgr.networkBridge = bridge;
            uiMgr.monumentTargets = targets.ToArray();

            GameObject opCamObj = new GameObject("OperatorHUDSecondDisplay");
            Camera opCam = opCamObj.AddComponent<Camera>();
            opCam.targetDisplay = 1;
            opCam.cullingMask = 0;
            opCam.depth = -10;
            opCam.enabled = false;
            opCam.clearFlags = CameraClearFlags.SolidColor;
            opCam.backgroundColor = new Color(0.03f, 0.05f, 0.09f, 1f);
            var opHud = opCamObj.AddComponent<KioskOperatorDisplayHUD>();
            opHud.uiManager = uiMgr;

            // 8. Audit Triangle & Texture Budgets Before Saving
            AuditBudgets(targets);

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            EditorSceneManager.SaveScene(scene, SCENE_PATH);
            AssetDatabase.SaveAssets();
            Debug.Log($"[SceneBuilder] Saved polished Stage 7 scene at {SCENE_PATH}");
        }

        private static void ConfigureAssetImporters()
        {
            string[] texGuids = AssetDatabase.FindAssets("t:Texture2D", new[] { "Assets/Textures" });
            foreach (string guid in texGuids)
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                TextureImporter imp = AssetImporter.GetAtPath(path) as TextureImporter;
                if (imp == null) continue;

                bool dirty = false;
                if (imp.maxTextureSize > MAX_TEXTURE_SIZE)
                {
                    imp.maxTextureSize = MAX_TEXTURE_SIZE;
                    dirty = true;
                }
                string fn = Path.GetFileName(path).ToLowerInvariant();
                if (fn.Contains("normal"))
                {
                    if (imp.textureType != TextureImporterType.NormalMap)
                    {
                        imp.textureType = TextureImporterType.NormalMap;
                        dirty = true;
                    }
                }
                else if (fn.Contains("roughness") || fn.Contains("ambientocclusion"))
                {
                    if (imp.sRGBTexture)
                    {
                        imp.sRGBTexture = false;
                        dirty = true;
                    }
                }
                if (dirty) imp.SaveAndReimport();
            }

            string[] modelGuids = AssetDatabase.FindAssets("t:Model", new[] { "Assets/Models" });
            foreach (string guid in modelGuids)
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                ModelImporter mi = AssetImporter.GetAtPath(path) as ModelImporter;
                if (mi == null) continue;

                bool dirty = false;
                if (!mi.isReadable) { mi.isReadable = true; dirty = true; }
                if (mi.materialImportMode != ModelImporterMaterialImportMode.None)
                {
                    mi.materialImportMode = ModelImporterMaterialImportMode.None;
                    dirty = true;
                }
                if (dirty) mi.SaveAndReimport();
            }
        }

        private static KioskMonumentTarget InstantiateMonument(
            Transform parent,
            string id,
            int stopStep,
            int linkedStep,
            string displayName,
            string era,
            string subtitle,
            float xEast,
            float zNorth,
            string facing,
            string fbxFile,
            string[] facts,
            string sourceUrl,
            string cardImage,
            string photoCredit,
            string placementNote,
            bool coordVerified,
            bool placementVerified,
            float camDistance,
            Material graniteMat,
            out Bounds outBounds)
        {
            string assetPath = $"Assets/Models/{fbxFile}";
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(assetPath);
            if (prefab == null)
            {
                throw new FileNotFoundException($"Missing FBX asset in Unity project: {assetPath}");
            }

            GameObject inst = (GameObject)PrefabUtility.InstantiatePrefab(prefab, parent);
            inst.name = stopStep > 0 ? $"Stop{stopStep}_{id}" : $"Sculpture_{id}";

            float yawOffset = string.Equals(facing, "south", StringComparison.OrdinalIgnoreCase) ? 180.0f : -90.0f;
            inst.transform.position = new Vector3(xEast, 0f, zNorth);
            inst.transform.rotation = Quaternion.Euler(0f, yawOffset, 0f);
            inst.transform.localScale = Vector3.one;

            MeshRenderer[] renderers = inst.GetComponentsInChildren<MeshRenderer>(true);
            foreach (MeshRenderer mr in renderers)
            {
                mr.sharedMaterial = graniteMat;
            }

            Bounds bounds = ComputeExactMeshWorldBounds(inst);
            // Seat cleanly flush on terrain surface beneath monument center + generous bedrock sink to eliminate base gap
            float groundY = SampleTerrainSurfaceY(xEast, zNorth);
            float sinkMeters = 0.08f;
            inst.transform.position += new Vector3(0f, (groundY - bounds.min.y) - sinkMeters, 0f);
            bounds = ComputeExactMeshWorldBounds(inst);
            outBounds = bounds;

            BoxCollider bc = inst.AddComponent<BoxCollider>();
            bc.center = inst.transform.InverseTransformPoint(bounds.center);
            Vector3 localMin = inst.transform.InverseTransformPoint(bounds.min);
            Vector3 localMax = inst.transform.InverseTransformPoint(bounds.max);
            bc.size = new Vector3(
                Mathf.Abs(localMax.x - localMin.x),
                Mathf.Abs(localMax.y - localMin.y),
                Mathf.Abs(localMax.z - localMin.z)
            );

            KioskMonumentTarget target = inst.AddComponent<KioskMonumentTarget>();
            target.monumentId = id;
            target.stopStep = stopStep;
            target.linkedStopStep = linkedStep;
            target.displayName = displayName;
            target.eraText = era;
            target.subtitleText = subtitle;
            target.placementNote = placementNote;
            target.coordVerified = coordVerified;
            target.placementVerified = placementVerified;
            target.facts = facts ?? new string[0];
            target.sourceUrl = sourceUrl ?? "";
            target.cardImageName = cardImage ?? "";
            target.photoCredit = photoCredit ?? "";
            target.idealOrbitDistance = camDistance;
            target.focusLocalOffset = bounds.center - inst.transform.position;
            target.idealYawDeg = string.Equals(facing, "south", StringComparison.OrdinalIgnoreCase) ? 26f : 62f;
            target.idealPitchDeg = 22f;

            if (!string.IsNullOrEmpty(cardImage))
            {
                target.cardPhotoTexture = AssetDatabase.LoadAssetAtPath<Texture2D>($"Assets/Textures/Cards/{cardImage}");
            }
            target.CacheRenderers();

            Debug.Log(
                $"[SceneBuilder] Placed {inst.name} at ({inst.transform.position.x:F2}, {inst.transform.position.y:F2}, {inst.transform.position.z:F2}) | " +
                $"size=({bounds.size.x:F2}, {bounds.size.y:F2}, {bounds.size.z:F2}) m"
            );
            return target;
        }

        private static Bounds ComputeExactMeshWorldBounds(GameObject root)
        {
            MeshFilter[] filters = root.GetComponentsInChildren<MeshFilter>(true);
            bool hasAny = false;
            Bounds worldBounds = new Bounds(root.transform.position, Vector3.zero);
            foreach (MeshFilter mf in filters)
            {
                if (mf == null || mf.sharedMesh == null) continue;
                Vector3[] verts = mf.sharedMesh.vertices;
                Matrix4x4 ltw = mf.transform.localToWorldMatrix;
                for (int i = 0; i < verts.Length; i++)
                {
                    Vector3 wp = ltw.MultiplyPoint3x4(verts[i]);
                    if (!hasAny)
                    {
                        worldBounds = new Bounds(wp, Vector3.zero);
                        hasAny = true;
                    }
                    else
                    {
                        worldBounds.Encapsulate(wp);
                    }
                }
            }
            return hasAny ? worldBounds : new Bounds(root.transform.position, Vector3.one);
        }

        // --- Analytical Terrain Height & Seamless Bedrock-Sand Splat (Fixes B1 Dharmaraja Seam + B3) ---

        private static float SmoothRange(float edge0, float edge1, float x)
        {
            float t = Mathf.Clamp01((x - edge0) / (edge1 - edge0));
            return t * t * (3f - 2f * t);
        }

        private static float DistanceToSegment(float x, float z, Vector2 a, Vector2 b)
        {
            Vector2 p = new Vector2(x, z);
            Vector2 ab = b - a;
            float denom = Mathf.Max(0.0001f, ab.sqrMagnitude);
            float t = Mathf.Clamp01(Vector2.Dot(p - a, ab) / denom);
            return Vector2.Distance(p, a + ab * t);
        }

        private static float SampleOutcropBlend(float x, float z)
        {
            // Extended whaleback bedrock spine well beyond all 5 rathas (-11, -37) to (18, 11) so Dharmaraja plinth never hits an abrupt oval seam
            float dSpine = DistanceToSegment(x, z, new Vector2(16.5f, 9.5f), new Vector2(-9.8f, -33.5f));
            float warp = Mathf.Sin(x * 0.21f + z * 0.17f) * 1.8f + Mathf.Cos(z * 0.29f - x * 0.14f) * 1.1f;
            float spineWeight = 1.0f - SmoothRange(3.5f, 15.2f, dSpine + warp);

            // Also ensure smooth bedrock cushion around Nakula-Sahadeva & Elephant on the west shelf
            float dNakula = Vector2.Distance(new Vector2(x, z), new Vector2(-4.5f, 4.4f));
            float nakulaWeight = 1.0f - SmoothRange(2.5f, 9.8f, dNakula + warp * 0.6f);

            return Mathf.Clamp01(Mathf.Max(spineWeight, nakulaWeight));
        }

        private static float SamplePathWeight(float x, float z)
        {
            float d1 = DistanceToSegment(x, z, new Vector2(18.0f, 9.0f), new Vector2(5.5f, -1.5f));
            float d2 = DistanceToSegment(x, z, new Vector2(5.5f, -1.5f), new Vector2(-6.0f, 3.8f));
            float d3 = DistanceToSegment(x, z, new Vector2(5.5f, -1.5f), new Vector2(-11.5f, -31.0f));
            float dMin = Mathf.Min(d1, Mathf.Min(d2, d3));
            return 1.0f - SmoothRange(1.4f, 4.2f, dMin);
        }

        private static float SampleTerrainSurfaceY(float x, float z)
        {
            float bedrock = SampleOutcropBlend(x, z) * 0.18f;
            float microDetail = (Mathf.Sin(x * 0.41f) * Mathf.Cos(z * 0.35f)) * 0.035f
                              + (Mathf.Sin(x * 0.19f - z * 0.23f)) * 0.045f;

            // Low coastal sand dunes undulating gently in the mid-to-far background beyond fence (~52..230 m)
            float radial = Vector2.Distance(new Vector2(x, z), new Vector2(2.0f, -10.0f));
            float farFactor = SmoothRange(48.0f, 145.0f, radial);
            float duneWaves = (Mathf.Sin(x * 0.042f + 0.6f) * Mathf.Cos(z * 0.038f - 0.3f) + 0.55f * Mathf.Sin((x + z) * 0.065f) + 0.85f) * 2.15f;

            return bedrock + microDetail * (1.0f - 0.4f * farFactor) + farFactor * duneWaves;
        }

        private static float WarpCoord(float uNorm, float maxExtent, float innerFocus)
        {
            // Maps uniform [-1, 1] -> [-maxExtent, maxExtent] with ~3x higher resolution inside central Pancha Rathas compound
            float s = Mathf.Sign(uNorm);
            float a = Mathf.Abs(uNorm);
            float blended = Mathf.Lerp(a, a * a * a, 0.58f);
            float val = blended * maxExtent;
            return s * val;
        }

        private static Mesh BuildCompoundTerrainMesh(StopRecord[] stops, AnimalRecord[] animals)
        {
            const int seg = 116; // 116x116x2 = 26,912 triangles
            const float halfSize = 240.0f;

            Mesh m = new Mesh { name = "CompoundGroundTerrainMesh" };
            int vCount = seg + 1;
            Vector3[] verts = new Vector3[vCount * vCount];
            Vector2[] uvs = new Vector2[vCount * vCount];
            Color[] colors = new Color[vCount * vCount];
            int[] tris = new int[seg * seg * 6];

            for (int iz = 0; iz < vCount; iz++)
            {
                float uz = ((float)iz / seg) * 2f - 1f;
                float z = WarpCoord(uz, halfSize, 55f) - 10.0f;
                for (int ix = 0; ix < vCount; ix++)
                {
                    float ux = ((float)ix / seg) * 2f - 1f;
                    float x = WarpCoord(ux, halfSize, 55f);

                    int idx = iz * vCount + ix;
                    float y = SampleTerrainSurfaceY(x, z);
                    float rockW = SampleOutcropBlend(x, z);
                    float pathW = SamplePathWeight(x, z);

                    verts[idx] = new Vector3(x, y, z);
                    uvs[idx] = new Vector2((x + halfSize) / 14f, (z + halfSize) / 14f);
                    colors[idx] = new Color(rockW, pathW, 0f, 1f);
                }
            }

            int ti = 0;
            for (int iz = 0; iz < seg; iz++)
            {
                for (int ix = 0; ix < seg; ix++)
                {
                    int bl = iz * vCount + ix;
                    int br = bl + 1;
                    int tl = (iz + 1) * vCount + ix;
                    int tr = tl + 1;
                    tris[ti++] = bl;
                    tris[ti++] = tl;
                    tris[ti++] = br;
                    tris[ti++] = br;
                    tris[ti++] = tl;
                    tris[ti++] = tr;
                }
            }

            m.vertices = verts;
            m.uv = uvs;
            m.colors = colors;
            m.triangles = tris;
            m.RecalculateNormals();
            m.RecalculateBounds();
            return m;
        }

        // --- OSM way/103082949 Compound Fence Builder ---

        private static void BuildOsmCompoundFence(Transform parent, FenceVertex[] poly, Material postMat, Material railMat)
        {
            List<CombineInstance> postCombines = new List<CombineInstance>();
            List<CombineInstance> railCombines = new List<CombineInstance>();

            Mesh unitPost = BuildChamferPostMesh(0.20f, 1.15f);
            Mesh unitRail = BuildBoxMesh(1.0f, 0.065f, 0.045f);

            int n = poly.Length;
            for (int edgeIdx = 0; edgeIdx < n; edgeIdx++)
            {
                FenceVertex a = poly[edgeIdx];
                FenceVertex b = poly[(edgeIdx + 1) % n];
                Vector2 p0 = new Vector2(a.x, a.y);
                Vector2 p1 = new Vector2(b.x, b.y);
                Vector2 diff = p1 - p0;
                float edgeLen = diff.magnitude;
                if (edgeLen < 1.0f) continue;

                Vector2 dir = diff / edgeLen;
                float segStep = 5.4f;
                int spans = Mathf.Max(1, Mathf.RoundToInt(edgeLen / segStep));

                for (int s = 0; s < spans; s++)
                {
                    float t0 = (float)s / spans;
                    float t1 = (float)(s + 1) / spans;
                    // Leave a natural visitor entrance opening near the NE edge (edge 4 -> Draupadi gate)
                    if (edgeIdx == n - 1 && s == spans / 2)
                    {
                        Vector2 pg = Vector2.Lerp(p0, p1, t0);
                        AddTransformedMesh(postCombines, unitPost, new Vector3(pg.x, SampleTerrainSurfaceY(pg.x, pg.y), pg.y), Quaternion.LookRotation(new Vector3(dir.x, 0f, dir.y)), Vector3.one);
                        continue;
                    }

                    Vector2 wp0 = Vector2.Lerp(p0, p1, t0);
                    Vector2 wp1 = Vector2.Lerp(p0, p1, t1);
                    float y0 = SampleTerrainSurfaceY(wp0.x, wp0.y);
                    float y1 = SampleTerrainSurfaceY(wp1.x, wp1.y);
                    Vector3 vStart = new Vector3(wp0.x, y0, wp0.y);
                    Vector3 vEnd = new Vector3(wp1.x, y1, wp1.y);
                    Quaternion postRot = Quaternion.LookRotation(new Vector3(dir.x, 0f, dir.y));

                    AddTransformedMesh(postCombines, unitPost, vStart, postRot, Vector3.one);

                    Vector3 spanVec = vEnd - vStart;
                    float spanLen = spanVec.magnitude;
                    if (spanLen > 0.2f)
                    {
                        Quaternion railRot = Quaternion.LookRotation(spanVec.normalized, Vector3.up) * Quaternion.Euler(0f, 90f, 0f);
                        Vector3 mid = (vStart + vEnd) * 0.5f;
                        AddTransformedMesh(railCombines, unitRail, mid + Vector3.up * 0.45f, railRot, new Vector3(spanLen, 1f, 1f));
                        AddTransformedMesh(railCombines, unitRail, mid + Vector3.up * 0.90f, railRot, new Vector3(spanLen, 1f, 1f));
                    }
                }
            }

            CreateCombinedObject("OSM_Fence_Posts_way103082949", parent, postCombines, "Assets/GeneratedMeshes/OsmFencePosts.asset", postMat);
            CreateCombinedObject("OSM_Fence_Rails_way103082949", parent, railCombines, "Assets/GeneratedMeshes/OsmFenceRails.asset", railMat);
            UnityEngine.Object.DestroyImmediate(unitPost);
            UnityEngine.Object.DestroyImmediate(unitRail);
        }

        // --- Procedural Weathered Granite Scatter & Boulders (B3, CC0 Rock061) ---

        private static void BuildRockScatter(Transform parent, List<Bounds> blockedBounds, Material rockMat)
        {
            Mesh[] templates = new Mesh[]
            {
                BuildFracturedRockMesh(11, 1.0f, 0.55f, 0.88f),
                BuildFracturedRockMesh(23, 0.85f, 0.42f, 1.15f),
                BuildFracturedRockMesh(47, 1.20f, 0.48f, 0.78f)
            };

            List<CombineInstance> rockCombines = new List<CombineInstance>();
            var rng = new System.Random(20270111);

            int placed = 0;
            int attempts = 0;
            while (placed < 82 && attempts < 600)
            {
                attempts++;
                // Scatter naturally along granite ridge margins & courtyard perimeter (-42..42 E, -56..42 N)
                float rx = (float)(rng.NextDouble() * 88.0 - 44.0);
                float rz = (float)(rng.NextDouble() * 100.0 - 56.0);

                // Keep central camera sightline plaza and stops well clear
                bool blocked = false;
                for (int i = 0; i < blockedBounds.Count; i++)
                {
                    Bounds b = blockedBounds[i];
                    Bounds expanded = new Bounds(b.center, b.size + new Vector3(3.4f, 6f, 3.4f));
                    if (expanded.Contains(new Vector3(rx, b.center.y, rz)))
                    {
                        blocked = true;
                        break;
                    }
                }
                if (blocked) continue;
                if (SamplePathWeight(rx, rz) > 0.32f) continue;

                // Prefer outcrop edge transition & fence margins
                float rockW = SampleOutcropBlend(rx, rz);
                if (rockW > 0.72f && rng.NextDouble() < 0.75) continue;

                float y = SampleTerrainSurfaceY(rx, rz);
                float scale = (placed % 5 == 0)
                    ? (float)(0.58 + rng.NextDouble() * 0.45)  // Occasional boulder
                    : (float)(0.20 + rng.NextDouble() * 0.30); // Pebbles/cobble outcrops
                Quaternion rot = Quaternion.Euler((float)(rng.NextDouble() * 16 - 8), (float)(rng.NextDouble() * 360), (float)(rng.NextDouble() * 16 - 8));

                AddTransformedMesh(
                    rockCombines,
                    templates[placed % templates.Length],
                    new Vector3(rx, y - scale * 0.14f, rz),
                    rot,
                    new Vector3(scale * 1.15f, scale * 0.80f, scale)
                );
                placed++;
            }

            CreateCombinedObject("CompoundGraniteScatter", parent, rockCombines, "Assets/GeneratedMeshes/CompoundGraniteScatter.asset", rockMat);
            for (int i = 0; i < templates.Length; i++) UnityEngine.Object.DestroyImmediate(templates[i]);
        }

        // --- Stylised Coastal Casuarina Trees Beyond OSM Fence (B2) ---

        private static void BuildStylisedCasuarinaTrees(Transform parent, FenceVertex[] fencePoly, Material trunkMat, Material foliageMat)
        {
            Mesh trunkProto = BuildTaperedConeMesh(7, 0.24f, 0.08f, 6.2f);
            Mesh foliageProto = BuildCasuarinaCanopyMesh();

            List<CombineInstance> trunkCombines = new List<CombineInstance>();
            List<CombineInstance> foliageCombines = new List<CombineInstance>();

            // Deterministic coastal grove positions outside the OSM fence (North, NE, East, SE & distant SW dunes), keeping camera overview sightline clear
            Vector2[] candidates = new Vector2[]
            {
                new Vector2(26f, 52f), new Vector2(36f, 44f), new Vector2(46f, 36f),
                new Vector2(52f, 22f), new Vector2(48f, 6f),  new Vector2(42f, -12f),
                new Vector2(34f, -28f), new Vector2(22f, -44f), new Vector2(6f, -64f),
                new Vector2(-12f, -66f), new Vector2(-26f, -56f), new Vector2(-42f, -44f),
                new Vector2(-6f, 62f), new Vector2(10f, 66f), new Vector2(-22f, 48f),
                new Vector2(58f, -4f), new Vector2(54f, -24f), new Vector2(40f, -52f),
                new Vector2(-52f, 28f), new Vector2(-46f, 42f), new Vector2(64f, 18f),
                new Vector2(-18f, -72f)
            };

            var rng = new System.Random(1984);
            for (int i = 0; i < candidates.Length; i++)
            {
                Vector2 c = candidates[i];
                float gx = c.x + (float)(rng.NextDouble() * 3.0 - 1.5);
                float gz = c.y + (float)(rng.NextDouble() * 3.0 - 1.5);
                float gy = SampleTerrainSurfaceY(gx, gz);
                float heightScale = (float)(0.85 + rng.NextDouble() * 0.55);
                float yaw = (float)(rng.NextDouble() * 360.0);

                AddTransformedMesh(
                    trunkCombines,
                    trunkProto,
                    new Vector3(gx, gy - 0.1f, gz),
                    Quaternion.Euler(0f, yaw, 0f),
                    new Vector3(1f, heightScale, 1f)
                );
                AddTransformedMesh(
                    foliageCombines,
                    foliageProto,
                    new Vector3(gx, gy + 2.4f * heightScale, gz),
                    Quaternion.Euler(0f, yaw + 18f, 0f),
                    new Vector3(0.95f + (heightScale - 1f) * 0.4f, heightScale, 0.95f + (heightScale - 1f) * 0.4f)
                );
            }

            CreateCombinedObject("PerimeterCasuarinaTrunks", parent, trunkCombines, "Assets/GeneratedMeshes/PerimeterCasuarinaTrunks.asset", trunkMat);
            CreateCombinedObject("PerimeterCasuarinaFoliage", parent, foliageCombines, "Assets/GeneratedMeshes/PerimeterCasuarinaFoliage.asset", foliageMat);
            UnityEngine.Object.DestroyImmediate(trunkProto);
            UnityEngine.Object.DestroyImmediate(foliageProto);
        }

        // --- Procedural Mesh Helpers ---

        private static void AddTransformedMesh(List<CombineInstance> list, Mesh mesh, Vector3 pos, Quaternion rot, Vector3 scale)
        {
            list.Add(new CombineInstance
            {
                mesh = mesh,
                transform = Matrix4x4.TRS(pos, rot, scale)
            });
        }

        private static void CreateCombinedObject(string name, Transform parent, List<CombineInstance> combines, string assetPath, Material mat)
        {
            if (combines == null || combines.Count == 0) return;
            Mesh combined = new Mesh { name = name + "Mesh" };
            combined.indexFormat = IndexFormat.UInt32;
            combined.CombineMeshes(combines.ToArray(), true, true);
            combined.RecalculateNormals();
            combined.RecalculateBounds();
            CreateStaticMeshObject(name, parent, combined, assetPath, mat, addCollider: false);
        }

        private static void CreateStaticMeshObject(string name, Transform parent, Mesh mesh, string assetPath, Material mat, bool addCollider)
        {
            if (AssetDatabase.LoadAssetAtPath<Mesh>(assetPath) != null)
            {
                AssetDatabase.DeleteAsset(assetPath);
            }
            AssetDatabase.CreateAsset(mesh, assetPath);

            GameObject go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var mf = go.AddComponent<MeshFilter>();
            mf.sharedMesh = mesh;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = mat;
            if (addCollider)
            {
                go.AddComponent<MeshCollider>().sharedMesh = mesh;
            }
        }

        private static Mesh BuildBoxMesh(float w, float h, float d)
        {
            GameObject temp = GameObject.CreatePrimitive(PrimitiveType.Cube);
            Mesh src = UnityEngine.Object.Instantiate(temp.GetComponent<MeshFilter>().sharedMesh);
            UnityEngine.Object.DestroyImmediate(temp);
            Vector3[] verts = src.vertices;
            for (int i = 0; i < verts.Length; i++)
            {
                verts[i] = new Vector3(verts[i].x * w, verts[i].y * h, verts[i].z * d);
            }
            src.vertices = verts;
            src.RecalculateNormals();
            src.RecalculateBounds();
            return src;
        }

        private static Mesh BuildChamferPostMesh(float width, float height)
        {
            Mesh m = BuildBoxMesh(width, height, width);
            Vector3[] v = m.vertices;
            for (int i = 0; i < v.Length; i++)
            {
                v[i].y += height * 0.5f;
                if (v[i].y > height * 0.9f)
                {
                    v[i].x *= 0.80f;
                    v[i].z *= 0.80f;
                }
            }
            m.vertices = v;
            m.RecalculateNormals();
            m.RecalculateBounds();
            return m;
        }

        private static Mesh BuildFracturedRockMesh(int seed, float sx, float sy, float sz)
        {
            GameObject temp = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            Mesh src = temp.GetComponent<MeshFilter>().sharedMesh;
            Mesh m = new Mesh();
            // Lower poly octahedron-like displaced rock (~60 tris) from grid sphere or custom icosahedron:
            UnityEngine.Object.DestroyImmediate(temp);

            // Build clean 24-vertex (44-tri) faceted geological boulder directly
            int lonSeg = 6;
            int latSeg = 4;
            List<Vector3> verts = new List<Vector3>();
            List<int> tris = new List<int>();
            for (int y = 0; y <= latSeg; y++)
            {
                float v = (float)y / latSeg;
                float phi = v * Mathf.PI;
                for (int x = 0; x <= lonSeg; x++)
                {
                    float u = (float)x / lonSeg;
                    float theta = u * Mathf.PI * 2f;
                    Vector3 p = new Vector3(
                        Mathf.Sin(phi) * Mathf.Cos(theta),
                        Mathf.Cos(phi),
                        Mathf.Sin(phi) * Mathf.Sin(theta)
                    );
                    float n = 0.78f + 0.25f * Mathf.Sin(p.x * 3.1f + seed) * Mathf.Cos(p.z * 2.7f - seed * 0.5f);
                    p = new Vector3(p.x * sx * n, p.y * sy * n, p.z * sz * n);
                    verts.Add(p);
                }
            }
            for (int y = 0; y < latSeg; y++)
            {
                for (int x = 0; x < lonSeg; x++)
                {
                    int i0 = y * (lonSeg + 1) + x;
                    int i1 = i0 + 1;
                    int i2 = (y + 1) * (lonSeg + 1) + x;
                    int i3 = i2 + 1;
                    tris.Add(i0); tris.Add(i1); tris.Add(i2);
                    tris.Add(i1); tris.Add(i3); tris.Add(i2);
                }
            }
            m.SetVertices(verts);
            m.SetTriangles(tris, 0);
            m.RecalculateNormals();
            m.RecalculateBounds();
            return m;
        }

        private static Mesh BuildTaperedConeMesh(int segs, float rBot, float rTop, float height)
        {
            Mesh m = new Mesh();
            List<Vector3> v = new List<Vector3>();
            List<int> t = new List<int>();
            for (int i = 0; i <= segs; i++)
            {
                float a = (float)i / segs * Mathf.PI * 2f;
                v.Add(new Vector3(Mathf.Cos(a) * rBot, 0f, Mathf.Sin(a) * rBot));
                v.Add(new Vector3(Mathf.Cos(a) * rTop, height, Mathf.Sin(a) * rTop));
            }
            for (int i = 0; i < segs; i++)
            {
                int b0 = i * 2, t0 = b0 + 1, b1 = b0 + 2, t1 = b0 + 3;
                t.Add(b0); t.Add(t0); t.Add(b1);
                t.Add(b1); t.Add(t0); t.Add(t1);
            }
            m.SetVertices(v);
            m.SetTriangles(t, 0);
            m.RecalculateNormals();
            return m;
        }

        private static Mesh BuildOrganicFoliageTuft(int seed, float rx, float ry, float rz)
        {
            // Irregular faceted foliage clump (7 lon x 4 lat perturbed vertices -> natural feathered silhouette)
            int lonSeg = 7;
            int latSeg = 4;
            var verts = new List<Vector3>();
            var tris = new List<int>();
            for (int y = 0; y <= latSeg; y++)
            {
                float v = (float)y / latSeg;
                float phi = v * Mathf.PI;
                for (int x = 0; x <= lonSeg; x++)
                {
                    float u = (float)x / lonSeg;
                    float theta = u * Mathf.PI * 2f;
                    Vector3 p = new Vector3(
                        Mathf.Sin(phi) * Mathf.Cos(theta),
                        Mathf.Cos(phi),
                        Mathf.Sin(phi) * Mathf.Sin(theta)
                    );
                    float n = 0.72f + 0.36f * Mathf.Sin(p.x * 4.7f + seed) * Mathf.Cos(p.z * 3.9f - seed * 0.7f);
                    verts.Add(new Vector3(p.x * rx * n, p.y * ry * (0.85f + 0.15f * n), p.z * rz * n));
                }
            }
            for (int y = 0; y < latSeg; y++)
            {
                for (int x = 0; x < lonSeg; x++)
                {
                    int i0 = y * (lonSeg + 1) + x;
                    int i1 = i0 + 1;
                    int i2 = (y + 1) * (lonSeg + 1) + x;
                    int i3 = i2 + 1;
                    tris.Add(i0); tris.Add(i1); tris.Add(i2);
                    tris.Add(i1); tris.Add(i3); tris.Add(i2);
                }
            }
            Mesh m = new Mesh();
            m.SetVertices(verts);
            m.SetTriangles(tris, 0);
            m.RecalculateNormals();
            return m;
        }

        private static Mesh BuildCasuarinaCanopyMesh()
        {
            // Airy asymmetric multi-clump coastal Casuarina foliage silhouette (no Christmas cones)
            List<CombineInstance> clumps = new List<CombineInstance>();
            (Vector3 pos, Vector3 scale, float tiltZ, int seed)[] specs =
            {
                (new Vector3(0.00f, 1.1f, 0.00f), new Vector3(1.85f, 1.25f, 1.75f), 4f, 101),
                (new Vector3(-0.75f, 1.9f, 0.55f), new Vector3(1.35f, 1.05f, 1.30f), -9f, 202),
                (new Vector3(0.80f, 2.3f, -0.45f), new Vector3(1.25f, 1.15f, 1.40f), 8f, 303),
                (new Vector3(0.15f, 3.0f, 0.25f), new Vector3(1.35f, 1.25f, 1.25f), -5f, 404),
                (new Vector3(-0.35f, 4.0f, -0.25f), new Vector3(0.95f, 1.15f, 0.90f), 6f, 505),
                (new Vector3(0.18f, 4.9f, 0.12f), new Vector3(0.62f, 0.90f, 0.65f), -4f, 606),
            };
            for (int i = 0; i < specs.Length; i++)
            {
                Mesh tuft = BuildOrganicFoliageTuft(specs[i].seed, specs[i].scale.x, specs[i].scale.y, specs[i].scale.z);
                clumps.Add(new CombineInstance
                {
                    mesh = tuft,
                    transform = Matrix4x4.TRS(specs[i].pos, Quaternion.Euler(specs[i].tiltZ * 0.5f, i * 47f, specs[i].tiltZ), Vector3.one)
                });
            }
            Mesh combined = new Mesh();
            combined.CombineMeshes(clumps.ToArray(), true, true);
            for (int i = 0; i < clumps.Count; i++) UnityEngine.Object.DestroyImmediate(clumps[i].mesh);
            return combined;
        }

        // --- PBR Materials & PostProcessing Profile ---

        private static Material BuildGraniteMonumentMaterial()
        {
            Shader sh = Shader.Find("LunarAurora/GraniteCompoundPBR");
            if (sh == null) sh = Shader.Find("Standard");

            Material mat = new Material(sh);
            string pfx = "Assets/Textures/CC0_PBR/Rock061/Rock061_2K-JPG_";
            mat.SetTexture("_MainTex", AssetDatabase.LoadAssetAtPath<Texture2D>(pfx + "Color.jpg"));
            mat.SetTexture("_BumpMap", AssetDatabase.LoadAssetAtPath<Texture2D>(pfx + "NormalGL.jpg"));
            if (mat.HasProperty("_RoughnessMap"))
            {
                mat.SetTexture("_RoughnessMap", AssetDatabase.LoadAssetAtPath<Texture2D>(pfx + "Roughness.jpg"));
            }
            mat.SetTexture("_OcclusionMap", AssetDatabase.LoadAssetAtPath<Texture2D>(pfx + "AmbientOcclusion.jpg"));
            SaveOrReplaceAsset(mat, "Assets/Materials/GraniteMonumentMat.mat");
            return AssetDatabase.LoadAssetAtPath<Material>("Assets/Materials/GraniteMonumentMat.mat");
        }

        private static Material BuildCompoundTerrainMaterial()
        {
            Shader sh = Shader.Find("LunarAurora/CompoundTerrainPBR");
            if (sh == null) sh = Shader.Find("Standard");

            Material mat = new Material(sh);
            string sandPfx = "Assets/Textures/CC0_PBR/Ground097/Ground097_2K-JPG_";
            string rockPfx = "Assets/Textures/CC0_PBR/Rock061/Rock061_2K-JPG_";

            mat.SetTexture("_SandTex", AssetDatabase.LoadAssetAtPath<Texture2D>(sandPfx + "Color.jpg"));
            mat.SetTexture("_SandBump", AssetDatabase.LoadAssetAtPath<Texture2D>(sandPfx + "NormalGL.jpg"));
            if (mat.HasProperty("_SandRough")) mat.SetTexture("_SandRough", AssetDatabase.LoadAssetAtPath<Texture2D>(sandPfx + "Roughness.jpg"));
            if (mat.HasProperty("_SandAO")) mat.SetTexture("_SandAO", AssetDatabase.LoadAssetAtPath<Texture2D>(sandPfx + "AmbientOcclusion.jpg"));

            mat.SetTexture("_RockTex", AssetDatabase.LoadAssetAtPath<Texture2D>(rockPfx + "Color.jpg"));
            mat.SetTexture("_RockBump", AssetDatabase.LoadAssetAtPath<Texture2D>(rockPfx + "NormalGL.jpg"));
            if (mat.HasProperty("_RockRough")) mat.SetTexture("_RockRough", AssetDatabase.LoadAssetAtPath<Texture2D>(rockPfx + "Roughness.jpg"));
            if (mat.HasProperty("_RockAO")) mat.SetTexture("_RockAO", AssetDatabase.LoadAssetAtPath<Texture2D>(rockPfx + "AmbientOcclusion.jpg"));

            SaveOrReplaceAsset(mat, "Assets/Materials/CompoundTerrainMat.mat");
            return AssetDatabase.LoadAssetAtPath<Material>("Assets/Materials/CompoundTerrainMat.mat");
        }

        private static Material BuildSimplePbrColorMaterial(string path, Color col, float metallic, float smoothness)
        {
            Material mat = new Material(Shader.Find("Standard"));
            mat.SetColor("_Color", col);
            mat.SetFloat("_Metallic", metallic);
            mat.SetFloat("_Glossiness", smoothness);
            SaveOrReplaceAsset(mat, path);
            return AssetDatabase.LoadAssetAtPath<Material>(path);
        }

        private static Material BuildProceduralSkyMaterial()
        {
            Shader skyShader = Shader.Find("Skybox/Procedural");
            if (skyShader == null) skyShader = Shader.Find("Standard");
            Material mat = new Material(skyShader);
            if (mat.HasProperty("_SunSize")) mat.SetFloat("_SunSize", 0.032f);
            if (mat.HasProperty("_SunSizeConvergence")) mat.SetFloat("_SunSizeConvergence", 6.0f);
            if (mat.HasProperty("_AtmosphereThickness")) mat.SetFloat("_AtmosphereThickness", 0.68f);
            if (mat.HasProperty("_SkyTint")) mat.SetColor("_SkyTint", new Color(0.50f, 0.50f, 0.50f, 1.0f));
            if (mat.HasProperty("_GroundColor")) mat.SetColor("_GroundColor", new Color(0.70f, 0.58f, 0.44f, 1.0f));
            if (mat.HasProperty("_Exposure")) mat.SetFloat("_Exposure", 1.06f);
            SaveOrReplaceAsset(mat, "Assets/Materials/CompoundSkyMat.mat");
            return AssetDatabase.LoadAssetAtPath<Material>("Assets/Materials/CompoundSkyMat.mat");
        }

        private static PostProcessProfile BuildPostProcessProfile()
        {
            const string profPath = "Assets/Materials/CompoundPostProfile.asset";
            PostProcessProfile existing = AssetDatabase.LoadAssetAtPath<PostProcessProfile>(profPath);
            if (existing != null)
            {
                AssetDatabase.DeleteAsset(profPath);
            }

            PostProcessProfile profile = ScriptableObject.CreateInstance<PostProcessProfile>();
            AssetDatabase.CreateAsset(profile, profPath);

            var bloom = profile.AddSettings<Bloom>();
            bloom.enabled.Override(true);
            bloom.intensity.Override(0.28f);
            bloom.threshold.Override(1.06f);
            bloom.softKnee.Override(0.55f);
            bloom.diffusion.Override(5.5f);
            AssetDatabase.AddObjectToAsset(bloom, profile);

            var ao = profile.AddSettings<AmbientOcclusion>();
            ao.enabled.Override(true);
            ao.mode.Override(AmbientOcclusionMode.ScalableAmbientObscurance);
            ao.intensity.Override(0.32f);
            ao.radius.Override(0.55f);
            ao.quality.Override(AmbientOcclusionQuality.Medium);
            AssetDatabase.AddObjectToAsset(ao, profile);

            var cg = profile.AddSettings<ColorGrading>();
            cg.enabled.Override(true);
            cg.tonemapper.Override(Tonemapper.ACES);
            cg.temperature.Override(4.0f);
            cg.saturation.Override(6.0f);
            cg.contrast.Override(8.0f);
            cg.postExposure.Override(0.10f);
            AssetDatabase.AddObjectToAsset(cg, profile);

            var vig = profile.AddSettings<Vignette>();
            vig.enabled.Override(true);
            vig.intensity.Override(0.16f);
            vig.smoothness.Override(0.35f);
            vig.rounded.Override(false);
            AssetDatabase.AddObjectToAsset(vig, profile);

            EditorUtility.SetDirty(profile);
            return profile;
        }

        private static Bounds CombineMonumentBounds(List<Bounds> list)
        {
            if (list == null || list.Count == 0) return new Bounds(Vector3.zero, Vector3.one);
            Bounds b = list[0];
            for (int i = 1; i < list.Count; i++) b.Encapsulate(list[i]);
            return b;
        }

        private static Bounds CombineFenceBounds(Bounds initial, FenceVertex[] fencePoly)
        {
            Bounds b = initial;
            if (fencePoly != null)
            {
                for (int i = 0; i < fencePoly.Length; i++)
                {
                    float y = SampleTerrainSurfaceY(fencePoly[i].x, fencePoly[i].y);
                    b.Encapsulate(new Vector3(fencePoly[i].x, y, fencePoly[i].y));
                }
            }
            return b;
        }

        private static void SaveOrReplaceAsset(UnityEngine.Object obj, string assetPath)
        {
            if (AssetDatabase.LoadAssetAtPath<UnityEngine.Object>(assetPath) != null)
            {
                AssetDatabase.DeleteAsset(assetPath);
            }
            AssetDatabase.CreateAsset(obj, assetPath);
        }

        // --- Budget Enforcement ---

        private static void AuditBudgets(List<KioskMonumentTarget> targets)
        {
            int totalTris = 0;
            int totalMeshes = 0;
            MeshFilter[] allFilters = UnityEngine.Object.FindObjectsByType<MeshFilter>();
            foreach (MeshFilter mf in allFilters)
            {
                if (mf == null || mf.sharedMesh == null) continue;
                int tris = mf.sharedMesh.triangles.Length / 3;
                totalTris += tris;
                totalMeshes++;
                Debug.Log($"[Budget] Mesh '{mf.gameObject.name}': {tris} triangles");
            }

            int maxTexDim = 0;
            int texCount = 0;
            string[] texGuids = AssetDatabase.FindAssets("t:Texture2D", new[] { "Assets/Textures" });
            foreach (string guid in texGuids)
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                Texture2D tex = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
                if (tex == null) continue;
                texCount++;
                int m = Mathf.Max(tex.width, tex.height);
                if (m > maxTexDim) maxTexDim = m;
                Debug.Log($"[Budget] Texture '{Path.GetFileName(path)}': {tex.width}x{tex.height} (imported max <= 2048)");
            }

            Debug.Log($"[Budget] SCENE_TOTAL_TRIANGLES={totalTris} (limit < {MAX_SCENE_TRIANGLES}) across {totalMeshes} meshes | MONUMENTS={targets.Count} | TEXTURES={texCount} (max dimension={maxTexDim} px, limit <= {MAX_TEXTURE_SIZE} px)");

            if (totalTris >= MAX_SCENE_TRIANGLES)
            {
                throw new InvalidOperationException($"Scene triangle budget exceeded: {totalTris} >= {MAX_SCENE_TRIANGLES}");
            }
            if (maxTexDim > MAX_TEXTURE_SIZE)
            {
                throw new InvalidOperationException($"Texture dimension budget exceeded: {maxTexDim} > {MAX_TEXTURE_SIZE}");
            }
        }
    }
}
