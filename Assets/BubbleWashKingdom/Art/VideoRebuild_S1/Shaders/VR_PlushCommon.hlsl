#ifndef BWK_VR_PLUSH_COMMON_INCLUDED
#define BWK_VR_PLUSH_COMMON_INCLUDED
// it471 (dev:mg1p-shaders, 2026-12-05): shared SOFT PLUSH lighting for BWK/VRPlush (MG1P body: body + arms + feet + tail) and
// BWK/VRPlushCard (MG1P fringe cards + pom), so a card lying on the body receives exactly the body's light.
// Why: the MG1 body (URP Lit + a baked combed-groom normal map) rendered every hard groom dash as a bright / dark fleck under the scene's
// strong point lights. Here there is NO groom normal map, NO specular highlight and NO screen-space AO; the light is soft by construction:
//   received = (sum over lights of colour x wrap(N.L) x attenuation [main light shadow softened by shadowStrength]) x lightGain
//              + SH ambient x ambientGain, then x (1 - underDark x how much the normal faces world down)
//   colour   = albedo x received + albedo x fill (soft self light: never a black side)
//              + velvet sheen = sheenColor x sheenStrength x (1 - N.V)^sheenPower x luminance(received) (never glows in shadow)
// Wrap diffuse per light = max(0, (N.L + w) / (1 + w)). Main light with its shadows + every per-pixel additional light (URP Forward,
// the project renderers use m_RenderingMode 0; additional-light shadows are off in both RP assets). Fog is applied by the caller.
// The material values arrive in a VRPlushLight struct that each shader fills from its own UnityPerMaterial CBUFFER (SRP Batcher).

#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

struct VRPlushLight
{
    half wrap;
    half fill;
    half ambientGain;
    half lightGain;
    half shadowStrength;
    half underDark;
    half3 sheenColor;
    half sheenStrength;
    half sheenPower;
};

// wrap diffuse: max(0, (N.L + w) / (1 + w))
half VRPlush_Wrap(half3 n, half3 l, half w)
{
    return max(half(0.0), (dot(n, l) + w) / (half(1.0) + w));
}

half VRPlush_Luma(half3 c)
{
    return dot(c, half3(0.2126, 0.7152, 0.0722));
}

// exact sRGB -> linear (vertex colours exported from Blender as sRGB)
half3 VRPlush_SRGBToLinear(half3 c)
{
    c = max(c, half3(0.0, 0.0, 0.0));
    half3 lo = c / half(12.92);
    half3 hi = pow((c + half(0.055)) / half(1.055), half3(2.4, 2.4, 2.4));
    return lerp(hi, lo, step(c, half3(0.04045, 0.04045, 0.04045)));
}

// Light received by a surface with normal n (linear HDR colour, before the albedo): direct wrap light x lightGain + SH ambient x
// ambientGain, then the underside darkening.
half3 VRPlush_ReceivedLight(float3 positionWS, half3 n, VRPlushLight p)
{
#if defined(_MAIN_LIGHT_SHADOWS) || defined(_MAIN_LIGHT_SHADOWS_CASCADE)
    float4 shadowCoord = TransformWorldToShadowCoord(positionWS);
#else
    float4 shadowCoord = float4(0.0, 0.0, 0.0, 0.0);
#endif
    Light mainLight = GetMainLight(shadowCoord);
    half shadow = lerp(half(1.0), mainLight.shadowAttenuation, p.shadowStrength);
    half3 direct = mainLight.color * (VRPlush_Wrap(n, mainLight.direction, p.wrap) * half(mainLight.distanceAttenuation) * shadow);
#if defined(_ADDITIONAL_LIGHTS)
    uint lightCount = (uint)GetAdditionalLightsCount();
    for (uint li = 0u; li < lightCount; ++li)
    {
        Light addLight = GetAdditionalLight(li, positionWS);
        direct += addLight.color * (VRPlush_Wrap(n, addLight.direction, p.wrap) * half(addLight.distanceAttenuation));
    }
#endif
    half3 ambient = SampleSH(n);
    half under = half(1.0) - p.underDark * saturate(-n.y);
    return (direct * p.lightGain + ambient * p.ambientGain) * under;
}

// Final plush colour (linear, before fog). n and v must be normalized; v points from the surface to the camera.
half3 VRPlush_Shade(float3 positionWS, half3 n, half3 v, half3 albedo, VRPlushLight p)
{
    half3 received = VRPlush_ReceivedLight(positionWS, n, p);
    half ndv = saturate(dot(n, v));
    half rim = pow(max(half(1.0) - ndv, half(0.0001)), p.sheenPower);
    half3 sheen = p.sheenColor * (p.sheenStrength * rim * VRPlush_Luma(received));
    return albedo * received + albedo * p.fill + sheen;
}

#endif
