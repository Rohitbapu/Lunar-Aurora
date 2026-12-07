using System;
using System.Collections.Generic;
using System.IO;
using LunarAurora.Kiosk;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace LunarAurora.Editor
{
    /// <summary>
    /// Programmatic, rerunnable Editor builder that constructs Assets/Scenes/MainKioskScene.unity
    /// strictly from repo data (Assets/StreamingAssets/pancha_rathas_scene_data.json seeded from
    /// lunar_aurora.db), tools/blender/exports_unity/*.fbx, and CC0 PBR stone/sand textures.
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
        private class CompoundManifest
        {
            public string site_name;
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
            Material outcropMat = BuildOutcropMaterial();
            Material sandyGroundMat = BuildSandyGroundMaterial();
            Material skyMat = BuildProceduralSkyMaterial();

            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            // 1. Sandy Ground & Granite Outcrop Base
            GameObject envRoot = new GameObject("PanchaRathasEnvironment");
            CreateTerrainObject(
                "SandyCompoundGround",
                envRoot.transform,
                BuildSandGroundMesh(),
                "Assets/GeneratedMeshes/SandyCompoundGround.asset",
                sandyGroundMat
            );
            CreateTerrainObject(
                "GraniteBedrockOutcrop",
                envRoot.transform,
                BuildGraniteOutcropMesh(),
                "Assets/GeneratedMeshes/GraniteBedrockOutcrop.asset",
                outcropMat
            );

            // 2. Keep skybox & main sun saved in scene settings
            RenderSettings.skybox = skyMat;

            // 3. Instantiate 5 Rathas + 3 Animal Sculptures strictly from DB / straight-line manifest coords
            GameObject monumentsRoot = new GameObject("Monuments");
            List<KioskMonumentTarget> targets = new List<KioskMonumentTarget>();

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
                    graniteMat: graniteMonumentMat
                );
                targets.Add(t);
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
                        graniteMat: graniteMonumentMat
                    );
                    targets.Add(t);
                }
            }

            // 4. Lighting, Orbit Camera, Backend Sync & UI
            GameObject sunObj = new GameObject("NoaaDirectionalSun");
            Light sun = sunObj.AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.shadows = LightShadows.Soft;
            sun.shadowStrength = 0.85f;
            sun.shadowBias = 0.04f;
            sun.shadowNormalBias = 0.35f;

            GameObject bridgeObj = new GameObject("KioskNetworkBridge");
            KioskNetworkBridge bridge = bridgeObj.AddComponent<KioskNetworkBridge>();

            var noaaCtrl = sunObj.AddComponent<KioskNoaaLightingController>();
            noaaCtrl.directionalSunLight = sun;
            noaaCtrl.skyboxMaterial = skyMat;
            noaaCtrl.networkBridge = bridge;
            RenderSettings.sun = sun;
            noaaCtrl.ApplySolarLighting();

            GameObject camObj = new GameObject("CompoundOrbitCamera");
            camObj.tag = "MainCamera";
            Camera cam = camObj.AddComponent<Camera>();
            cam.clearFlags = CameraClearFlags.Skybox;
            cam.nearClipPlane = 0.25f;
            cam.farClipPlane = 260f;
            cam.fieldOfView = 45f;
            camObj.AddComponent<AudioListener>();

            var srCtrl = camObj.AddComponent<SRDisplayViewerController>();
            srCtrl.fallbackHoloCamera = cam;

            var orbitCtrl = camObj.AddComponent<KioskOrbitCameraController>();
            orbitCtrl.monumentTargets = targets.ToArray();
            orbitCtrl.overviewPivot = new Vector3(1.5f, 2.4f, -8.5f);
            orbitCtrl.overviewDistance = 50.0f;
            orbitCtrl.overviewYawDeg = 72.0f;   // WSW view framing all 5 Rathas, animals & horizon sky cleanly
            orbitCtrl.overviewPitchDeg = 18.0f;
            orbitCtrl.SnapToOverview();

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
            opCam.cullingMask = 0; // GUI-only on secondary display; never re-render 3D over main camera
            opCam.depth = -10;
            opCam.enabled = false;
            opCam.clearFlags = CameraClearFlags.SolidColor;
            opCam.backgroundColor = new Color(0.03f, 0.05f, 0.09f, 1f);
            var opHud = opCamObj.AddComponent<KioskOperatorDisplayHUD>();
            opHud.uiManager = uiMgr;

            // 5. Enforce triangle & texture budgets loudly and persist generated assets BEFORE saving the scene
            AuditBudgets(targets);

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            EditorSceneManager.SaveScene(scene, SCENE_PATH);
            AssetDatabase.SaveAssets();
            Debug.Log($"[SceneBuilder] Saved Pancha Rathas interactive scene at {SCENE_PATH}");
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
                bool isCard = path.Replace("\\", "/").Contains("/Cards/");
                bool isNormal = path.IndexOf("_NormalGL", StringComparison.OrdinalIgnoreCase) >= 0;
                int desiredMax = isCard ? 1024 : MAX_TEXTURE_SIZE;

                if (imp.maxTextureSize != desiredMax)
                {
                    imp.maxTextureSize = desiredMax;
                    dirty = true;
                }
                if (isNormal && imp.textureType != TextureImporterType.NormalMap)
                {
                    imp.textureType = TextureImporterType.NormalMap;
                    dirty = true;
                }
                if (isCard && imp.npotScale != TextureImporterNPOTScale.None)
                {
                    imp.npotScale = TextureImporterNPOTScale.None;
                    dirty = true;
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
            Material graniteMat)
        {
            string assetPath = $"Assets/Models/{fbxFile}";
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(assetPath);
            if (prefab == null)
            {
                throw new FileNotFoundException($"Missing FBX asset in Unity project: {assetPath}");
            }

            GameObject inst = (GameObject)PrefabUtility.InstantiatePrefab(prefab, parent);
            inst.name = stopStep > 0 ? $"Stop{stopStep}_{id}" : $"Sculpture_{id}";

            // Our Blender exports orient the front facade (+Z in local mesh space):
            // West-facing = -X -> Rotate -90 deg around Y; South-facing = -Z -> Rotate 180 deg around Y.
            float yawOffset = string.Equals(facing, "south", StringComparison.OrdinalIgnoreCase) ? 180.0f : -90.0f;
            inst.transform.position = new Vector3(xEast, 0f, zNorth);
            inst.transform.rotation = Quaternion.Euler(0f, yawOffset, 0f);
            inst.transform.localScale = Vector3.one;

            MeshRenderer[] renderers = inst.GetComponentsInChildren<MeshRenderer>(true);
            foreach (MeshRenderer mr in renderers)
            {
                mr.sharedMaterial = graniteMat;
            }

            // Compute world bounds strictly from mesh vertices in current hierarchy so EditMode AABBs are exact
            Bounds bounds = ComputeExactMeshWorldBounds(inst);
            float groundY = SampleTerrainSurfaceY(xEast, zNorth);
            float sinkMeters = 0.04f;
            inst.transform.position += new Vector3(0f, (groundY - bounds.min.y) - sinkMeters, 0f);
            bounds = ComputeExactMeshWorldBounds(inst);

            // Add tight world-aligned BoxCollider for click selection without expensive MeshCollider overhead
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

        // --- Analytical Terrain Height & Procedural Meshes ---

        private static float SmoothRange(float edge0, float edge1, float x)
        {
            float t = Mathf.Clamp01((x - edge0) / (edge1 - edge0));
            return t * t * (3f - 2f * t);
        }

        private static float DistanceToRidgeSegment(float x, float z)
        {
            // Pink granite spine running roughly from Draupadi (14.2, 6.1) through Bhima (0.8, -12.2) to Dharmaraja (-8.4, -28.2)
            Vector2 a = new Vector2(15.5f, 8.5f);
            Vector2 b = new Vector2(-9.5f, -30.5f);
            Vector2 p = new Vector2(x, z);
            Vector2 ab = b - a;
            float t = Mathf.Clamp01(Vector2.Dot(p - a, ab) / ab.sqrMagnitude);
            return Vector2.Distance(p, a + ab * t);
        }

        private static float SampleOutcropHeight(float x, float z)
        {
            float d = DistanceToRidgeSegment(x, z);
            float warp = Mathf.Sin(x * 0.27f + z * 0.19f) * 1.4f + Mathf.Cos(z * 0.31f - x * 0.13f) * 0.9f;
            float ridge = (1.0f - SmoothRange(0.0f, 12.8f, d + warp)) * 0.24f;
            float micro = (Mathf.Sin(x * 0.45f) * Mathf.Cos(z * 0.37f)) * 0.03f;
            float falloff = 1.0f - SmoothRange(7.5f, 12.8f, d + warp);
            return -0.20f + ridge + micro * falloff;
        }

        private static float SampleSandHeight(float x, float z)
        {
            float radial = new Vector2(x - 2.0f, z + 10.0f).magnitude;
            float edgeWave = SmoothRange(30f, 95f, radial) * (Mathf.Sin(x * 0.07f) * Mathf.Cos(z * 0.07f) * 0.65f + 0.35f);
            return edgeWave;
        }

        private static float SampleTerrainSurfaceY(float x, float z)
        {
            return Mathf.Max(SampleSandHeight(x, z), SampleOutcropHeight(x, z));
        }

        private static Mesh BuildSandGroundMesh()
        {
            return BuildGridMesh("SandyCompoundGroundMesh", -180f, 180f, -190f, 170f, 56, 56, 18f, SampleSandHeight);
        }

        private static Mesh BuildGraniteOutcropMesh()
        {
            return BuildGridMesh("GraniteBedrockOutcropMesh", -22f, 28f, -42f, 20f, 42, 46, 8f, SampleOutcropHeight);
        }

        private static Mesh BuildGridMesh(
            string name,
            float minX,
            float maxX,
            float minZ,
            float maxZ,
            int segX,
            int segZ,
            float uvTilingMeters,
            Func<float, float, float> heightFn)
        {
            Mesh m = new Mesh { name = name };
            int vx = segX + 1;
            int vz = segZ + 1;
            Vector3[] verts = new Vector3[vx * vz];
            Vector2[] uvs = new Vector2[vx * vz];
            int[] tris = new int[segX * segZ * 6];

            for (int iz = 0; iz < vz; iz++)
            {
                float tz = (float)iz / segZ;
                float z = Mathf.Lerp(minZ, maxZ, tz);
                for (int ix = 0; ix < vx; ix++)
                {
                    float tx = (float)ix / segX;
                    float x = Mathf.Lerp(minX, maxX, tx);
                    int idx = iz * vx + ix;
                    verts[idx] = new Vector3(x, heightFn(x, z), z);
                    uvs[idx] = new Vector2((x - minX) / uvTilingMeters, (z - minZ) / uvTilingMeters);
                }
            }

            int ti = 0;
            for (int iz = 0; iz < segZ; iz++)
            {
                for (int ix = 0; ix < segX; ix++)
                {
                    int bl = iz * vx + ix;
                    int br = bl + 1;
                    int tl = bl + vx;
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
            m.triangles = tris;
            m.RecalculateNormals();
            m.RecalculateBounds();
            return m;
        }

        private static void CreateTerrainObject(string name, Transform parent, Mesh mesh, string assetPath, Material mat)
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
            go.AddComponent<MeshCollider>().sharedMesh = mesh;
        }

        // --- PBR Materials ---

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
            SaveOrReplaceMaterial(mat, "Assets/Materials/GraniteMonumentMat.mat");
            return AssetDatabase.LoadAssetAtPath<Material>("Assets/Materials/GraniteMonumentMat.mat");
        }

        private static Material BuildOutcropMaterial()
        {
            Material mat = new Material(Shader.Find("Standard"));
            string pfx = "Assets/Textures/CC0_PBR/Rock061/Rock061_2K-JPG_";
            mat.SetTexture("_MainTex", AssetDatabase.LoadAssetAtPath<Texture2D>(pfx + "Color.jpg"));
            mat.SetTexture("_BumpMap", AssetDatabase.LoadAssetAtPath<Texture2D>(pfx + "NormalGL.jpg"));
            mat.SetTexture("_OcclusionMap", AssetDatabase.LoadAssetAtPath<Texture2D>(pfx + "AmbientOcclusion.jpg"));
            mat.EnableKeyword("_NORMALMAP");
            mat.SetColor("_Color", new Color(0.84f, 0.72f, 0.60f, 1.0f));
            mat.SetFloat("_BumpScale", 0.90f);
            mat.SetFloat("_Metallic", 0.0f);
            mat.SetFloat("_Glossiness", 0.22f);
            mat.mainTextureScale = new Vector2(4.0f, 5.5f);
            SaveOrReplaceMaterial(mat, "Assets/Materials/BedrockOutcropMat.mat");
            return AssetDatabase.LoadAssetAtPath<Material>("Assets/Materials/BedrockOutcropMat.mat");
        }

        private static Material BuildSandyGroundMaterial()
        {
            Material mat = new Material(Shader.Find("Standard"));
            string pfx = "Assets/Textures/CC0_PBR/Ground097/Ground097_2K-JPG_";
            mat.SetTexture("_MainTex", AssetDatabase.LoadAssetAtPath<Texture2D>(pfx + "Color.jpg"));
            mat.SetTexture("_BumpMap", AssetDatabase.LoadAssetAtPath<Texture2D>(pfx + "NormalGL.jpg"));
            mat.SetTexture("_OcclusionMap", AssetDatabase.LoadAssetAtPath<Texture2D>(pfx + "AmbientOcclusion.jpg"));
            mat.EnableKeyword("_NORMALMAP");
            mat.SetColor("_Color", new Color(0.76f, 0.67f, 0.53f, 1.0f));
            mat.SetFloat("_BumpScale", 0.55f);
            mat.SetFloat("_Metallic", 0.0f);
            mat.SetFloat("_Glossiness", 0.14f);
            SaveOrReplaceMaterial(mat, "Assets/Materials/SandyGroundMat.mat");
            return AssetDatabase.LoadAssetAtPath<Material>("Assets/Materials/SandyGroundMat.mat");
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
            if (mat.HasProperty("_Exposure")) mat.SetFloat("_Exposure", 1.08f);
            SaveOrReplaceMaterial(mat, "Assets/Materials/CompoundSkyMat.mat");
            return AssetDatabase.LoadAssetAtPath<Material>("Assets/Materials/CompoundSkyMat.mat");
        }

        private static void SaveOrReplaceMaterial(Material mat, string assetPath)
        {
            if (AssetDatabase.LoadAssetAtPath<Material>(assetPath) != null)
            {
                AssetDatabase.DeleteAsset(assetPath);
            }
            AssetDatabase.CreateAsset(mat, assetPath);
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
