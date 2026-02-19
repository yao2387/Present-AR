using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;

public class SlideManager : MonoBehaviour {
    public event EventHandler OnCurrentSlideChanged;
    public event EventHandler OnGestureRegionCueChanged;  // New event for gesture cue updates

    public static SlideManager Instance { get; private set; }
    private int currentSlideIndex = 0;
    private string currentGestureRegionCue = "";  // Current gesture cue text

    [SerializeField] private List<SlideData> slides;

    private void Awake() {
        if (Instance == null) {
            Instance = this;
        } else {
            Debug.LogError("There is more than one SlideManager instance!");
        }
    }

    public SlideData GetCurrentSlide() => slides[currentSlideIndex];
    public string GetCurrentGestureRegionCue() => currentGestureRegionCue;

    public void NextSlide() {
        if (currentSlideIndex < slides.Count - 1) {
            currentSlideIndex++;
        } else if (currentSlideIndex == slides.Count - 1) {
            currentSlideIndex = 0;
        }

        OnCurrentSlideChanged?.Invoke(this, EventArgs.Empty);
    }

    public void PreviousSlide() {
        if (currentSlideIndex > 0) {
            currentSlideIndex--;
        } else if (currentSlideIndex == 0) {
            currentSlideIndex = slides.Count - 1;
        }

        OnCurrentSlideChanged?.Invoke(this, EventArgs.Empty);
    }

    public int GetCurrentSlideIndex() { return currentSlideIndex; }

    public void SetSlides(List<SlideData> slides) {
        this.slides = slides;
        currentSlideIndex = 0;
        OnCurrentSlideChanged?.Invoke(this, EventArgs.Empty);
    }

    public void SetSlide(int slideIndex) {
        if (slideIndex != currentSlideIndex && slideIndex >= 0 && slideIndex < slides.Count) {
            currentSlideIndex = slideIndex;
            Debug.Log($"[SlideManager] Slide changed to: {slideIndex}");
            OnCurrentSlideChanged?.Invoke(this, EventArgs.Empty);
        }
    }

    /// <summary>
    /// Sets the gesture region cue text that should be emphasized
    /// </summary>
    /// <param name="gestureRegionCue">Keywords or text to be emphasized</param>
    public void SetGestureRegionCue(string gestureRegionCue) {
        if (currentGestureRegionCue != gestureRegionCue) {
            currentGestureRegionCue = gestureRegionCue;
            Debug.Log($"[SlideManager] Gesture region cue changed to: '{gestureRegionCue}'");
            OnGestureRegionCueChanged?.Invoke(this, EventArgs.Empty);
        }
    }

    /// <summary>
    /// Clears the current gesture region cue
    /// </summary>
    public void ClearGestureRegionCue() {
        SetGestureRegionCue("");
    }
}