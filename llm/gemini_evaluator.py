import json
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config import config
from prompts.hr_prompts import HR_SYSTEM_PROMPT, generate_evaluation_prompt

class GeminiEvaluator:
    def __init__(self, config_name="default"):
        self.config = config[config_name]
        api_key = self.config.GEMINI_API_KEY
        
        if not api_key:
            print("Warning: GEMINI_API_KEY not found in environment.")
            
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=api_key,
            temperature=0.2, # Low temperature for more deterministic JSON evaluation
            convert_system_message_to_human=True # Required for some older ChatGoogleGenerativeAI versions
        )

    def evaluate_candidate(self, resume_text, company_context):
        """Pass the resume and context to Gemini and return the structured JSON evaluation."""
        if not self.config.GEMINI_API_KEY:
            return {"error": "API Key missing"}

        try:
            messages = [
                SystemMessage(content=HR_SYSTEM_PROMPT),
                HumanMessage(content=generate_evaluation_prompt(resume_text, company_context))
            ]
            
            response = self.llm.invoke(messages)
            
            # Clean up the output in case Gemini returns markdown JSON block
            raw_output = response.content.strip()
            if raw_output.startswith("```json"):
                raw_output = raw_output[7:-3]
            elif raw_output.startswith("```"):
                raw_output = raw_output[3:-3]
                
            parsed_json = json.loads(raw_output.strip())
            return parsed_json
            
        except Exception as e:
            print(f"Error evaluating candidate with Gemini: {e}")
            return None
