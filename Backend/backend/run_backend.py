import os
import json
import threading
import keyboard
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from openai import OpenAI
from processor.stt_processer import STTProcessor
from processor.presentation_memory import PresentationSlideSet
from socket_server import SocketServer

def embed_text(text):
    return embed_model.encode(text)

def load_memory_from_vlm_output(memory_path="presentation_memory.json"):
    """
    Loads the presentation memory from the JSON file.
    """
    if not os.path.exists(memory_path):
        raise FileNotFoundError(
            f"Memory file '{memory_path}' not found. "
            "Please run `vlm_slide_processor.py` first to analyze your slides."
        )
    
    # Read JSON file
    with open(memory_path, 'r', encoding='utf-8') as f:
        slide_data = json.load(f)
    
    # Initialize PresentationSlideSet with dictionary
    memory = PresentationSlideSet(slide_data)
    
    print(f"Loaded presentation memory from {memory_path}")
    print(f"Total slides: {memory.get_total_slides()}")
    
    return memory

def setup_keyboard_controls(stt_processor):
    """
    Sets up keyboard controls for slide navigation
    """
    def on_up_arrow():
        """Up arrow - previous slide"""
        if stt_processor.current_slide_index > 0:
            stt_processor.current_slide_index -= 1
            print(f"\n[Keyboard] Moved to slide {stt_processor.current_slide_index + 1}")
        else:
            print(f"\n[Keyboard] Already at first slide")
    
    def on_down_arrow():
        """Down arrow - next slide"""
        if stt_processor.current_slide_index < len(stt_processor.memory.slides) - 1:
            stt_processor.current_slide_index += 1
            print(f"\n[Keyboard] Moved to slide {stt_processor.current_slide_index + 1}")
        else:
            print(f"\n[Keyboard] Already at last slide")
    
    def on_left_arrow():
        """Left arrow - previous slide (alternative)"""
        on_up_arrow()
    
    def on_right_arrow():
        """Right arrow - next slide (alternative)"""
        on_down_arrow()
    
    # Register keyboard events
    keyboard.add_hotkey('up', on_up_arrow)
    keyboard.add_hotkey('down', on_down_arrow)
    keyboard.add_hotkey('left', on_left_arrow)
    keyboard.add_hotkey('right', on_right_arrow)
    
    print("\n[Keyboard Controls Enabled]")
    print("  ↑/← : Previous slide")
    print("  ↓/→ : Next slide")
    print("  Ctrl+C : Exit\n")

def main():
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("Missing OpenAI API key. Please check your .env file.")

    global embed_model
    embed_model = SentenceTransformer("all-MiniLM-L6-v2")
    client = OpenAI(api_key=api_key)

    ### Experiment Configuration Center ###
    prediction_horizons = {
        "short_phrase": "precisely the next 5 to 7 words",
        "one_sentence": "the next single complete and conversational sentence",
        "two_sentences": "the next 1 to 2 complete and conversational sentences",
        "three_sentences": "the next 2 to 3 complete and conversational sentences",
        "four_sentences": "the next 2 to 4 complete and conversational sentences"
    }
    
    # <<< CHANGE THIS LINE TO RUN EXPERIMENTS >>>
    chosen_horizon_key = "two_sentences" 
    
    config = {
        "model": "large-v2",
        "realtime_model_type": "tiny.en",
        "language": "en",
        "download_root": None,
        "end_of_sentence_detection_pause": 0.45,
        "unknown_sentence_detection_pause": 0.7,
        "mid_sentence_detection_pause": 2.0,
        "embed_fn": embed_text,
        "openai_client": client,
        "prediction_horizon_instruction": prediction_horizons.get(chosen_horizon_key, "the next 1 to 2 complete sentences"),
        "gesture_db_path": "final_gesture_database_with_video_id.csv"  # Add gesture database path
    }

    try:
        memory = load_memory_from_vlm_output()
    except FileNotFoundError as e:
        print(f"\n--- ERROR ---")
        print(e)
        print("---------------\n")
        return

    # Initialize STT processor
    stt = STTProcessor(config=config, memory=memory)


    # # # Socket server setup for Unity communication
    server = SocketServer()
    stt.set_socket_server(server)
    server.set_on_message(stt.handle_socket_message)
    socket_thread = threading.Thread(target=server.start, daemon=True)
    socket_thread.start()
    
    # Setup keyboard controls
    setup_keyboard_controls(stt)
    
    # Display current slide information
    current_slide = memory.get_slide_by_index(stt.current_slide_index)
    if current_slide:
        print(f"[Initial Slide] Starting with slide {stt.current_slide_index + 1}:")
        print(f"  Core idea: {current_slide.get('core_idea', 'N/A')}")


    # Run STT processor
    try:
        stt.run()
    except KeyboardInterrupt:
        print("\n[System] Application stopped by user.")
    finally:
        # Clean up
        keyboard.unhook_all()
        server.stop()
        print("[System] All components shut down successfully.")

if __name__ == "__main__":
    main()