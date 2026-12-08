Shader "LunarAurora/CompoundTerrainPBR"
{
    Properties
    {
        _SandTex ("Sand Albedo (CC0 Ground097)", 2D) = "white" {}
        _SandBump ("Sand Normal (CC0 Ground097)", 2D) = "bump" {}
        _SandRough ("Sand Roughness (CC0 Ground097)", 2D) = "white" {}
        _SandAO ("Sand AO (CC0 Ground097)", 2D) = "white" {}
        _SandTint ("Sand Warm Tint", Color) = (0.78, 0.69, 0.54, 1.0)
        _SandScale ("Sand UV Scale (m^-1)", Float) = 0.085

        _RockTex ("Granite Outcrop Albedo (CC0 Rock061)", 2D) = "white" {}
        _RockBump ("Granite Normal (CC0 Rock061)", 2D) = "bump" {}
        _RockRough ("Granite Roughness (CC0 Rock061)", 2D) = "white" {}
        _RockAO ("Granite AO (CC0 Rock061)", 2D) = "white" {}
        _RockTint ("Outcrop Granite Tint", Color) = (0.72, 0.60, 0.49, 1.0)
        _RockScale ("Outcrop UV Scale (m^-1)", Float) = 0.22
        _BumpStrength ("Bump Strength", Range(0.0, 1.5)) = 0.72
    }

    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }
        LOD 250

        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows addshadow vertex:vert
        #pragma target 3.0

        sampler2D _SandTex;
        sampler2D _SandBump;
        sampler2D _SandRough;
        sampler2D _SandAO;
        fixed4 _SandTint;
        float _SandScale;

        sampler2D _RockTex;
        sampler2D _RockBump;
        sampler2D _RockRough;
        sampler2D _RockAO;
        fixed4 _RockTint;
        float _RockScale;
        float _BumpStrength;

        struct Input
        {
            float3 wPos;
            fixed4 vColor;
        };

        void vert(inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            o.wPos = mul(unity_ObjectToWorld, v.vertex).xyz;
            o.vColor = v.color;
        }

        // Dual-scale rotated UV sampling eliminates repeating grid seams across large grounds
        half4 SampleAntiTile(sampler2D tex, float2 wp, float scale)
        {
            float2 uvA = wp * scale;
            // Rotate second sample ~37 deg + scale slightly differently to break periodicity
            float2 uvB = float2(
                wp.x * 0.7986 - wp.y * 0.6018,
                wp.x * 0.6018 + wp.y * 0.7986
            ) * (scale * 0.59) + float2(0.37, 0.71);

            float blendW = 0.5 + 0.5 * sin(wp.x * 0.095 + sin(wp.y * 0.083) * 2.1);
            return lerp(tex2D(tex, uvA), tex2D(tex, uvB), blendW * 0.55);
        }

        void surf(Input IN, inout SurfaceOutputStandard o)
        {
            float2 xz = IN.wPos.xz;

            // Multi-frequency geological edge modulation hides hard polygon boundary around Dharmaraja & ridge
            float edgeNoise = (sin(xz.x * 0.42 + cos(xz.y * 0.37)) * 0.5 + cos(xz.y * 0.71 - xz.x * 0.29) * 0.3) * 0.12;
            float rockMask = saturate((IN.vColor.r + edgeNoise - 0.18) / 0.55);
            rockMask = rockMask * rockMask * (3.0 - 2.0 * rockMask);

            half3 sandCol = SampleAntiTile(_SandTex, xz, _SandScale).rgb * _SandTint.rgb;
            half sandRough = SampleAntiTile(_SandRough, xz, _SandScale).r;
            half sandAO = SampleAntiTile(_SandAO, xz, _SandScale).g;
            half3 sandN = UnpackScaleNormal(SampleAntiTile(_SandBump, xz, _SandScale), _BumpStrength * 0.75);

            half3 rockCol = SampleAntiTile(_RockTex, xz, _RockScale).rgb * _RockTint.rgb;
            half rockRough = SampleAntiTile(_RockRough, xz, _RockScale).r;
            half rockAO = SampleAntiTile(_RockAO, xz, _RockScale).g;
            half3 rockN = UnpackScaleNormal(SampleAntiTile(_RockBump, xz, _RockScale), _BumpStrength);

            // Subtle worn sandy foot-path tint along compound corridor stored in vColor.g
            half pathShade = lerp(1.0, 0.90, saturate(IN.vColor.g));
            half3 baseAlbedo = lerp(sandCol * pathShade, rockCol, rockMask);

            o.Albedo = saturate(baseAlbedo);
            o.Normal = normalize(lerp(sandN, rockN, rockMask));
            o.Metallic = 0.0;
            half mixedRough = lerp(sandRough * 1.15, rockRough * 1.05, rockMask);
            o.Smoothness = saturate(1.0 - mixedRough) * lerp(0.16, 0.34, rockMask);
            o.Occlusion = lerp(0.65, 1.0, lerp(sandAO, rockAO, rockMask));
            o.Alpha = 1.0;
        }
        ENDCG
    }
    FallBack "Standard"
}
