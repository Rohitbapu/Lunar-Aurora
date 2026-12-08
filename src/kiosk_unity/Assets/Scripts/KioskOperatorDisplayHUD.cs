using UnityEngine;
using UnityEngine.UI;
#if SRDISPLAY_SDK_PRESENT
using SRD.Core;
#endif

namespace LunarAurora.Kiosk
{
    /// <summary>
    /// Secondary Display (Display 1 / SRD2DView.DisplayIndex) Operator HUD component.
    /// Keeps 2D UI completely off the stereoscopic Sony ELF-SR1 display when hardware SRD mode is active,
    /// rendering telemetry, active monument info, and keyboard shortcuts onto a second-display ScreenSpaceOverlay Canvas.
    /// Remains inactive in single-screen No-SRD simulation mode.
    /// </summary>
    public class KioskOperatorDisplayHUD : MonoBehaviour
    {
        public KioskUIManager uiManager;
        public int secondaryDisplayIndex = 1;

        private Canvas operatorCanvas;
        private Text operatorStatusText;
        private int lastUpdatedSecond = -1;

        void OnEnable()
        {
            RefreshVisibility();
        }

        public void SetTargetDisplayIndex(int displayIndex)
        {
            secondaryDisplayIndex = Mathf.Max(1, displayIndex);
            if (operatorCanvas != null)
            {
                operatorCanvas.targetDisplay = secondaryDisplayIndex;
            }
            Camera cam = GetComponent<Camera>();
            if (cam != null)
            {
                cam.targetDisplay = secondaryDisplayIndex;
            }
        }

        public void RefreshVisibility()
        {
            bool shouldShow = IsSecondDisplayOperatorActive();
            if (!shouldShow)
            {
                if (operatorCanvas != null) operatorCanvas.gameObject.SetActive(false);
                return;
            }

            EnsureCanvas();
            if (operatorCanvas != null)
            {
                operatorCanvas.targetDisplay = secondaryDisplayIndex;
                operatorCanvas.gameObject.SetActive(true);
            }
            UpdateHudText(force: true);
        }

        void Update()
        {
            if (!IsSecondDisplayOperatorActive())
            {
                if (operatorCanvas != null && operatorCanvas.gameObject.activeSelf)
                {
                    operatorCanvas.gameObject.SetActive(false);
                }
                return;
            }

            int sec = Mathf.FloorToInt(Time.unscaledTime * 2f);
            if (sec != lastUpdatedSecond)
            {
                lastUpdatedSecond = sec;
                UpdateHudText(force: false);
            }
        }

        private bool IsSecondDisplayOperatorActive()
        {
            if (uiManager == null || !uiManager.showOperatorPanel) return false;
            if (uiManager.srDisplayController == null || !uiManager.srDisplayController.hardwareSdkActive) return false;
            return Display.displays.Length > 1;
        }

        private void EnsureCanvas()
        {
            if (operatorCanvas != null) return;

            GameObject canvasGo = new GameObject("OperatorHUDSecondDisplayCanvas");
            canvasGo.transform.SetParent(transform, false);

            operatorCanvas = canvasGo.AddComponent<Canvas>();
            operatorCanvas.renderMode = RenderMode.ScreenSpaceOverlay;
            operatorCanvas.targetDisplay = secondaryDisplayIndex;
            operatorCanvas.sortingOrder = 50;

            CanvasScaler scaler = canvasGo.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);

            GameObject panelGo = new GameObject("OperatorStatusPanel");
            panelGo.transform.SetParent(canvasGo.transform, false);
            Image bg = panelGo.AddComponent<Image>();
            bg.color = new Color(0.04f, 0.07f, 0.13f, 0.92f);

            RectTransform panelRect = panelGo.GetComponent<RectTransform>();
            panelRect.anchorMin = new Vector2(0.03f, 0.72f);
            panelRect.anchorMax = new Vector2(0.45f, 0.96f);
            panelRect.offsetMin = Vector2.zero;
            panelRect.offsetMax = Vector2.zero;

            GameObject textGo = new GameObject("OperatorStatusText");
            textGo.transform.SetParent(panelGo.transform, false);
            operatorStatusText = textGo.AddComponent<Text>();
            Font f = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            if (f == null) f = Font.CreateDynamicFontFromOSFont("Arial", 22);
            operatorStatusText.font = f;
            operatorStatusText.fontSize = 22;
            operatorStatusText.lineSpacing = 1.25f;
            operatorStatusText.color = new Color(0.92f, 0.96f, 1.0f, 1.0f);
            operatorStatusText.alignment = TextAnchor.UpperLeft;
            operatorStatusText.supportRichText = true;

            RectTransform textRect = textGo.GetComponent<RectTransform>();
            textRect.anchorMin = Vector2.zero;
            textRect.anchorMax = Vector2.one;
            textRect.offsetMin = new Vector2(20f, 16f);
            textRect.offsetMax = new Vector2(-20f, -16f);
        }

        private void UpdateHudText(bool force)
        {
            if (operatorStatusText == null || uiManager == null) return;

            var srCtrl = uiManager.srDisplayController;
            var bridge = uiManager.networkBridge;
            var sel = uiManager.SelectedMonument;

            string activeStop = sel != null
                ? (sel.stopStep > 0 ? $"Stop {sel.stopStep}/5: {sel.displayName}" : sel.displayName)
                : "Compound Overview (All 5 Rathas + Animals)";

            string syncText = bridge != null && bridge.focusSyncOnline
                ? $"ONLINE (seq={bridge.lastFocusSeq}, src={bridge.lastFocusSource})"
                : "OFFLINE (Local Mode)";

            string sdkLine = srCtrl != null && srCtrl.hardwareSdkActive
                ? $"Sony ELF-SR1 Active (SDK v{srCtrl.srdSdkVersion}, runtime={srCtrl.srdRuntimeVersion})"
                : "No-SRD simulation mode";

            operatorStatusText.text =
                $"<color=#f4c430><b>LUNAR AURORA • Operator HUD (Display {secondaryDisplayIndex})</b></color>\n" +
                $"Display Mode: {sdkLine}\n" +
                $"Active View: {activeStop}\n" +
                $"LAN Sync: {syncText}\n" +
                $"Controls: [0/Space] Overview  [1-5] Stops  [6-8] Animals  [T] Guided Tour  [Esc] Stop";
        }
    }
}
