Shader "Hidden/DuskTown/CombatSilhouette"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        [HideInInspector] _RendererColor ("Renderer color", Color) = (1, 1, 1, 1)
        [HideInInspector] _Flip ("Flip", Vector) = (1, 1, 1, 1)
        _HeroMask ("Solid equipment layers", 2D) = "black" {}
        _Ink ("Veil", Color) = (.095, .155, .31, .76)
        _Rim ("Edge", Color) = (.66, .935, 1, .96)
    }
    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "IgnoreProjector"="True" "CanUseSpriteAtlas"="True" }
        Cull Off Lighting Off ZWrite Off
        Blend One OneMinusSrcAlpha

        Pass
        {
            CGPROGRAM
            #pragma target 3.0
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_local __ HERO_MASK_WRITE
            #include "UnitySprites.cginc"

            sampler2D _HeroMask;
            float4 _HeroBox; // World min.xy, inverse side, one logical pixel in UVs.
            float4 _HeroTile;
            fixed4 _Ink, _Rim;

            struct MaskVertex
            {
                float4 position : SV_POSITION;
                float2 uv : TEXCOORD0;
                float2 mask : TEXCOORD1;
                fixed4 color : COLOR;
            };

            MaskVertex vert(appdata_t v)
            {
                MaskVertex o;
                #ifdef HERO_MASK_WRITE
                    float4 local = v.vertex; // Sprite mirrors are in the quad matrix, mesh mirrors in its vertices.
                    o.uv = v.texcoord * _HeroTile.zw + _HeroTile.xy;
                    o.color = 1;
                #else
                    float4 local = UnityFlipSprite(v.vertex.xyz, _Flip);
                    o.uv = v.texcoord;
                    o.color = v.color * _Color * _RendererColor;
                #endif
                o.mask = (mul(unity_ObjectToWorld, local).xy - _HeroBox.xy) * _HeroBox.z;
                #ifdef HERO_MASK_WRITE
                    o.position = float4(o.mask * 2 - 1, .5, 1);
                    #if UNITY_UV_STARTS_AT_TOP
                        o.position.y = -o.position.y;
                    #endif
                #else
                    o.position = UnityObjectToClipPos(local);
                #endif
                return o;
            }

            fixed4 frag(MaskVertex i) : SV_Target
            {
                fixed4 c = SampleSpriteTexture(i.uv) * i.color;
                #ifdef HERO_MASK_WRITE
                    clip(c.a - .35);
                    return 1;
                #else
                    // Inner edge of the union, never a halo around the monster or the blade trail.
                    float2 dx = float2(_HeroBox.w, 0), dy = dx.yx;
                    fixed inside = tex2D(_HeroMask, i.mask).r;
                    fixed core = min(min(tex2D(_HeroMask, i.mask + dx).r, tex2D(_HeroMask, i.mask - dx).r),
                                     min(tex2D(_HeroMask, i.mask + dy).r, tex2D(_HeroMask, i.mask - dy).r));
                    fixed4 veil = lerp(_Rim, _Ink, core);
                    c.rgb = lerp(c.rgb, veil.rgb, inside * veil.a);
                    c.rgb *= c.a; // Keep the actual monster's alpha and normal SpriteRenderer blending.
                    return c;
                #endif
            }
            ENDCG
        }
    }
    Fallback Off
}
