using UnityEngine;

public class GesturePlayer : MonoBehaviour {
    public GestureDatabase gestureDatabase;
    public SocketConnection socketConnection;
    public Animator animator;

    [SerializeField] private AnimationClip placeholderClip;
    private AnimatorOverrideController overrideController;
    private string baseStateName = "PlayGesture";

    private void Awake() {
        overrideController = new AnimatorOverrideController(animator.runtimeAnimatorController);
        animator.runtimeAnimatorController = overrideController;
    }

    public void PlayGestureByVideoId(string videoId) {

        AnimationClip clipToPlay = gestureDatabase.GetClipByVideoId(videoId);
        
     //   string videoName = gestureDatabase.GetGestureClipName(videoId);
     //   Debug.Log($"Animation name: { videoName }");
        
        if (clipToPlay == null) {
            Debug.LogWarning($"Gesture clip not found for video_id: {videoId}");
            return;
        }

        overrideController[placeholderClip.name] = clipToPlay;

        animator.Play(baseStateName, 0, 0f);
        Debug.Log($"[GesturePlayer] Playing video_id: {videoId}");
    }


}