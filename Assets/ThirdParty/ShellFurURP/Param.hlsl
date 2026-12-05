#ifndef FUR_SHELL_PARAM_HLSL
#define FUR_SHELL_PARAM_HLSL

// ShellFurURP (MIT, jiaozi158) - BWK port for URP 17.3. Material constants.
// SRP Batcher: every material property lives in UnityPerMaterial (the source only did this for Unity >= 2022.2; this port targets
// Unity 6 only, so the version check is gone). Physical Hair and rim light constants removed with those features.
CBUFFER_START(UnityPerMaterial)
half4 _BaseColor;
half _Smoothness;
half _FurScale;
half _AlphaCutout;
half _NormalScale;
half _ShellAmount;
half _TotalShellStep;

half _Occlusion;
half _FurLengthIntensity;
half _GroomingIntensity;

half _BentType;

half _ConsiderShadow;
half _FurSmoothness;
half _Backlit;
half _Area;
half _MedulaScatter;
half _MedulaAbsorb;
half _Kappa;

half _ShadowExtraBias;

half _Metallic;
half4 _BaseMove;
half4 _WindFreq;
half4 _WindMove;

float4 _BaseMap_ST;
float4 _FurMap_ST;
CBUFFER_END

// Textures and samplers are not stored in the cbuffer.
TEXTURE2D(_FurMap);
SAMPLER(sampler_FurMap);

TEXTURE2D(_NormalMap);
SAMPLER(sampler_NormalMap);

TEXTURE2D(_FurDirMap);
SAMPLER(sampler_FurDirMap);

TEXTURE2D(_FurLengthMap);
SAMPLER(sampler_FurLengthMap);

TEXTURE2D(_AOMap);
SAMPLER(sampler_AOMap);
#endif
