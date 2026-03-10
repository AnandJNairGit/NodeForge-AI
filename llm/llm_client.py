"""
Ollama LLM Client Implementation.
Handles communication with the local Ollama server.
"""
import ollama
import logging
from typing import List, Dict, Any, Optional
from config.settings import settings

logger = logging.getLogger(__name__)

class LLMClient:
    """
    Client for interacting with local LLM models via Ollama.
    """
    def __init__(self, model: Optional[str] = None):
        self.model = model or settings.default_model
        self.host = settings.ollama_base_url
        logger.info(f"LLMClient initialized with model: {self.model} at {self.host}")
        
    def generate_response(self, system_prompt: str, user_prompt: str, temperature: float = 0.7) -> str:
        """
        Generate a text response from the LLM.
        """
        try:
            logger.debug(f"Sending request to {self.model}...")
            response = ollama.chat(
                model=self.model,
                messages=[
                    {'role': 'system', 'content': system_prompt},
                    {'role': 'user', 'content': user_prompt},
                ],
                options={'temperature': temperature}
            )
            return response['message']['content']
        except Exception as e:
            logger.error(f"Error generating response from Ollama: {str(e)}")
            raise e

    def stream_response(self, system_prompt: str, user_prompt: str, temperature: float = 0.7):
        """
        Stream responses from the LLM.
        """
        try:
            stream = ollama.chat(
                model=self.model,
                messages=[
                    {'role': 'system', 'content': system_prompt},
                    {'role': 'user', 'content': user_prompt},
                ],
                options={'temperature': temperature},
                stream=True,
            )
            for chunk in stream:
                yield chunk['message']['content']
        except Exception as e:
            logger.error(f"Error streaming response from Ollama: {str(e)}")
            raise e
