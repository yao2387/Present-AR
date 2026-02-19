using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

public class SlideDataLoader : MonoBehaviour {
    [SerializeField] private string slideFolderName = "slides";

    private void Start() {
        LoadSlideImages();
    }

    private void LoadSlideImages() {
        string folderPath = Path.Combine(Application.streamingAssetsPath, slideFolderName);

        if (!Directory.Exists(folderPath)) {
            Debug.LogError($"Slide folder not found at path: {folderPath}");
            return;
        }

        string[] imageFiles = Directory.GetFiles(folderPath, "*.jpg");
        System.Array.Sort(imageFiles, (x, y) => {
            string nameX = Path.GetFileNameWithoutExtension(x);
            string nameY = Path.GetFileNameWithoutExtension(y);
            return int.Parse(nameX).CompareTo(int.Parse(nameY));
        });

        List<SlideData> slides = new List<SlideData>();

        foreach (string imagePath in imageFiles) {
            SlideData slide = new SlideData();
            slide.imagePath = imagePath;

            // Load slide Sprite
            byte[] imageData = File.ReadAllBytes(imagePath);
            Texture2D texture = new Texture2D(2, 2);
            texture.LoadImage(imageData);
            slide.slideSprite = Sprite.Create(texture, new Rect(0, 0, texture.width, texture.height), new Vector2(0.5f, 0.5f));

            slides.Add(slide);
        }

        SlideManager.Instance.SetSlides(slides);
        Debug.Log($"Loaded {slides.Count} slide images");
    }
}