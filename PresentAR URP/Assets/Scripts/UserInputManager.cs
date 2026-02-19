using System.Collections;
using System.Collections.Generic;
using UnityEngine;

public class UserInputManager : MonoBehaviour
{
    // Keyboard input on the Unity side is disabled; all slide switching is controlled by the Python side via network commands
    // Avoid conflicts with keyboard input from the Python side
    private void Update() {

        
        if (Input.GetKeyDown(KeyCode.RightArrow)) {
            // Advance to the next subpoint/slide

            SlideManager.Instance.NextSlide();
           
        } else if (Input.GetKeyDown(KeyCode.LeftArrow)) {
            // Return to the previous subpoint/slide
            SlideManager.Instance.PreviousSlide();
        

        }

        
         
         
    }

}

