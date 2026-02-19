import os
import sys
import json
import time
import csv 
from collections import deque
from datetime import datetime
from RealtimeSTT import AudioToTextRecorder

from .utils import preprocess_text, build_sentence_prediction_prompt, build_gesture_keywords_prompt
from .gesture_matcher import GestureMatcher

class STTProcessor:
    def __init__(self, config, memory):
        self.config = config
        self.memory = memory  # Object of PresentationSlideSet 
        self.current_slide_index = 0  # Start with the first slide (0-indexed)

        ### Context management variables ###
        self.short_term_context = deque(maxlen=12)  #For the last ~12 words

        self.summary_of_covered_content = "(The presentation is just beginning.)"
        self.new_sentences_for_summary = []
        self.summary_update_threshold = 5  # Trigger summary update every 10 sentences
        
        self.last_prediction_time = 0
        self.prediction_cooldown = 2  # Cooldown in seconds to prevent spamming API

        self.recorder = None
        self.prev_text = ""
        self.full_sentences = [] # Full sentences of the speech
        
        # Initialize gesture matcher
        gesture_db_path = config.get("gesture_db_path", "./gesture_database/final_gesture_database.csv")
        self.gesture_matcher = GestureMatcher(gesture_db_path, config["openai_client"])
        
        # Socket server for Unity communication
        self.socket_server = None

        # Log the output from llm
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        # Ensure log directory exists
        log_dir = "log"
        os.makedirs(log_dir, exist_ok=True)
        
        self.log_file_path = os.path.join(log_dir, f"prediction_log_{timestamp}.csv")

        self.csv_headers = [
            "timestamp", "previous_summary", "current_slide_number", "next_slide_number",
            "recent_spoken", "presentation_summary", "predicted_text", "gesture_region",
            "gesture_type", "video_id","cue_context", "gesture_candidates","rationale","process_time"
        ]

        try:
            with open(self.log_file_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(self.csv_headers)
            print(f"Created a new log file for this session: {self.log_file_path}")
        except IOError as e:
            print(f"Error creating log file: {e}")
            self.log_file_path = None

        # Specific workaround for torchaudio on Windows if needed
        if os.name == "nt" and (3, 8) <= sys.version_info < (3, 99):
            from torchaudio._extension.utils import _init_dll_path
            _init_dll_path()

    def set_socket_server(self, socket_server):
        """Set the socket server for Unity communication"""
        self.socket_server = socket_server


    def handle_socket_message(self, message_dict):
        pass
        # """Handles slide changes from an external controller."""
        # if message_dict.get("type") == "slide_index":
        #     new_index = message_dict.get("slide_index", 0)
        #     if self.current_slide_index != new_index:
        #         self.current_slide_index = new_index
        #         print(f"[Slide Updated] Now on slide {new_index + 1}")

    def text_detected(self, text):
        """
        Original callback for real-time transcription updates.
        Updates short-term context and triggers the prediction logic.
        """
        # Adjust silence duration based on sentence patterns
        sentence_end_marks = ['.', '!', '?', '。']
        if text.endswith("..."):
            self.recorder.post_speech_silence_duration = self.config.get("mid_sentence_detection_pause", 2.0)
        elif text and text[-1] in sentence_end_marks and self.prev_text and self.prev_text[-1] in sentence_end_marks:
            self.recorder.post_speech_silence_duration = self.config.get("end_of_sentence_detection_pause", 0.45)
        else:
            self.recorder.post_speech_silence_duration = self.config.get("unknown_sentence_detection_pause", 0.7)
        self.prev_text = text

        # Update short-term context with the latest words
        words = text.split()
        for word in words:
            self.short_term_context.append(word)

        # Call the prediction function
        if text:
            self.early_predict_in_text_detected(text)
        

    #     # ONLY FOR DEBUG
    # def early_predict_in_text_detected(self, text):
       
    #     #predicted_text = "one of the biggest limitation of this method is choose an optimal solution "
    #     gesture_region = "the biggest limitation"
    #     video_id = 'v077'
    #     if self.socket_server and gesture_region and video_id:
    #         self.socket_server.send({
    #             "slide_index": self.current_slide_index,
    #             "video_id": video_id,
    #             "gesture_region_cue": gesture_region,
    #         })


    def early_predict_in_text_detected(self, text):
        """
        Core prediction engine with enhanced gesture identification.
        """
        # 1. Throttle predictions to avoid excessive API calls
        current_time = time.time()
        if current_time - self.last_prediction_time < self.prediction_cooldown:
            return
        
        # 2. Gather all context
        current_spoken_context = " ".join(self.short_term_context)
        print(f"\n[Current Spoken Context]: '{current_spoken_context}'...")
        
        if len(current_spoken_context.split()) < 5: # Avoid predicting on too little text
            return
            
        # Validate slide index
        if not (0 <= self.current_slide_index < len(self.memory.slides)):
            print(f"[Error] Invalid slide index: {self.current_slide_index}")
            return
        
        current_slide_json = self.memory.slides[self.current_slide_index]
        
        # # Get next slide or create end-of-presentation slide
        # next_slide_json = None
        # if self.current_slide_index + 1 < len(self.memory.slides):
        #     next_slide_json = self.memory.slides[self.current_slide_index + 1]
        # else:
        #     next_slide_json = {
        #         "slide_number": self.current_slide_index + 2,
        #         "core_idea": "End of presentation",
        #         "key_points": ["Thank you for your attention"],
        #         "meaning": "This is the end of the presentation"
        #     }

        prediction_instruction = self.config.get("prediction_horizon_instruction", "the next 1 to 2 complete sentences")
        presentation_summary = self.memory.get_overall_summary()

        try:
            client = self.config["openai_client"]
            start_time = time.time()
            
            # 3. Build and call sentence prediction prompt
            messages = build_sentence_prediction_prompt(
                previous_summary=self.summary_of_covered_content,
                current_slide=current_slide_json,
                # next_slide=next_slide_json,
                recent_spoken=current_spoken_context,
                presentation_summary=presentation_summary,
                prediction_horizon_instruction=prediction_instruction
            )

            print(f"\n[Predicting Speech] Calling LLM...")
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                temperature=0.6,
                max_tokens =400,
                response_format={"type": "json_object"}

                # model="gpt-5-mini",
                # messages=messages,
                # max_completion_tokens=400,      
                # reasoning_effort="medium",      
                # # verbosity="low",     
                # response_format={"type": "json_object"} 
            )
            
            prediction_data = json.loads(response.choices[0].message.content.strip())
            predicted_text = prediction_data.get("predicted_text", "N/A")
            print(f"[Speech Prediction]: {predicted_text}")

            # 4. Build gesture keywords prompt
            gesture_messages = build_gesture_keywords_prompt(
                predicted_speech=predicted_text,
                current_slide=current_slide_json,
                presentation_summary=presentation_summary,
                speaker_style_notes="A hci postdoc"
            )

            print(f"[Identifying Gesture Keywords] Calling LLM...")
            gesture_response = client.chat.completions.create(
                model="gpt-4o",
                messages=gesture_messages,
                temperature=0.3,
                max_tokens =400,
                response_format={"type": "json_object"}

                # model="gpt-5",
                # messages=gesture_messages,
                # max_completion_tokens=300,      
                # reasoning_effort="medium",      
                # # verbosity="low",     
                # response_format={"type": "json_object"} 
            )

            
            
            gesture_data = json.loads(gesture_response.choices[0].message.content.strip())
            gesture_region = gesture_data.get("gesture_region", "")
            cue_context = gesture_data.get("cue_context", "")
            gesture_type = gesture_data.get("gesture_type", "")
            gesture_candidates = json.dumps(gesture_data.get("candidates", []))  # Store candidates as JSON string
            rationale = gesture_data.get("rationale", "")
            
            print(f"[Gesture Keywords]: {gesture_region} ({gesture_type})")

            # 5. Match gesture to database and get gesture ID
            video_id = None
            if gesture_region:
                video_id = self.gesture_matcher.find_best_gesture(
                    text=predicted_text,
                    query_phrase=gesture_region
                )
                print(f"[Gesture Match]: ID {video_id}")

            process_time = time.time() - start_time

            # 6. Log results
            self._log_prediction_to_csv(
                previous_summary=self.summary_of_covered_content,
                current_slide_number=self.current_slide_index + 1,
                next_slide_number=self.current_slide_index + 2,
                recent_spoken=current_spoken_context,
                presentation_summary=presentation_summary,
                predicted_text=predicted_text,
                gesture_region=gesture_region,
                gesture_type=gesture_type,
                video_id=video_id,
                cue_context = cue_context,
                gesture_candidates=gesture_candidates,
                rationale = rationale,
                process_time=process_time,
               
            )

            # 7. Send to Unity via socket
            if self.socket_server and gesture_region and video_id:
                self.socket_server.send({
                    "slide_index": self.current_slide_index,
                    "video_id": video_id,
                #    "gesture_context_cue": cue_context,
                    "gesture_region_cue": gesture_region
         
            
                    # "cue_context": gesture_data.get("cue_context", "")
                })

            self.last_prediction_time = time.time()

        except Exception as e:
            print(f"[LLM Error] Failed to get prediction: {e}")

    def _log_prediction_to_csv(self, previous_summary, current_slide_number, next_slide_number, 
                              recent_spoken, presentation_summary, predicted_text, 
                              gesture_region, gesture_type, video_id,cue_context,gesture_candidates,rationale, process_time):
        """Save the results to CSV file"""
        if self.log_file_path is None:
            return
            
        try:
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            row = [
                timestamp, previous_summary, current_slide_number, next_slide_number,
                recent_spoken, presentation_summary, predicted_text, gesture_region,
                gesture_type, video_id,cue_context,gesture_candidates, rationale,f"{process_time:.2f}"
            ]
            
            with open(self.log_file_path, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(row)
                
        except IOError as e:
            print(f"Error writing to log file: {e}")

    def process_text(self, text):
        """
        Processes a full segment of transcribed text (e.g., a complete sentence)
        and triggers batched summarization.
        """
        self.recorder.post_speech_silence_duration = self.config.get("unknown_sentence_detection_pause")
        text = preprocess_text(text).rstrip()
        if text.endswith("..."):
            text = text[:-3]
        if not text:
            return
        
        self.full_sentences.append(text)
        self.new_sentences_for_summary.append(text)
        
        # Check if we've reached the threshold to update the summary
        if len(self.new_sentences_for_summary) >= self.summary_update_threshold:
            self._update_summary_with_llm()
        
        self.prev_text = ""
        print(f"[Final Transcript] {text}", flush=True)

    def _update_summary_with_llm(self):
        """
        Calls an LLM to integrate new sentences into the existing summary.
        """
        text_chunk = " ".join(self.new_sentences_for_summary)
        self.new_sentences_for_summary = []

        print(f"\n[Updating Summary] with new chunk: '{text_chunk}'")

        summary_prompt = f"""
        You are an AI assistant that maintains a running summary of a presentation.
        
        Here is the current summary of the presentation so far:
        ---
        {self.summary_of_covered_content}
        ---
        
        The speaker just said the following new things:
        ---
        {text_chunk}
        ---
        
        Your task is to integrate the new information into the current summary.
        The new summary should be concise, in the third person, and capture all key points.
        Do not just append the new text. Create a new, coherent summary.
        
        Provide only the updated summary, and nothing else.
        """
        
        try:
            client = self.config["openai_client"]
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": summary_prompt}],
                temperature=0.5,
                max_tokens=500,
            )
            self.summary_of_covered_content = response.choices[0].message.content.strip()
            print(f"[Summary Updated by LLM] New Summary: '{self.summary_of_covered_content}'")
        except Exception as e:
            print(f"[Summary Error] Failed to update summary with LLM: {e}")

    def run(self):
        recorder_config = {
            'model': self.config.get("model", "large-v2"),
            'language': self.config.get("language", "en"),
            'enable_realtime_transcription': True,               
            'realtime_processing_pause': 0.2,                    
            'on_realtime_transcription_update': self.text_detected,
            'on_realtime_transcription_stabilized': self.text_detected,  
        }

        self.recorder = AudioToTextRecorder(**recorder_config)
        print("STT is running. Speak now (Ctrl+C to stop).")

        try:
            while True:
                self.recorder.text(self.process_text)
        except KeyboardInterrupt:
            print("\n[System] Transcription stopped by user.")
        finally:
            self.recorder.stop()