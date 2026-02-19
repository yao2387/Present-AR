import pandas as pd
import numpy as np
import string
import re
import os
import ollama  
import faiss   


class GestureMatcher:
    def __init__(self, gesture_db_path, openai_client):
        """
        Initialize the gesture matcher with RAG-enhanced approach.
        Uses a FAISS vector database for retrieval and an LLM for selection.
        """
        self.openai_client = openai_client
        # Use same embedding model as old version
        self.embedding_model_name = 'hf.co/CompendiumLabs/bge-base-en-v1.5-gguf'
        
 
        self.rag_prompt = (
            "You are an expert in public speaking. You are given a TEXT and a QUERY phrase within the text that needs to be emphasized."
            " Additionally, you are provided with CANDIDATE emphasis areas" 
            " Your task is to identify the CANDIDATE emphasis phrase that is most similar to the QUERY phrase in the TEXT in terms of emphasis context."
            " Always choose only from the provided list of CANDIDATES."
        )
        
        # Load gesture database and create/load FAISS index
        try:
            self.gesture_db = pd.read_csv(gesture_db_path)
            print(f"[Gesture DB] Loaded {len(self.gesture_db)} gestures from database")
            
            # Create or load the FAISS vector database
            self.vector_db = self._create_or_load_rag_db(gesture_db_path)
            
        except FileNotFoundError:
            print(f"[Error] Gesture database not found at {gesture_db_path}")
            self.gesture_db = pd.DataFrame(columns=['gesture_id', 'sample', 'video_id'])
            self.vector_db = None

    def _get_embedding(self, text):
        """Get embedding for a single text using Ollama - matches old version exactly"""
        try:
            response = ollama.embeddings(model=self.embedding_model_name, prompt=text)
            return response["embedding"]
        except Exception as e:
            print(f"[Ollama Error] Could not get embedding for '{text}': {e}")
            return None

    def cosine_similarity(self, a, b):
        """Calculate cosine similarity - from old version"""
        dot_product = sum([x * y for x, y in zip(a, b)])
        norm_a = sum([x ** 2 for x in a]) ** 0.5
        norm_b = sum([x ** 2 for x in b]) ** 0.5
        return dot_product / (norm_a * norm_b)



    def _create_or_load_rag_db(self, db_path):
        """
        Create a FAISS vector database from the gesture samples or load it if it already exists.
        """
        filename = os.path.basename(db_path).split('.')[0]
        index_filepath = f"./tmp/{filename}_vector.index"
        
        # Create tmp directory if it doesn't exist
        os.makedirs(os.path.dirname(index_filepath), exist_ok=True)

        if not os.path.exists(index_filepath):
            print(f"[FAISS] Creating vector DB using {db_path}")
            
            vector_db_list = []
            for _, row in self.gesture_db.iterrows():
                emb = self._get_embedding(row["sample"])
                if emb:
                    vector_db_list.append(emb)

            if not vector_db_list:
                print("[FAISS Error] No embeddings were generated. Cannot create index.")
                return None
            
            vector_db_array = np.array(vector_db_list, dtype=np.float32)
            
            # Create FAISS index (L2 distance) - same as old version
            dimension = vector_db_array.shape[1]
            index = faiss.IndexFlatL2(dimension)
            index.add(vector_db_array)
            
            # Save FAISS index
            faiss.write_index(index, index_filepath)
            print(f"[FAISS] Vector database saved successfully! at {index_filepath}")
            return index
        else:
            print(f"[FAISS] Loaded Vector database from {index_filepath}")
            try:
                index = faiss.read_index(index_filepath)
                if not isinstance(index, faiss.Index):
                    raise TypeError("FAISS index did not load correctly!")
                return index
            except Exception as e:
                print(f"[FAISS Error] Failed to load index from {index_filepath}: {e}")
                return None
    
    def _clean_text(self, text):
        """Clean text by removing punctuation and converting to lowercase"""
        if not isinstance(text, str):
            return ""
        return text.strip(string.punctuation).lower()
    
    def _remove_prefix(self, text):
        """Remove numbered prefixes like '1)' from text """
        return re.sub(r'^\d+\)\s*', '', text)
    
    def retrieve_candidates(self, query, top_n=5):
        """Retrieve top candidates using FAISS similarity search """
        if self.vector_db is None:
            return []
            
        query_embedding = self._get_embedding(query)
        if query_embedding is None:
            return []
            
        query_embedding_np = np.array([query_embedding], dtype=np.float32)
        
        distances, indices = self.vector_db.search(query_embedding_np, top_n)
        
        # Sort results by distance (smaller is better for L2 distance)
        # Return as (distance, index) tuples to match old version pattern
        sorted_results = sorted(zip(distances[0], indices[0]), key=lambda x: x[0])
        
        return sorted_results
    
    def run_rag_selection(self, text, query_phrase, top_n=3):
        """
        Use RAG approach to select the best gesture from candidates.
        """
        input_query = query_phrase.strip(string.punctuation).lower()
        
        # Retrieve candidates using FAISS
        candidate_indices = self.retrieve_candidates(input_query, top_n=top_n)
        
        if not candidate_indices:
            print(f"[RAG] No candidates found for '{query_phrase}'")
            return None, []
        
        # Prepare candidates for LLM selection - exactly like old version
        candidate_prompt = ""
        candidate_list = []
        
        for j, (similarity, index) in enumerate(candidate_indices):
            chunk = self.gesture_db.iloc[index]['sample']
            # Use video_id if available, otherwise gesture_id
            if 'video_id' in self.gesture_db.columns:
                video_id = self.gesture_db.iloc[index]['video_id']
            else:
                video_id = self.gesture_db.iloc[index]['gesture_id']
            
            candidate_prompt += f'{j+1}) {chunk} '
            candidate_list.append((chunk, video_id))
        
        print(f"[RAG] Candidates: {candidate_list}")
        
        # Use LLM for contextual selection - exactly like old version
        input_prompt = f"TEXT: {text}; QUERY: {input_query}; CANDIDATES: {candidate_prompt}"
        final_prompt = f'{self.rag_prompt} {input_prompt}. Give only the candidate as output.'
        
        try:
            result = self._call_openai_for_selection(final_prompt)
            result_clean = self._remove_prefix(result.strip())
            
            # Find the video_id for the selected result
            video_id = None
            for chunk, vid in candidate_list:
                # More flexible matching like old version
                if result_clean.lower() in chunk.lower() or chunk.lower() in result_clean.lower():
                    video_id = vid
                    break
            
            if video_id:
                print(f"[RAG] Selected gesture {video_id} for '{query_phrase}' based on LLM choice: '{result_clean}'")
                return video_id, candidate_list
            else:
                # Fallback to best similarity match
                print(f"[RAG] LLM selection unclear, falling back to best similarity match")
                return candidate_list[0][1], candidate_list
                
        except Exception as e:
            print(f"[RAG Error] LLM selection failed: {e}, using best similarity match")
            return candidate_list[0][1], candidate_list
    
    def _call_openai_for_selection(self, prompt):
        """Call OpenAI API for gesture selection """
        response = self.openai_client.chat.completions.create(
            model="gpt-4o",  # Same as old version
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,  # Same as old version
            max_tokens=50
        )
        return response.choices[0].message.content
    
    def find_best_gesture(self, text, query_phrase, use_rag=True):
        """
        Find the best matching gesture for a query phrase.
        
        Args:
            text: The predicted speech text (for context)
            query_phrase: The gesture region/keyword to match
            use_rag: Whether to use RAG-enhanced selection (default: True)
            
        Returns:
            video_id: The ID of the best matching video, or None if no good match
        """
        if not query_phrase or self.vector_db is None:
            return None
        
        if use_rag:
            # Use RAG-enhanced method
            video_id, candidates = self.run_rag_selection(text, query_phrase, top_n=3)
            return video_id
        else:
            # Simple embedding similarity
            return self._simple_similarity_match(query_phrase)
    
    def _simple_similarity_match(self, query_phrase):
        """Fallback method using simple FAISS similarity search"""
        query_phrase_clean = self._clean_text(query_phrase)
        
        # Retrieve just the top candidate
        candidates = self.retrieve_candidates(query_phrase_clean, top_n=1)
        
        if candidates:
            distance, best_idx = candidates[0]
            # Use video_id if available, otherwise gesture_id
            if 'video_id' in self.gesture_db.columns:
                video_id = self.gesture_db.iloc[best_idx]['video_id']
            else:
                video_id = self.gesture_db.iloc[best_idx]['gesture_id']
            sample = self.gesture_db.iloc[best_idx]['sample']
            print(f"[Simple Match] Found gesture {video_id} for '{query_phrase}' "
                  f"('{sample}', distance: {distance:.3f})")
            return video_id
        else:
            print(f"[Simple Match] No suitable gesture found for '{query_phrase}'")
            return None


