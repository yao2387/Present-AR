# PresentAR -- Python Backend

This project is an in-situ, real-time LLM-powered presentation coaching system. It analyzes presentation slides, listens to the speaker's voice, predicts what they will say next, and suggests relevant gestures to enhance their delivery. The system is designed to communicate with a front-end application (e.g., Unity) to display gesture cues to the speaker in real time AR context.

---

## Core Features

- **Slide Analysis**: Utilizes a Vision-Language Model (VLM) to analyze a directory of presentation slides (images), extracting key points, core ideas, and an overall summary of the presentation.
- **Real-Time Speech-to-Text (STT)**: Transcribes the speaker's words in real time.
- **Speech Prediction**: Employs an LLM to predict the speaker's next 1–2 sentences based on the presentation context, slide content, and what has already been said.
- **Gesture Suggestion**: Identifies keywords in the predicted speech that would benefit from semantic gestures and matches them to a pre-existing gesture database.
- **Real-time Cueing**: Sends the suggested gesture information (e.g., a video ID, and its context) to a connected client application via a socket server.
- **Manual Control**: Allows for manual slide navigation using keyboard arrow keys.

---

## How It Works

The system operates through a series of interconnected Python scripts:

- **`vlm_slide_processor.py` (Preprocessing)**  
  Processes slide images (`Backend/backend/slides`, jpg format), uses a VLM (GPT-5) to analyze them, and generates `presentation_memory.json`. This file serves as the long-term memory for the coach.

- **`run_backend.py` (Main Application)**  
  - Loads the `presentation_memory.json`  
  - Initializes the real-time STT engine  
  - Sets up a TCP socket server for front-end communication  
  - Starts listening to the microphone  

- **`stt_processor.py`**  
  Processes transcribed text, maintains short-term context, and triggers prediction + gesture identification.

- **`gesture_matcher.py`**  
  Finds the most semantically similar gesture from a pre-defined CSV database (`final_gesture_database_with_video_id.csv`) using FAISS and embeddings.

- **`socket_server.py`**  
  Sends selected gesture info (video_id and cue) to the front-end client for real-time display.

---

## Setup and Installation

### Prerequisites
- Python 3.12+
- OpenAI API Key

### Clone the repository
```bash
git clone <your-repository-url>
cd <your-repository-name>
```

### Create a virtual environment (recommended)
```bash
conda create -n PAR python=3.12.7 -y
conda activate PAR
```

### Install dependencies
```bash
pip install -r Backend/requirements.txt
```

### Set up environment variables
1. Create a file named `.env` in the root directory.  
2. Add your OpenAI API key:
   ```env
   OPENAI_API_KEY="your_openai_api_key_here"
   ```

### Prepare your presentation slides

- **Backend**  
  Create a directory named `slides` in the root of `Backend/backend`.  
  Export your presentation slides as images (`slide_01.jpg`, `slide_02.jpg`, …) and place them in this `slides` directory.

- **Frontend**  
  Create a directory named `slides` in the root of `Present URP/Assets/StreamingAssets`.  
  Export your presentation slides as images (`slide_01.jpg`, `slide_02.jpg`, …) and place them in this `slides` directory.

> **Note:** For now, only **`.jpg`** format slide images are supported in the frontend code.
---

## Usage

### Step 1: Analyze the Slides
Run once after updating slides:
```bash
cd Backend/backend
python vlm_slide_processor.py
```
Generates `presentation_memory.json`.

### Step 2: Run the Real-Time Coach
Start the backend:
```bash
python run_backend.py
```

- Loads memory, starts STT, and listens for connections on **port 25001**.  
- Use arrow keys (↑↓ or ←→) for manual slide navigation.  
- Stop with **Ctrl+C**.

---

## Logging

The system logs detailed information for each prediction cycle.

- **Log File**: Stored in `log/` directory as `prediction_log_<timestamp>.csv`.  
- **Recorded Content** (per row):
  - `timestamp`: Time of prediction  
  - `previous_summary`: Covered content so far  
  - `current_slide_number` / `next_slide_number`  
  - `recent_spoken`: Latest spoken words  
  - `predicted_text`: LLM’s predicted continuation  
  - `gesture_region`: Highlighted phrase chosen for the gesture 
  - `gesture_type`: Iconic / Metaphoric / Deictic  
  - `video_id`: Gesture video match  
  - `cue_context`: Extended speech context around the gesture region
  - `gesture_candidates`:  All possible phrases considered for gestures
  - `process_time`: Time taken for prediction + matching  

This rich dataset helps evaluate performance, trace decisions, and fine-tune parameters.
