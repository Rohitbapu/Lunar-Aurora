Shader "LunarAurora/GraniteCompoundPBR"
{
    Properties
    {
        _MainTex ("Stone Albedo (RGB)", 2D) = "white" {}
        _BumpMap ("Stone Normal (GL)", 2D) = "bump" {}
        _RoughnessMap ("Stone Roughness (R)", 2D) = "white" {}
        _OcclusionMap ("Stone AO (G)", 2D) = "white" {}
        _TriplanarScale ("Triplanar UV Scale", Float) = 0.42
        _BumpScale ("Normal Strength", Range(0.0, 2.0)) = 0.85
        _RoughnessScale ("Roughness Boost", Range(0.5, 1.5)) = 1.08
        _VertexColorStrength ("Vertex Color Blend", Range(0.0, 1.0)) = 0.88
        _Tint ("Global Warm Granite Tint", Color) = (1.0, 0.96, 0.91, 1.0)
        _HighlightColor ("Highlight Rim Color", Color) = (1.0, 0.78, 0.22, 1.0)
        _HighlightAmount ("Highlight Strength", Range(0.0, 1.0)) = 0.0
    }

    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }
        LOD 250

        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows addshadow vertex:vert
        #pragma target 3.0

        sampler2D _MainTex;
        sampler2D _BumpMap;
        sampler2D _RoughnessMap;
        sampler2D _OcclusionMap;

        float _TriplanarScale;
        float _BumpScale;
        float _RoughnessScale;
        float _VertexColorStrength;
        fixed4 _Tint;
        fixed4 _HighlightColor;
        float _HighlightAmount;

        struct Input
        {
            float3 wPos;
            float3 wNormal;
            fixed4 vColor;
            float3 viewDir;
        };

        void vert(inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            o.wPos = mul(unity_ObjectToWorld, v.vertex).xyz;
            o.wNormal = normalize(UnityObjectToWorldNormal(v.normal));
            o.vColor = v.color;
        }

        half4 SampleTriplanar(sampler2D tex, float3 wp, float3 blendW, float scale)
        {
            half4 cx = tex2D(tex, wp.zy * scale);
            half4 cy = tex2D(tex, wp.xz * scale);
            half4 cz = tex2D(tex, wp.xy * scale);
            return cx * blendW.x + cy * blendW.y + cz * blendW.z;
        }

        void surf(Input IN, inout SurfaceOutputStandard o)
        {
            float3 nAbs = abs(normalize(IN.wNormal));
            nAbs = pow(nAbs, 4.0);
            float nSum = max(0.0001, nAbs.x + nAbs.y + nAbs.z);
            float3 w = nAbs / nSum;

            half3 stoneTex = SampleTriplanar(_MainTex, IN.wPos, w, _TriplanarScale).rgb;
            half rough = SampleTriplanar(_RoughnessMap, IN.wPos, w, _TriplanarScale).r;
            half ao = SampleTriplanar(_OcclusionMap, IN.wPos, w, _TriplanarScale).g;

            // Blend CC0 rock texture with Blender sculptural vertex tones (warm Pallava granite fallback if vcolor missing/white)
            float hasBlack = step(0.01, dot(IN.vColor.rgb, half3(1, 1, 1)));
            float isPureWhite = step(0.96, min(IN.vColor.r, min(IN.vColor.g, IN.vColor.b)));
            float useRaw = hasBlack * (1.0 - isPureWhite);
            half3 vCol = lerp(half3(0.49, 0.365, 0.245), IN.vColor.rgb, useRaw);
            half3 modulatedVCol = lerp(half3(0.55, 0.45, 0.36), vCol, _VertexColorStrength);
            // Lift rock texture slightly around 1.0 before multiplying with dark granite vertex colors
            half3 balancedTex = lerp(half3(1.0, 1.0, 1.0), stoneTex * 1.45, 0.72);

            o.Albedo = saturate(modulatedVCol * balancedTex * _Tint.rgb);

            // Subtle tangent-space normal perturbation from triplanar blended normal map
            half3 nx = UnpackScaleNormal(tex2D(_BumpMap, IN.wPos.zy * _TriplanarScale), _BumpScale);
            half3 ny = UnpackScaleNormal(tex2D(_BumpMap, IN.wPos.xz * _TriplanarScale), _BumpScale);
            half3 nz = UnpackScaleNormal(tex2D(_BumpMap, IN.wPos.xy * _TriplanarScale), _BumpScale);
            o.Normal = normalize(nx * w.x + ny * w.y + nz * w.z);

            o.Metallic = 0.0;
            o.Smoothness = saturate(1.0 - rough * _RoughnessScale) * 0.42;
            o.Occlusion = lerp(0.55, 1.0, ao);
            o.Alpha = 1.0;

            if (_HighlightAmount > 0.001)
            {
                half ndv = saturate(dot(normalize(IN.viewDir), o.Normal));
                half rim = pow(1.0 - ndv, 3.2);
                o.Emission = _HighlightColor.rgb * (_HighlightAmount * 0.42 * rim);
            }
            else
            {
                o.Emission = half3(0, 0, 0);
            }
        }
        ENDCG
    }
    FallBack "Standard"
}
