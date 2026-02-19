using UnityEngine;
using System.Collections.Generic;

[CreateAssetMenu(menuName = "Gesture/GestureDatabase")]
public class GestureDatabase : ScriptableObject {
    public List<GestureClipEntry> gestures;

    private Dictionary<string, AnimationClip> videoIdLookup;

    public void Initialize() {
        videoIdLookup = new Dictionary<string, AnimationClip>();

        foreach (var entry in gestures) {
            // Use video_id as primary lookup key
            if (!string.IsNullOrEmpty(entry.videoId)) {
                videoIdLookup[entry.videoId] = entry.gestureClip;
            }
        }
    }

    /// <summary>
    /// Gets animation clip by video_id (primary method)
    /// </summary>
    public AnimationClip GetClipByVideoId(string videoId) {
        if (videoIdLookup == null) Initialize();
        return videoIdLookup.TryGetValue(videoId, out var clip) ? clip : null;
    }

    /// <summary>
    /// attempts to find video name of gesture clip by treating input as video_id
    /// </summary>
    public string GetGestureClipName(string videoId) {
        if (gestures == null || string.IsNullOrEmpty(videoId)) {
            return null;
        }

        // Find the gesture entry with matching video_id
        GestureClipEntry gestureClip = gestures.Find(entry => entry.videoId == videoId);

        // Return video name if found, otherwise null
        return gestureClip?.videoName;
    }

    /// <summary>
    /// Gets all available video IDs for debugging
    /// </summary>
    public List<string> GetAllVideoIds() {
        if (videoIdLookup == null) Initialize();
        return new List<string>(videoIdLookup.Keys);
    }

    /// <summary>
    /// Gets total count of gesture entries
    /// </summary>
    public int GetGestureCount() {
        return gestures != null ? gestures.Count : 0;
    }
}