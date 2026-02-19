using System.Collections;
using System.Collections.Generic;
using UnityEngine;

[System.Serializable]
public class GestureClipEntry {
    [Header("Primary Identifier")]
    public string videoId;             

    [Header("Animation")]
    public AnimationClip gestureClip;  

    [Header("Optional Info")]
    public string videoName;               
         
}