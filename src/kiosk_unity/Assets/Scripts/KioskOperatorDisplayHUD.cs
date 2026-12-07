using UnityEngine;

namespace LunarAurora.Kiosk
{
    /// <summary>
    /// Secondary Display (Display 1) Operator HUD GUI component (retained cleanly for dual-screen setups).
    /// Kept in its own file matching the class name so Unity serializes a stable MonoScript GUID into MainKioskScene.
    /// </summary>
    public class KioskOperatorDisplayHUD : MonoBehaviour
    {
        public KioskUIManager uiManager;

        void OnGUI()
        {
            if (uiManager == null || !uiManager.showOperatorPanel) return;
            if (uiManager.srDisplayController == null || !uiManager.srDisplayController.hardwareSdkActive) return;
            if (Display.displays.Length <= 1) return;
            GUI.Box(
                new Rect(20, 20, 440, 90),
                "<b>LUNAR AURORA • Operator HUD (second display)</b>\nNo-SRD simulation mode\nUse primary window or keys 1-5 to navigate."
            );
        }
    }
}
