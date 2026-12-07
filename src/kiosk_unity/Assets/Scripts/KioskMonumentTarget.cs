using UnityEngine;

namespace LunarAurora.Kiosk
{
    /// <summary>
    /// Metadata, framing target, and shader-based highlight controller attached to each
    /// Pancha Rathas monument or animal sculpture in the interactive Unity compound scene.
    /// </summary>
    public class KioskMonumentTarget : MonoBehaviour
    {
        [Header("Canonical Identification")]
        public string monumentId = "";
        public int stopStep = 0; // 1..5 for primary rathas; 0 for standalone animal sculptures
        public int linkedStopStep = 1; // nearest stop focus when clicked if stopStep == 0
        public string displayName = "";
        public string eraText = "7th century CE Pallava";
        public string subtitleText = "";
        public string placementNote = "";
        public bool coordVerified = true;
        public bool placementVerified = true;

        [Header("Sourced Facts & Commons Media")]
        public string[] facts = new string[0];
        public string sourceUrl = "";
        public string cardImageName = "";
        public Texture2D cardPhotoTexture;
        public string photoCredit = "";
        public string modelAttribution = "Stylised model by Team Lunar Aurora, not survey-accurate";

        [Header("Orbit Camera Framing")]
        public Vector3 focusLocalOffset = new Vector3(0f, 2.2f, 0f);
        public float idealOrbitDistance = 14.0f;
        public float idealYawDeg = -55f;
        public float idealPitchDeg = 22f;

        private Renderer[] cachedRenderers;
        private MaterialPropertyBlock propBlock;
        private float currentHighlight = 0f;
        private float targetHighlight = 0f;

        private static readonly int HighlightAmountId = Shader.PropertyToID("_HighlightAmount");
        private static readonly int HighlightColorId = Shader.PropertyToID("_HighlightColor");

        void Awake()
        {
            CacheRenderers();
        }

        public void CacheRenderers()
        {
            cachedRenderers = GetComponentsInChildren<Renderer>(true);
            if (propBlock == null) propBlock = new MaterialPropertyBlock();
        }

        public Vector3 GetFocusWorldPosition()
        {
            return transform.position + focusLocalOffset;
        }

        public void SetHighlighted(bool highlighted)
        {
            targetHighlight = highlighted ? 1.0f : 0.0f;
            if (cachedRenderers == null) CacheRenderers();
        }

        void Update()
        {
            if (Mathf.Abs(currentHighlight - targetHighlight) < 0.005f && currentHighlight == targetHighlight)
            {
                return;
            }
            currentHighlight = Mathf.MoveTowards(currentHighlight, targetHighlight, Time.unscaledDeltaTime * 4.5f);
            ApplyHighlight(currentHighlight);
        }

        public void ApplyHighlight(float amount)
        {
            if (cachedRenderers == null) CacheRenderers();
            if (cachedRenderers == null) return;

            Color glowCol = placementVerified ? new Color(1.0f, 0.80f, 0.25f, 1.0f) : new Color(0.25f, 0.88f, 1.0f, 1.0f);
            foreach (Renderer r in cachedRenderers)
            {
                if (r == null) continue;
                r.GetPropertyBlock(propBlock);
                propBlock.SetFloat(HighlightAmountId, amount);
                propBlock.SetColor(HighlightColorId, glowCol);
                r.SetPropertyBlock(propBlock);
            }
        }
    }
}
