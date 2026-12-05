#ifndef FUR_SHELL_SHADOW_HLSL
#define FUR_SHELL_SHADOW_HLSL

// ShellFurURP (MIT, jiaozi158) - BWK port for URP 17.3. Shadow caster (main / directional light; "_NO_FUR_SHADOW" = mesh only).
// Port changes: noise sampled at mip 0 with the same UV transform as the other passes (the source used _FurMap_ST here and
// _BaseMap_ST elsewhere; identical with the default scale / offset), per-instance shell range in the instanced geometry shader,
// no LOD-crossfade variant, stereo eye index only with stereo instancing.

#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/SurfaceInput.hlsl"
#include "./Param.hlsl"
#include "./Common.hlsl"

#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

struct Attributes
{
    float4 positionOS : POSITION;
    float3 normalOS : NORMAL;
    float4 tangentOS : TANGENT;
    float2 uv : TEXCOORD0;
    UNITY_VERTEX_INPUT_INSTANCE_ID
};

struct v2g
{
    float4 positionOS : POSITION;
    half3  normalWS : NORMAL;
    float2 uv : TEXCOORD0;
    half3  groomWS : TEXCOORD1;
    half   furLength : TEXCOORD2;
    UNITY_VERTEX_INPUT_INSTANCE_ID
    UNITY_VERTEX_OUTPUT_STEREO
};

struct g2f
{
    float4 positionCS : SV_POSITION;
    float2 uv : TEXCOORD0;
    float  layer : TEXCOORD1;
    UNITY_VERTEX_INPUT_INSTANCE_ID
    UNITY_VERTEX_OUTPUT_STEREO
};

v2g vert(Attributes input)
{
    v2g output = (v2g)0;

    UNITY_SETUP_INSTANCE_ID(input);
    UNITY_TRANSFER_INSTANCE_ID(input, output);
    UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output);

    VertexNormalInputs normalInput = GetVertexNormalInputs(input.normalOS, input.tangentOS);

    // Fur Direction and Length (reusable data for geometry shader)
    half3 groomTS = SafeNormalize(UnpackNormal(SAMPLE_TEXTURE2D_LOD(_FurDirMap, sampler_FurDirMap, input.uv / _BaseMap_ST.xy, 0).xyzw));

    output.groomWS = SafeNormalize(TransformTangentToWorld(
        groomTS,
        half3x3(normalInput.tangentWS, normalInput.bitangentWS, normalInput.normalWS)));

    output.furLength = SAMPLE_TEXTURE2D_LOD(_FurLengthMap, sampler_FurLengthMap, input.uv / _BaseMap_ST.xy, 0).x;

    output.positionOS = input.positionOS;
    output.normalWS = normalInput.normalWS;
    output.uv = input.uv;
    return output;
}

void AppendShellVertex(inout TriangleStream<g2f> stream, v2g input, int index)
{
    g2f output = (g2f)0;

    UNITY_SETUP_INSTANCE_ID(input);
    UNITY_TRANSFER_INSTANCE_ID(input, output);
    UNITY_TRANSFER_VERTEX_OUTPUT_STEREO(input, output);

    VertexPositionInputs vertexInput = GetVertexPositionInputs(input.positionOS.xyz);

    // Low precision should be enough here as we have at most 13 shells.
    half clampedShellAmount = clamp(_ShellAmount, 1, 13);
    half shellStep = _TotalShellStep / clampedShellAmount;

    half layer = (half)index / clampedShellAmount;

    half moveFactor = pow(abs(layer), _BaseMove.w);
    half3 windAngle = _Time.w * _WindFreq.xyz;
    half3 windMove = moveFactor * _WindMove.xyz * sin(windAngle + input.positionOS.xyz * _WindMove.w);
    half3 move = moveFactor * _BaseMove.xyz;

    // Fur Direction
    half bent = _BentType * layer + (1 - _BentType);

    half3 groomWS = lerp(input.normalWS, input.groomWS, _GroomingIntensity * bent);
    half3 shellDir = SafeNormalize(groomWS + move + windMove);

    float3 positionWS = vertexInput.positionWS + shellDir * (shellStep * index * input.furLength * _FurLengthIntensity);

    output.positionCS = GetShadowPositionHClip(positionWS, input.normalWS);
    output.uv = TRANSFORM_TEX(input.uv, _BaseMap);
    output.layer = layer;

    stream.Append(output);
}

// For geometry shader instancing, no clamp on _ShellAmount.
void AppendShellVertexInstancing(inout TriangleStream<g2f> stream, v2g input, int index)
{
    g2f output = (g2f)0;

    UNITY_SETUP_INSTANCE_ID(input);
    UNITY_TRANSFER_INSTANCE_ID(input, output);
    UNITY_TRANSFER_VERTEX_OUTPUT_STEREO(input, output);

    VertexPositionInputs vertexInput = GetVertexPositionInputs(input.positionOS.xyz);

    float shellStep = _TotalShellStep / _ShellAmount;

    float layer = (float)index / _ShellAmount;

    float moveFactor = pow(abs(layer), _BaseMove.w);
    half3 windAngle = _Time.w * _WindFreq.xyz;
    half3 windMove = moveFactor * _WindMove.xyz * sin(windAngle + input.positionOS.xyz * _WindMove.w);
    float3 move = moveFactor * _BaseMove.xyz;

    // Fur Direction
    float bent = _BentType * layer + (1 - _BentType);

    float3 groomWS = lerp(input.normalWS, input.groomWS, _GroomingIntensity * bent);
    float3 shellDir = SafeNormalize(groomWS + move + windMove);

    float3 positionWS = vertexInput.positionWS + shellDir * (shellStep * index * input.furLength * _FurLengthIntensity);

    output.positionCS = GetShadowPositionHClip(positionWS, input.normalWS);
    output.uv = TRANSFORM_TEX(input.uv, _BaseMap);
    output.layer = layer;

    stream.Append(output);
}

// See Lit.hlsl: [instance(3)] x 13 shells, maxvertexcount 39 in every pass.
#if defined(_GEOM_INSTANCING)
[instance(3)]
[maxvertexcount(39)]
void geom(triangle v2g input[3], inout TriangleStream<g2f> stream, uint instanceID : SV_GSInstanceID)
{
#if defined(_NO_FUR_SHADOW)

    if (instanceID == 0)
    {
        [unroll] for (float j = 0; j < 3; ++j)
        {
            AppendShellVertexInstancing(stream, input[j], 0);
        }
        stream.RestartStrip();
    }

#else
    float shellBegin = instanceID * 13.0;
    float shellEnd = min((float)_ShellAmount, shellBegin + 13.0);
    [loop] for (float i = shellBegin; i < shellEnd; ++i)
    {
        [unroll] for (float j = 0; j < 3; ++j)
        {
            AppendShellVertexInstancing(stream, input[j], i);
        }
        stream.RestartStrip();
    }
#endif
}
#else
[maxvertexcount(39)]
void geom(triangle v2g input[3], inout TriangleStream<g2f> stream)
{
#if defined(_NO_FUR_SHADOW)

    [unroll] for (float j = 0; j < 3; ++j)
    {
        AppendShellVertex(stream, input[j], 0);
    }
    stream.RestartStrip();

#else
    [loop] for (float i = 0; i < clamp(_ShellAmount, 1, 13); ++i)
    {
        [unroll] for (float j = 0; j < 3; ++j)
        {
            AppendShellVertex(stream, input[j], i);
        }
        stream.RestartStrip();
    }
#endif
}
#endif

half4 frag(g2f input) : SV_Target
{
    UNITY_SETUP_INSTANCE_ID(input);
#if defined(UNITY_STEREO_INSTANCING_ENABLED)
    // As we use geometry shaders, we manually set the StereoEyeIndex based on current instanceID.
    unity_StereoEyeIndex = UNITY_GET_INSTANCE_ID(input);
#endif

    half4 furColor = SAMPLE_TEXTURE2D_LOD(_FurMap, sampler_FurMap, input.uv / _BaseMap_ST.xy * _FurScale, 0);
    half alpha = furColor.r * (1.0 - input.layer);
    if (input.layer > 0.0 && alpha < _AlphaCutout) discard;

    return 0;
}

#endif
