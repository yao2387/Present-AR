# utils.py
from typing import List, Dict, Any
import json

def preprocess_text(text):
    # Remove leading whitespaces
    text = text.lstrip()
    
    #  Remove starting ellipses if present
    if text.startswith("..."):
        text = text[3:]
    
    # Remove any leading whitespaces again after ellipses removal
    text = text.lstrip()

    # Uppercase the first letter
    if text:
        text = text[0].upper() + text[1:]
    return text


def build_sentence_prediction_prompt(
    previous_summary: str,
    current_slide: Dict[str, Any],
    # next_slide: Dict[str, Any],
    recent_spoken: str,
    presentation_summary: str,
    prediction_horizon_instruction: str
) -> List[Dict[str, str]]:
    """
    Returns messages for predicting the speaker's next words/sentences.
    Plug directly into chat-completions style APIs.
    
    Args:
        previous_summary: Summary of previously covered content
        current_slide: JSON object containing current slide information
        # next_slide: JSON object containing next slide information
        recent_spoken: Speaker's most recent spoken words
        presentation_summary: Summary of the entire presentation
        prediction_horizon_instruction: Instructions for prediction horizon
    """
    system_prompt = (
        "You are an AI Presentation Coach. "
        "Your role is to help predict what a live speaker will say next during a presentation. "
        "Always stay faithful to the given context and predict natural, coherent continuation. "
        "You must respond in valid JSON format with a 'predicted_text' field containing your prediction."
    )
    
    # Format slide information for better readability
    current_slide_text = json.dumps(current_slide, indent=2, ensure_ascii=False)
    # next_slide_text = json.dumps(next_slide, indent=2, ensure_ascii=False)
    
    user_prompt = (
        "Context provided:\n"
        f"- Summary of previously covered content: {previous_summary}\n"
        f"- Current slide information:\n{current_slide_text}\n"
        # f"- Next slide information:\n{next_slide_text}\n"
        f"- Speaker's most recent spoken words: {recent_spoken}\n"
        f"- Summary of the entire presentation: {presentation_summary}\n\n"
        f"Task: Based on this context, predict {prediction_horizon_instruction} "
        "the speaker is likely to say next. "
        "Please provide your response as a JSON object in the following format: "
        "{\"predicted_text\": \"your prediction here\"}"
    )
    
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]


def build_gesture_keywords_prompt(
    predicted_speech: str,
    current_slide: Dict[str, Any],
    presentation_summary: str,
    speaker_style_notes: str = ""
) -> List[Dict[str, str]]:
    """
    Build prompts for identifying semantic gesture keywords from predicted speech.

    Args:
        predicted_speech (str): The predicted speech content from the first LLM.
        current_slide (Dict): Information about the current slide.
        presentation_summary (str): Broader context of the presentation.
        speaker_style_notes (str): Optional notes about speaker's gesture style preferences.

    Returns:
        List[Dict[str, str]]: Messages for the LLM API.
    """

    system_prompt = (
        "You are an AI Gesture Analysis Expert specializing in semantic gestures for presentations. "
        "Your role is to identify optimal words or phrases in predicted speech that would benefit "
        "from semantic gestures to enhance communication effectiveness. "
        "Focus on words that can be visually represented through hand movements.\n\n"
        "Semantic gestures are hand movements that relate directly to the meaning of spoken content. "
        "They can be classified into three main types:\n"
        "• Iconic: Visually represent concrete objects or actions (e.g., shaping hands to outline an object).\n"
        "• Metaphoric: Use spatial or visual metaphors to represent abstract concepts (e.g., cupping hands as if holding an idea).\n"
        "• Deictic: Indicate or point to people, objects, locations, or conceptual entities. "
        "Follow the 5-step analysis internally and silently. Do NOT reveal reasoning steps. "
        "Return ONLY the JSON fields specified. You must respond in valid JSON format."
    )

    # Format slide information for better readability
    current_slide_text = json.dumps(current_slide, indent=2, ensure_ascii=False)

    # Few-shot examples for gesture identification with CoT reasoning
    examples = [
        {
            "input": "What if you could make your sleep more efficient? As a sleep scientist, this is the question that has captivated me for the past 10 years.",
            "analysis": {
                "gesture_region": "as a sleep scientist",
                "gesture_type": "Deictic",
                # "step_by_step_reasoning": "1. Scan for Gesture Candidates: 'make your sleep more efficient', 'as a sleep scientist', 'past 10 years', 'has captivated me'. 2. Evaluate Semantic Weight: 'as a sleep scientist' carries the highest rhetorical weight because it establishes credibility and authority. 3. Consider Gesture Type Suitability: This phrase is self-referential, making it most suitable for a Deictic gesture (e.g., pointing toward oneself). 4. Check Timing & Flow: The phrase occurs mid-sentence with a clear lead-in ('As a sleep…'), allowing preparation and a natural gesture stroke on 'scientist'. 5. Select the Optimal Choice: 'as a sleep scientist' is the best choice because it emphasizes the speaker’s identity and strengthens the audience’s trust in the expertise that follows.",
                "rationale": "This region is suitable for a semantic gesture because the phrase 'as a sleep scientist' establishes the speaker's professional identity, making it a natural point to direct attention to themselves. The deictic gesture here would emphasize the speaker's credibility and authority, reinforcing that their forthcoming insights are grounded in personal expertise.",
                "timing_position": "words 10-13 of 26",
                "cue_context": "As a sleep scientist",
                "candidates": ["make your sleep more efficient", "as a sleep scientist", "past 10 years"]
            }
        },
        # {
        #     "input": "Because while the lightbulb and technology have brought about a world of 24-hour work and productivity, it has come at the cost of our naturally occurring circadian rhythm and our body's need for sleep.",
        #     "analysis": {
        #         "gesture_region": "a world",
        #         "gesture_type": "Iconic",
        #         # "step_by_step_reasoning": "1. Scan for Gesture Candidates: 'lightbulb', 'technology', 'a world', 'circadian rhythm', 'cost'. 2. Evaluate Semantic Weight: 'a world' carries strong impact by framing the global scale of the issue. 3. Consider Gesture Type Suitability: 'a world' is a concrete and visualizable concept, making it ideal for an Iconic gesture (encompassing or spherical motion). 4. Check Timing & Flow: Occurs early in the clause ('have brought about a world…'), giving enough lead-in for gesture preparation. 5. Select the Optimal Choice: 'a world' provides the clearest and most impactful gesture opportunity to emphasize the global scope.",
        #         "rationale": "This region is suitable for a semantic gesture because 'a world' invites a visual depiction of a global or expansive concept, making it natural to illustrate with a shape or encompassing motion. The iconic gesture here would convey the vast, all-encompassing scope of modern 24-hour work culture, helping the audience visualize its global impact.",
        #         "timing_position": "words 9-10 of 35",
        #         "cue_context": "have brought about a world of",
        #         "candidates": [ 'lightbulb', 'technology', 'a world', 'circadian rhythm', 'cost']
        #     }
        # },
        # {
        #     "input": "conducting a global experiment on this rhythm, which is putting our sleep health and ultimately our life quality in jeopardy.",
        #     "analysis": {
        #         "gesture_region": "putting",
        #         "gesture_type": "Metaphoric",
        #         # "step_by_step_reasoning": "1. Scan for Gesture Candidates: 'conducting', 'global experiment', 'putting', 'jeopardy'. 2. Evaluate Semantic Weight: 'putting' is the causal verb that drives the main warning, making it highly impactful. 3. Consider Gesture Type Suitability: 'putting' frames an abstract idea as a physical placement, making it suitable for a Metaphoric gesture (moving something into danger). 4. Check Timing & Flow: Positioned mid-sentence with a clear lead-in ('which is…'), allowing preparation before the verb. 5. Select the Optimal Choice: 'putting' is chosen because it maps the abstract act of harm into a concrete motion, reinforcing causality and consequence.",
        #         "rationale": "This region is suitable for a semantic gesture because 'putting' metaphorically frames the act of causing harm as placing something into a harmful state, inviting a visual representation of transfer or imposition. The metaphoric gesture here would depict the act of placing sleep health and life quality into danger, reinforcing the sense of deliberate and consequential impact.",
        #         "timing_position": "word 9 of 19",
        #         "cue_context": "which is putting our sleep health",
        #         "candidates": ['conducting', 'global experiment', 'putting', 'jeopardy']
        #     }
        # },
    ]

    examples_text = ""
    for i, example in enumerate(examples, 1):
        examples_text += f"\nExample {i}:\n"
        examples_text += f"Input: \"{example['input']}\"\n"
        examples_text += f"Analysis: {json.dumps(example['analysis'], indent=2)}\n"

    user_prompt = (
        "Context:\n"
        f"- Current slide: {current_slide_text}\n"
        f"- Presentation context: {presentation_summary}\n"
        f"- Speaker style notes: {speaker_style_notes}\n\n"
        
        "Task: Analyze the following predicted speech and identify the SINGLE BEST opportunity "
        "for a semantic gesture that would enhance communication effectiveness.\n\n"
        
        f"Predicted speech to analyze:\n\"{predicted_speech}\"\n\n"
        
        "Analysis Process - Follow these steps:\n"
        "1. **Scan for Gesture Candidates**: Identify all words/phrases that could potentially benefit from gestures\n"
        "2. **Evaluate Semantic Weight**: Assess which candidates carry the most important meaning or emotional impact\n"
        "3. **Consider Gesture Type Suitability**: \n"
        "   - Iconic: Look for concrete, visualizable objects/actions/shapes\n"
        "   - Metaphoric: Look for abstract concepts that can be spatially represented\n"
        "   - Deictic: Look for self-references, object references, or spatial directions\n"
        "4. **Check Timing & Flow**: Ensure the selected region allows adequate preparation time (3-5+ words in)\n"
        "5. **Select the Optimal Choice**: Choose the single best opportunity based on impact and feasibility\n\n"
        
        "Reference examples of this analysis process:"
        f"{examples_text}\n\n"
        
        "Requirements:\n"
        "1. Choose ONE gesture region (word or short phrase) that offers the strongest visual enhancement opportunity\n"
        "2. The gesture region should appear at least 3-5 words into the predicted speech to allow preparation time\n"
        "3. Classify as: Iconic (mimics shape/action), Metaphoric (abstract spatial concept), or Deictic (points to self/object/space)\n"
        "4. Provide clear rationale for why this specific region is optimal for the chosen gesture type\n"
        "5. Calculate timing position within the predicted speech (e.g., 'word 5-6 of 18')\n"
        "6. Extract 4-6 words of surrounding context including the gesture region\n\n"
        
        "Please provide your response as a JSON object in the following format:\n"
        "{\n"
        "  \"gesture_region\": \"<selected word or phrase>\",\n"
        "  \"gesture_type\": \"<Iconic|Metaphoric|Deictic>\",\n"
        "  \"rationale\": \"<explanation following the example pattern: why this region is suitable for semantic gesture, what the gesture type would accomplish>\",\n"
        "  \"timing_position\": \"<word position in predicted speech>\",\n"
        "  \"cue_context\": \"<4-6 words including and surrounding the gesture region>\",\n"
       "  \"candidates\": [\"<candidate1>\", \"<candidate2>\", \"...\"] ,\n"
        "}"
    )

    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]