using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.SceneManagement;
#if SRDISPLAY_SDK_PRESENT
using LunarAurora.Kiosk;
using SRD.Core;
#endif

namespace LunarAurora.Editor
{
    /// <summary>
    /// Injects Sony's gitignored SRDisplayManager.prefab into MainKioskScene only at player build or Play-mode time
    /// when SRDISPLAY_SDK_PRESENT is active, keeping the committed MainKioskScene.unity asset 100% free of missing-prefab
    /// references on clean clones.
    /// </summary>
    public class SRDisplaySceneInject : IProcessSceneWithReport
    {
        public int callbackOrder => 0;

        public void OnProcessScene(Scene scene, BuildReport report)
        {
#if SRDISPLAY_SDK_PRESENT
            if (scene.name != "MainKioskScene") return;

            if (Object.FindAnyObjectByType<SRDManager>(FindObjectsInactive.Include) != null)
            {
                return;
            }

            GameObject srdPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(
                "Assets/SRDisplayUnityPlugin/Runtime/Prefabs/SRDisplayManager.prefab"
            );
            if (srdPrefab == null)
            {
                Debug.LogWarning("[SRDisplaySceneInject] SRDisplayManager.prefab not found inside Assets/SRDisplayUnityPlugin/Runtime/Prefabs/.");
                return;
            }

            SRDisplayViewerController srCtrl = Object.FindAnyObjectByType<SRDisplayViewerController>(FindObjectsInactive.Include);
            KioskOrbitCameraController orbitCtrl = Object.FindAnyObjectByType<KioskOrbitCameraController>(FindObjectsInactive.Include);
            float overviewScale = (srCtrl != null && srCtrl.computedOverviewSrdScale > 0f)
                ? srCtrl.computedOverviewSrdScale
                : 341.4f;

            GameObject srdInst = Object.Instantiate(srdPrefab);
            srdInst.name = "SRDisplayManager";
            SceneManager.MoveGameObjectToScene(srdInst, scene);

            SRDManager srdMgr = srdInst.GetComponent<SRDManager>();
            if (srdMgr != null)
            {
                srdMgr.SRDViewSpaceScale = overviewScale;
                srdMgr.IsSRRenderingActive = true;
                srdMgr.IsSpatialClippingActive = true;
                srdMgr.IsCrosstalkCorrectionActive = true;
                srdMgr.IsHighImageQualityMode = true;
            }

            Vector3 pivot = orbitCtrl != null ? orbitCtrl.overviewPivot : new Vector3(1.6f, 2.2f, -9.0f);
            Vector3 flatFwd = Vector3.forward;
            if (srCtrl != null && srCtrl.fallbackHoloCamera != null)
            {
                Vector3 projected = Vector3.ProjectOnPlane(srCtrl.fallbackHoloCamera.transform.forward, Vector3.up);
                if (projected.sqrMagnitude > 0.001f) flatFwd = projected.normalized;
            }
            Quaternion srdRot = Quaternion.LookRotation(flatFwd, Vector3.up);
            Vector3 localVolCenter = new Vector3(
                0f,
                SRDisplayViewerController.ElfSr1VolumeHeightM * 0.5f,
                SRDisplayViewerController.ElfSr1VolumeDepthM * 0.5f
            );

            srdInst.transform.rotation = srdRot;
            srdInst.transform.position = pivot - srdRot * (localVolCenter * overviewScale);
            srdInst.transform.localScale = Vector3.one * overviewScale;

            foreach (Camera sc in srdInst.GetComponentsInChildren<Camera>(true))
            {
                sc.clearFlags = CameraClearFlags.Skybox;
                sc.allowHDR = true;
                sc.nearClipPlane = 0.05f;
                sc.farClipPlane = 800f;
                sc.depthTextureMode |= DepthTextureMode.DepthNormals;
            }
            foreach (AudioListener al in srdInst.GetComponentsInChildren<AudioListener>(true))
            {
                al.enabled = false; // CompoundOrbitCamera keeps the sole active AudioListener
            }

            Transform watcherAnchor = srdInst.transform.Find("Presence/WatcherAnchor");
            if (srCtrl != null && watcherAnchor != null)
            {
                srCtrl.watcherTargetTransform = watcherAnchor;
            }

            Debug.Log($"[SRDisplaySceneInject] Injected Sony SRDisplayManager.prefab into {scene.name} (SRDViewSpaceScale={overviewScale:F1}).");
#endif
        }
    }
}
