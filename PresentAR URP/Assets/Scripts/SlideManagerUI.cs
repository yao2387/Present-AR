using UnityEngine;
using UnityEngine.UI;
using TMPro;

public class SlideManagerUI : MonoBehaviour {
    [Header("UI References")]
    [SerializeField] private Image slideImage;                    // Image component for displaying slides
    [SerializeField] private TextMeshProUGUI gestureRegionCueText; // Text component for gesture cue

    [Header("Visual Settings")]
    [SerializeField] private Color highlightColor = Color.yellow;  // Color for emphasized text
    [SerializeField] private Color normalColor = Color.white;      // Normal text color

    public static SlideManagerUI Instance { get; private set; }

    private void Awake() {
        if (Instance == null) {
            Instance = this;
        } else {
            Debug.LogError("There is more than one SlideManagerUI Instance");
        }
    }

    private void Start() {
        // Subscribe to slide and gesture cue change events
        gestureRegionCueText.gameObject.SetActive(false);
        SlideManager.Instance.OnCurrentSlideChanged += SlideManager_OnCurrentSlideChanged;
        SlideManager.Instance.OnGestureRegionCueChanged += SlideManager_OnGestureRegionCueChanged;
    }

    /// <summary>
    /// Event handler for slide changes - updates the slide image
    /// </summary>
    private void SlideManager_OnCurrentSlideChanged(object sender, System.EventArgs e) {
        UpdateSlideVisual();
    }

    /// <summary>
    /// Event handler for gesture region cue changes - updates the cue text with emphasis
    /// </summary>
    private void SlideManager_OnGestureRegionCueChanged(object sender, System.EventArgs e) {
        UpdateGestureRegionCueVisual();
    }

    /// <summary>
    /// Updates the slide image display
    /// </summary>
    private void UpdateSlideVisual() {
        SlideData slide = SlideManager.Instance.GetCurrentSlide();
        if (slide != null && slide.slideSprite != null && slideImage != null) {
            slideImage.sprite = slide.slideSprite;
        }
    }

    /// <summary>
    /// Updates the gesture region cue text with visual emphasis
    /// Highlights the cue text to draw attention to gesture-emphasized content
    /// </summary>
    private void UpdateGestureRegionCueVisual() {
        if (gestureRegionCueText == null) return;

        string gestureRegionCue = SlideManager.Instance.GetCurrentGestureRegionCue();

        if (string.IsNullOrEmpty(gestureRegionCue)) {
            // Clear the text when no gesture cue is active
            gestureRegionCueText.text = "";
            gestureRegionCueText.gameObject.SetActive(false);
        } else {
            // Display the gesture cue with highlighting
            string colorHex = ColorUtility.ToHtmlStringRGBA(highlightColor);
            gestureRegionCueText.text = $"<color=#{colorHex}><b>{gestureRegionCue}</b></color>";
            gestureRegionCueText.gameObject.SetActive(true);

            Debug.Log($"[SlideManagerUI] Updated gesture cue display: '{gestureRegionCue}'");
        }
    }

    /// <summary>
    /// Manually update both slide and gesture cue visuals
    /// Useful for initialization or forced refresh
    /// </summary>
    public void RefreshAllVisuals() {
        UpdateSlideVisual();
        UpdateGestureRegionCueVisual();
    }
}