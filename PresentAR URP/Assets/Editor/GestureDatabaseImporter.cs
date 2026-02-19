using UnityEngine;
using UnityEditor;
using System.Collections.Generic;
using System.IO;

/// <summary>
/// Unity Editor tool for automatically importing gesture data from CSV file
/// Generates GestureDatabase asset by parsing CSV and matching animation clips
/// </summary>
public class GestureDatabaseImporter : EditorWindow {
    [MenuItem("Tools/Gesture/Import Gesture Database")]
    public static void ShowWindow() {
        GetWindow<GestureDatabaseImporter>("Gesture Database Importer");
    }

    private string csvFileName = "final_gesture_database_with_video_id.csv";
    private string animationFolderPath = "Assets/Animations/Gestures"; // Animation clips folder path
    private GestureDatabase targetDatabase;

    /// <summary>
    /// Renders the editor window GUI
    /// </summary>
    private void OnGUI() {
        GUILayout.Label("Gesture Database Auto Import", EditorStyles.boldLabel);
        GUILayout.Space(10);

        // CSV filename input field
        csvFileName = EditorGUILayout.TextField("CSV File Name:", csvFileName);

        // Animation folder path input field
        animationFolderPath = EditorGUILayout.TextField("Animation Folder Path:", animationFolderPath);

        // Target database object field
        targetDatabase = (GestureDatabase)EditorGUILayout.ObjectField(
            "Target GestureDatabase:", targetDatabase, typeof(GestureDatabase), false);

        GUILayout.Space(10);

        // Main import button
        if (GUILayout.Button("Auto Import Gesture Data", GUILayout.Height(30))) {
            ImportGestureDatabase();
        }

        GUILayout.Space(10);

        // Create new database button
        if (GUILayout.Button("Create New GestureDatabase", GUILayout.Height(25))) {
            CreateNewGestureDatabase();
        }

        // Usage instructions
        GUILayout.Space(20);
        EditorGUILayout.HelpBox(
            "Usage Instructions:\n" +
            "1. Place CSV file in StreamingAssets folder\n" +
            "2. Ensure FBX files are named by video_name (e.g: Emotion_t0006_23_0_bh_palm_forward_strike.fbx)\n" +
            "3. Each FBX should contain 'recorded_clip' animation (along with Hips, Avatar)\n" +
            "4. Select or create target GestureDatabase\n" +
            "5. Click 'Auto Import Gesture Data'\n\n" +
            "Note: Imports only unique video_name entries (~343 from 784 total rows)\n" +
            "Extracts 'recorded_clip' from each FBX file",
            MessageType.Info);
    }

    /// <summary>
    /// Main import process - reads CSV file and generates unique GestureDatabase entries
    /// Creates entries based on unique video_name (343 unique entries from 784 total rows)
    /// </summary>
    private void ImportGestureDatabase() {
        // Validation checks
        if (targetDatabase == null) {
            EditorUtility.DisplayDialog("Error", "Please select or create a GestureDatabase first", "OK");
            return;
        }

        string csvPath = Path.Combine(Application.streamingAssetsPath, csvFileName);
        if (!File.Exists(csvPath)) {
            EditorUtility.DisplayDialog("Error", $"CSV file not found: {csvPath}", "OK");
            return;
        }

        try {
            // Read and parse CSV file
            string csvContent = File.ReadAllText(csvPath);
            string[] lines = csvContent.Split('\n');

            // Dictionary to track unique video names and their corresponding video IDs
            Dictionary<string, string> uniqueVideoEntries = new Dictionary<string, string>();
            Dictionary<string, AnimationClip> loadedClips = LoadAnimationClips();

            // Process each line to collect unique video_name entries (skip header row)
            for (int i = 1; i < lines.Length; i++) {
                if (string.IsNullOrWhiteSpace(lines[i])) continue;

                string[] columns = ParseCSVLine(lines[i]);
                if (columns.Length >= 5) {
                    string videoId = columns[3].Trim();            // video_id
                    string videoName = columns[4].Trim();          // video_name

                    // Only add if this video_name hasn't been seen before
                    if (!uniqueVideoEntries.ContainsKey(videoName)) {
                        uniqueVideoEntries[videoName] = videoId;
                    }
                }
            }

            Debug.Log($"Found {uniqueVideoEntries.Count} unique video names from {lines.Length - 1} total entries");

            // Create gesture entries for each unique video
            List<GestureClipEntry> newEntries = new List<GestureClipEntry>();
            foreach (var kvp in uniqueVideoEntries) {
                string videoName = kvp.Key;
                string videoId = kvp.Value;

                // Try to find matching animation clip
                AnimationClip clip = FindAnimationClip(loadedClips, videoName, videoId);

                // Create new gesture entry using simplified structure
                GestureClipEntry entry = new GestureClipEntry {
                    videoId = videoId,           // Primary identifier
                    gestureClip = clip,          // Animation clip reference
                    videoName = videoName        // Optional info for reference
                };

                newEntries.Add(entry);
            }

            // Sort entries by video_id (v001, v002, v003, etc.)
            newEntries.Sort((a, b) => {
                // Extract numeric part from video_id (e.g., "v039" -> 39)
                int numA = ExtractVideoIdNumber(a.videoId);
                int numB = ExtractVideoIdNumber(b.videoId);
                return numA.CompareTo(numB);
            });

            Debug.Log($"Sorted {newEntries.Count} entries by video_id");

            // Update target database with sorted unique entries
            targetDatabase.gestures = newEntries;
            EditorUtility.SetDirty(targetDatabase);
            AssetDatabase.SaveAssets();

            // Display import results
            int foundClips = newEntries.FindAll(e => e.gestureClip != null).Count;
            EditorUtility.DisplayDialog("Import Complete",
                $"Successfully imported {newEntries.Count} unique gesture entries\n" +
                $"Animation clips found: {foundClips}\n" +
                $"Animation clips missing: {newEntries.Count - foundClips}", "OK");
        } catch (System.Exception e) {
            EditorUtility.DisplayDialog("Import Failed", $"Error during import process:\n{e.Message}", "OK");
        }
    }

    /// <summary>
    /// Loads all AnimationClip assets from FBX files in the specified animation folder
    /// Specifically looks for "recorded_clip" within each FBX file
    /// Creates a dictionary for fast lookup by FBX file name
    /// </summary>
    /// <returns>Dictionary mapping FBX file names to their "recorded_clip" AnimationClip objects</returns>
    private Dictionary<string, AnimationClip> LoadAnimationClips() {
        Dictionary<string, AnimationClip> clips = new Dictionary<string, AnimationClip>();

        if (!Directory.Exists(animationFolderPath)) {
            Debug.LogWarning($"Animation folder does not exist: {animationFolderPath}");
            return clips;
        }

        // Find all FBX files in the specified folder
        string[] fbxGuids = AssetDatabase.FindAssets("t:GameObject", new[] { animationFolderPath });

        foreach (string guid in fbxGuids) {
            string fbxPath = AssetDatabase.GUIDToAssetPath(guid);

            // Only process FBX files
            if (!fbxPath.ToLower().EndsWith(".fbx"))
                continue;

            // Get all sub-assets in the FBX file
            Object[] subAssets = AssetDatabase.LoadAllAssetsAtPath(fbxPath);

            string fbxFileName = System.IO.Path.GetFileNameWithoutExtension(fbxPath);
            AnimationClip recordedClip = null;

            // Look for the "recorded_clip" specifically
            foreach (Object asset in subAssets) {
                if (asset is AnimationClip clip && clip.name == "recorded_clip") {
                    recordedClip = clip;
                    break;
                }
            }

            if (recordedClip != null) {
                clips[fbxFileName] = recordedClip;
                Debug.Log($"Found recorded_clip in FBX: {fbxFileName}");
            } else {
                Debug.LogWarning($"No 'recorded_clip' found in FBX: {fbxFileName}");

                // Optional: List all available clips for debugging
                var availableClips = new List<string>();
                foreach (Object asset in subAssets) {
                    if (asset is AnimationClip clip)
                        availableClips.Add(clip.name);
                }
                if (availableClips.Count > 0) {
                    Debug.Log($"Available clips in {fbxFileName}: {string.Join(", ", availableClips)}");
                }
            }
        }

        Debug.Log($"Loaded {clips.Count} recorded_clip animations from FBX files");
        return clips;
    }

    /// <summary>
    /// Attempts to find matching AnimationClip for given video data
    /// Searches for FBX files by video_name and extracts the "recorded_clip"
    /// </summary>
    /// <param name="loadedClips">Dictionary of available FBX files with their recorded_clip</param>
    /// <param name="videoName">Video name from CSV (primary matching key)</param>
    /// <param name="videoId">Video ID from CSV (secondary matching key)</param>
    /// <returns>Matching "recorded_clip" AnimationClip or null if not found</returns>
    private AnimationClip FindAnimationClip(Dictionary<string, AnimationClip> loadedClips, string videoName, string videoId) {
        // Priority 1: Exact match by video_name (FBX file name)
        if (loadedClips.ContainsKey(videoName)) {
            return loadedClips[videoName];
        }

        // Priority 2: Exact match by video_id (FBX file name)
        if (loadedClips.ContainsKey(videoId)) {
            return loadedClips[videoId];
        }

        // Priority 3: Fuzzy matching (substring search in FBX file names)
        foreach (var kvp in loadedClips) {
            if (kvp.Key.Contains(videoName) || kvp.Key.Contains(videoId) ||
                videoName.Contains(kvp.Key) || videoId.Contains(kvp.Key)) {
                return kvp.Value;
            }
        }

        // Debug: Log what we're looking for vs what's available
        Debug.LogWarning($"No match found for videoName: '{videoName}', videoId: '{videoId}'");

        // No match found
        return null;
    }

    /// <summary>
    /// Parses a single CSV line handling quoted fields and comma separators
    /// Properly handles commas within quoted text fields
    /// </summary>
    /// <param name="line">Raw CSV line string</param>
    /// <returns>Array of parsed field values</returns>
    private string[] ParseCSVLine(string line) {
        List<string> result = new List<string>();
        bool inQuotes = false;
        string currentField = "";

        for (int i = 0; i < line.Length; i++) {
            char c = line[i];

            if (c == '"') {
                // Toggle quote state
                inQuotes = !inQuotes;
            } else if (c == ',' && !inQuotes) {
                // Field separator (only when not inside quotes)
                result.Add(currentField);
                currentField = "";
            } else {
                // Regular character - add to current field
                currentField += c;
            }
        }

        // Add the last field
        result.Add(currentField);
        return result.ToArray();
    }

    /// <summary>
    /// Extracts numeric part from video_id for sorting purposes
    /// Examples: "v039" -> 39, "v274" -> 274, "v001" -> 1
    /// </summary>
    /// <param name="videoId">Video ID string (e.g., "v039")</param>
    /// <returns>Numeric part as integer, or 0 if parsing fails</returns>
    private int ExtractVideoIdNumber(string videoId) {
        if (string.IsNullOrEmpty(videoId))
            return 0;

        // Remove 'v' prefix and parse the number
        string numberPart = videoId.StartsWith("v") ? videoId.Substring(1) : videoId;

        if (int.TryParse(numberPart, out int number)) {
            return number;
        }

        return 0; // Default if parsing fails
    }

    /// <summary>
    /// Creates a new GestureDatabase ScriptableObject asset
    /// Opens file save dialog for user to choose location
    /// </summary>
    private void CreateNewGestureDatabase() {
        string path = EditorUtility.SaveFilePanelInProject(
            "Create New Gesture Database",
            "NewGestureDatabase",
            "asset",
            "Choose save location");

        if (!string.IsNullOrEmpty(path)) {
            // Create and save new GestureDatabase asset
            GestureDatabase newDatabase = CreateInstance<GestureDatabase>();
            AssetDatabase.CreateAsset(newDatabase, path);
            AssetDatabase.SaveAssets();

            // Set as target for import
            targetDatabase = newDatabase;
            EditorUtility.DisplayDialog("Creation Successful", $"New GestureDatabase created at:\n{path}", "OK");
        }
    }
}