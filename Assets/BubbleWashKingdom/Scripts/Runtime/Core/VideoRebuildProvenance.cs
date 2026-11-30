using UnityEngine;

namespace BubbleWash
{
    /// <summary>
    /// Records how a protected visual scene was created (owner old-scene lockout, 2026-11-30): from an EMPTY scene, which gameplay
    /// objects were imported from where, which references were cut, and the hash of the source scene before / after (unchanged).
    /// Lives on an EditorOnly GameObject, so it is stripped from player builds.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class VideoRebuildProvenance : MonoBehaviour
    {
        [TextArea(2, 6)] public string createdFrom = "";
        public string createdAt = "";
        public string builderScript = "";
        public string gameplaySourceScene = "";
        public string gameplaySourceSha256Before = "";
        public string gameplaySourceSha256After = "";
        public string[] importedObjects = new string[0];
        public string[] removedFromImport = new string[0];
        public string[] cutReferences = new string[0];
        [TextArea(2, 14)] public string notes = "";
    }
}
