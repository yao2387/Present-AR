# PresentAR - Unity Frontend

This document outlines the structure, setup, and functionality of the Unity frontend for the In-Situ Real-Time **PresentAR** Coach.  
The frontend is responsible for:

- Displaying presentation slides  
- Receiving commands from the Python backend  
- Playing gesture animations for the user in real time  

---

## Core Features

- **Slide Display**: Dynamically loads and displays presentation slides from a local folder.  
- **Backend Communication**: Connects to the Python backend via a TCP socket to receive real-time commands.  
- **Gesture Animation**: Plays avatar gesture animations based on cues received from the backend.  
- **UI Cues**: Displays textual cues for suggested gestures, highlighting specific words to emphasize.  
- **Manual Control**: Local slide navigation using arrow keys for testing/debugging.  

---

## How It Works

The Unity frontend is built around manager scripts that handle different aspects of the application:

- **`SocketConnection.cs`**  
  Establishes and maintains a TCP socket connection to the Python server.  
  Listens for incoming JSON messages, parses them, and invokes appropriate Unity actions (e.g., slide change, gesture play).  

- **`SlideManager.cs`**  
  Central controller for presentation content.  
  - Holds the list of loaded slides  
  - Tracks current slide index  
  - Manages slide transitions  

- **`SlideDataLoader.cs`**  
  Utility script that:  
  - Locates the `slides` folder in `Assets/StreamingAssets`  
  - Loads `.jpg` images and converts them to Sprites  
  - Passes data to `SlideManager`  

- **`SlideManagerUI.cs`**  
  Handles UI display of slides and gesture cues.  
  - Updates the `Image` component for slides  
  - Displays/highlights `gesture_region_cue` text  

- **`GestureDatabase.cs`**  
  ScriptableObject acting as a dictionary for gesture animations.  
  Maps **`video_id`** (from backend) → **AnimationClip**.  

- **`GesturePlayer.cs`**  
  Receives gesture commands from `SocketConnection`.  
  - Looks up the `AnimationClip` in `GestureDatabase`  
  - Plays it on the avatar’s Animator  

- **`UserInputManager.cs`**  
  Listens for arrow key inputs (manual slide navigation).  
  Mainly for debugging — can be disabled.  

---

## Scene Setup Guide

### Scene Setup: Manager Objects

1. Create an empty parent GameObject named `Managers`.  
2. Under `Managers`, create one empty child GameObject for each script.  
3. Attach the corresponding script to each child object as shown below.  :

#### Example Unity Hierarchy
```text
Managers
├── `SocketConnection` (attach `SocketConnection.cs`)
├── `SlideManager` (attach `SlideManager.cs`)
├── `SlideDataLoader` (attach `SlideDataLoader.cs`)
├── `UserInputManager` (attach `UserInputManager.cs`)
```

### 2. Set up the UI

1. Create a **Canvas** (`GameObject -> UI -> Canvas`).  
2. Inside the Canvas, create an empty GameObject named **SlideDisplay**.  
3. Under **SlideDisplay**, add:
   - **Image** → used to display slides  
   - **TextMeshPro - Text** → used to display gesture cues  
4. Attach `SlideManagerUI.cs` to the **SlideDisplay** object.  
5. In the Inspector for `SlideManagerUI.cs`, assign:
   - The `Image` component → Slide field  
   - The `TextMeshPro - Text` component → Gesture Cue field  


### 3. Configure the Gesture System

1. Create an empty parent GameObject named **Gesture System**.  
2. Under **Gesture System**, create a child GameObject named **GesturePlayer** and attach `GesturePlayer.cs`.  
3. In the Inspector for **GesturePlayer**, assign:  
   - Your avatar’s **Animator**  
   - The **SocketConnection** reference  
   - An **Idle** animation clip  
   - The existing **GestureDatabase** asset or, 


#### Create a new Gesture Database

1. In the Project window:  
   - `Right-click -> Create -> Gesture -> GestureDatabase`  
2. Open the created **GestureDatabase asset**.  
3. Add **GestureClipEntry** items, each with:  
   - A unique `videoId` (string identifier from backend)  
   - The corresponding **AnimationClip**  


### 4. Prepare Your Slides
- Go to `Assets/StreamingAssets` (create if missing)  
- Create a folder: `slides`  
- Export presentation slides as **`.jpg`** files with sequential names:  
  - `1.jpg`, `2.jpg`, `3.jpg`, ...  
- Place them inside `slides` folder.  

---

## Communication Protocol (JSON)
The Unity application expects to receive JSON messages from the Python backend with the following structure:

```json
{
  "slide_index": 2,
  "video_id": "v077",
  "gesture_region_cue": "the biggest limitation"
}
```

- `slide_index` (**int**): The zero-based index of the slide to display. The `SocketConnection` script will call `SlideManager.Instance.SetSlide()` with this value.

- `video_id` (**string**): The identifier for the gesture animation to be played. The `SocketConnection` script will call `GesturePlayer`.`Instance.PlayGestureByVideoId()` with this value.

- `gesture_region_cue` (**string**): The text to be displayed and highlighted on the UI. The `SocketConnection` script will call `SlideManager.Instance.SetGestureRegionCue()` with this value.

When the Unity application starts, it will attempt to connect to the Python backend at `127.0.0.1` on port `25001`. Ensure the Python `run_backend.py` script is running before starting the Unity scene.