using UnityEngine;

namespace LunarAurora.Kiosk
{
    /// <summary>
    /// Relays an active 3840x2160 4K RenderTexture onto the primary display backbuffer when -4k-rt
    /// profiling is requested on a host display capped below 4K.
    /// </summary>
    [RequireComponent(typeof(Camera))]
    public class Kiosk4KBlitRelay : MonoBehaviour
    {
        public RenderTexture source4kTexture;

        void OnRenderImage(RenderTexture src, RenderTexture dest)
        {
            if (source4kTexture != null)
            {
                Graphics.Blit(source4kTexture, dest);
            }
            else
            {
                Graphics.Blit(src, dest);
            }
        }
    }
}
