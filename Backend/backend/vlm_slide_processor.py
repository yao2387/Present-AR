# File: analyze_structured.py
import os
import base64
import json
from openai import OpenAI
from dotenv import load_dotenv


load_dotenv()

# --- Configuration ---
SLIDES_DIR = "slides"
OUTPUT_FILE = "presentation_memory.json"
MODEL = "gpt-5" #"gpt-4o"

def image_to_base64(image_path: str) -> str:
    """Converts an image file to a base64 encoded string."""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def analyze_presentation_in_batch(image_paths: list[str]):
    client = OpenAI()

    vlm_prompt_batch = (
        "You are an expert AI assistant specialized in presentation slide interpretation. "
        "For each slide image, analyze it carefully and describe its key points and meaning. "
        "Make sure your interpretation captures the purpose and intent, not just a literal description. "

        "Your response must be a valid JSON object with the following structure:\n\n"
        "{\n"
        '  "slides": [\n'
        "    {\n"
        '      "slide_number": <int>,\n'
        '      "core_idea": "<one-sentence main idea>",\n'
        '      "key_points": ["<point1>", "<point2>", ...],\n'
        '      "meaning": "<short explanation of the slide’s purpose/intent>"\n'
        "    },\n"
        "    ...\n"
        "  ],\n"
        '  "overall_summary": "<a concise but comprehensive summary of the entire presentation, integrating the major themes and overall message>"\n'
        "}\n\n"
        "Ensure the JSON is well-formed and does not include any extra commentary outside the JSON block."
    )

    message_content = [{"type": "text", "text": vlm_prompt_batch}]
    for image_path in image_paths:
        base64_image = image_to_base64(image_path)
        message_content.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"},
        })

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": message_content}],
            # max_tokens=4096,
            max_completion_tokens = 4096,
            response_format={"type": "json_object"}
        )

        response_content = response.choices[0].message.content
        full_data = json.loads(response_content)

        # Return the full structure (slides + overall_summary)
        return full_data

    except Exception as e:
        print(f"An error occurred during the batch analysis API call: {e}")
        return None

def main():
    """
    Main function: processes all slide images in a directory and saves the
    consolidated analysis to a single JSON file.
    """
    if not os.path.exists(SLIDES_DIR):
        print(f"Error: Directory '{SLIDES_DIR}' not found.")
        return

    image_files = sorted([f for f in os.listdir(SLIDES_DIR) if f.lower().endswith(('.png', '.jpg', 'jpeg'))])

    if not image_files:
        print(f"No image files found in '{SLIDES_DIR}'.")
        return

    image_paths = [os.path.join(SLIDES_DIR, f) for f in image_files]

    ## TODO: if a slide has note bullets in the slide note, the note bullets should be saved as keypoints of the slide
    presentation_data = analyze_presentation_in_batch(image_paths)

    if presentation_data:
        with open(OUTPUT_FILE, "w", encoding='utf-8') as f:
            json.dump(presentation_data, f, indent=2, ensure_ascii=False)
        print(f"\nSuccessfully analyzed {len(presentation_data['slides'])} slides "
            f"and saved to {OUTPUT_FILE} with overall summary included.")
    else:
        print("\nAnalysis failed. The output file was not created.")

if __name__ == "__main__":
    main()



    ## Old Prompt
    # This prompt instructs the model on how to handle the batch
    # of images and return a structured JSON array.
    # vlm_prompt_batch = (
    #     "You are an expert AI assistant for a real-time coaching system. Your goal is to analyze an entire presentation, "
    #     "which is provided as an ordered sequence of slide images. Your output MUST be a single, valid JSON object.\n\n"
    #     "This JSON object must have a single top-level key: `slides`.\n"
    #     "The value of `slides` must be an array of JSON objects. Each object in this array represents the analysis of one slide, "
    #     "and their order in the array MUST correspond to the order of the images I provide.\n\n"
    #     "Each individual slide object inside the `slides` array must follow this structure:\n"
    #     "- `title` (string): The slide's main title. If none is visible, create a concise, descriptive title from the content.\n"
    #     "- `coreIdea` (string): A summary of the slide's central message. Crucially, you must connect this idea to the broader theme of the entire presentation that you are seeing.\n"
    #     "- `content` (array of objects): Represents the main content blocks.\n\n"
    #     "Each object in the `content` array must have:\n"
    #     "- `type` (string): Classify the content as 'list', 'paragraph', or 'visual_description'.\n"
    #     "- `title` (string, optional): The subtitle for the content block (e.g., 'Key Features:').\n"
    #     "- `items` (array of strings): The text points or descriptions. For visuals, interpret how each element supports the `coreIdea`.\n\n"
    #     "Please analyze all the slide images provided and generate the final JSON object with the `slides` key."
    # )




# # File: analyze_simple.py

# import os
# import base64
# import json
# import asyncio
# from openai import AsyncOpenAI
# from dotenv import load_dotenv
# from tqdm.asyncio import tqdm

# # Load environment variables from a .env file (e.g., OPENAI_API_KEY).
# load_dotenv()

# # --- Configuration ---
# SLIDES_DIR = "slides"
# OUTPUT_FILE = "presentation_simple_text.json"
# MODEL = "gpt-4o"

# def image_to_base64(image_path: str) -> str:
#     """Converts an image file to a base64 encoded string."""
#     with open(image_path, "rb") as image_file:
#         return base64.b64encode(image_file.read()).decode('utf-8')

# async def analyze_slide_for_text(client: AsyncOpenAI, image_path: str, slide_number: int):
#     """
#     Analyzes slides using one prompt to get a plain-text description.
#     """
#     base64_image = image_to_base64(image_path)

#     # This simple prompt will result in a natural language text response.
#     simple_prompt = (
#     "You are an expert AI assistant specialized in presentation slide interpretation. "
#     "You will be given multiple slide images from a single presentation. "
#     "For each slide, interpret the information by describing its key points and main ideas"    )
    
#     try:
#         response = await client.chat.completions.create(
#             model=MODEL,
#             messages=[{
#                 "role": "user",
#                 "content": [
#                     {"type": "text", "text": simple_prompt},
#                     {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}},
#                 ],
#             }],
#             max_tokens=1000,
#         )
#         description = response.choices[0].message.content
#         # Return a simple dictionary with the text description.
#         return {
#             "slideNumber": slide_number,
#             "imageFile": os.path.basename(image_path),
#             "description": description
#         }
#     except Exception as e:
#         print(f"Error analyzing slide {slide_number} ({os.path.basename(image_path)}): {e}")
#         return None

# async def main():
#     """Main function to process all slides and save simple text descriptions."""
#     if not os.path.exists(SLIDES_DIR):
#         print(f"Error: Directory '{SLIDES_DIR}' not found.")
#         return

#     client = AsyncOpenAI()
#     image_files = sorted([f for f in os.listdir(SLIDES_DIR) if f.lower().endswith(('.png', '.jpg', '.jpeg'))])

#     if not image_files:
#         print(f"No image files found in '{SLIDES_DIR}'.")
#         return

#     tasks = [
#         analyze_slide_for_text(client, os.path.join(SLIDES_DIR, img), i)
#         for i, img in enumerate(image_files, 1)
#     ]
    
#     print("Starting simple text analysis...")
#     results = await tqdm.gather(*tasks, desc="Analyzing Slides")

#     presentation_data = sorted([res for res in results if res is not None], key=lambda x: x['slideNumber'])
    
#     if presentation_data:
#         with open(OUTPUT_FILE, "w", encoding='utf-8') as f:
#             json.dump(presentation_data, f, indent=2, ensure_ascii=False)
#         print(f"\nSuccessfully analyzed {len(presentation_data)} slides and saved to {OUTPUT_FILE}")
#     else:
#         print("\nNo slides were successfully analyzed.")

# if __name__ == "__main__":
#     asyncio.run(main())