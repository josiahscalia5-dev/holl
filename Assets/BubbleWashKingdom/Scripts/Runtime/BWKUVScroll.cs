using UnityEngine;

namespace BubbleWash
{
    // Stage 2A (12-09): scrolls a renderer's texture offsets (water ripple normals) so the water flows in Play Mode.
    public class BWKUVScroll : MonoBehaviour
    {
        public Vector2 speed = new Vector2(0f, -0.4f); public string[] props = { "_BumpMap", "_BaseMap" };
        Material m; Vector2 off;
        void Start() { var r = GetComponent<Renderer>(); if (r != null) m = r.material; }
        void Update() { if (m == null) return; off += speed * Time.deltaTime; foreach (var p in props) if (m.HasProperty(p)) m.SetTextureOffset(p, off); }
    }
}
