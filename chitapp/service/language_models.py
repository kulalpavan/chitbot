"""Language model services for code generation and text completion using DialoGPT."""

import os
import logging
from typing import Dict
from transformers import AutoTokenizer, AutoModelForCausalLM
import torch

logger = logging.getLogger(__name__)

class LanguageModelService:
    """Service for handling different language models."""
    
    def __init__(self):
        """Initialize language model service."""
        # Initialize DialoGPT
        try:
            model_name = "microsoft/DialoGPT-small"
            self.tokenizer = AutoTokenizer.from_pretrained(model_name)
            self.dialoGPT = AutoModelForCausalLM.from_pretrained(model_name)
        except Exception as e:
            logger.error(f"Failed to initialize DialoGPT model: {e}")
            raise

    def _format_code_prompt(self, language: str, task: str) -> str:
        """Format prompt for code generation."""
        return f"""Human: Write a simple {language} code example for: {task}"""

    def _format_chat_prompt(self, query: str) -> str:
        """Format prompt for chat response."""
        return f"""Human: {query}
Assistant: """

    def generate_code(self, language: str, task: str, model: str = 'auto') -> Dict[str, str]:
        """Generate code using DialoGPT model."""
        prompt = self._format_code_prompt(language, task)
        
        try:
            # Using DialoGPT
            inputs = self.tokenizer.encode(prompt, return_tensors='pt')
            outputs = self.dialoGPT.generate(
                inputs,
                max_length=500,
                temperature=0.7,
                top_p=0.95,
                pad_token_id=self.tokenizer.eos_token_id,
                no_repeat_ngram_size=3
            )
            response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            return {
                'code': response.replace(prompt, '').strip(),
                'model_used': 'dialoGPT'
            }
            
        except Exception as e:
            logger.error(f"Code generation error: {e}")
            return {
                'code': "# Error generating code\n# Please try again or be more specific",
                'model_used': 'error'
            }

    def generate_chat_response(self, query: str, model: str = 'auto') -> Dict[str, str]:
        """Generate a chat response using DialoGPT model."""
        prompt = self._format_chat_prompt(query)
        
        try:
            # Using DialoGPT
            inputs = self.tokenizer.encode(prompt, return_tensors='pt')
            outputs = self.dialoGPT.generate(
                inputs,
                max_length=300,
                temperature=0.7,
                top_p=0.95,
                pad_token_id=self.tokenizer.eos_token_id,
                no_repeat_ngram_size=3
            )
            response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            return {
                'response': response.replace(prompt, '').strip(),
                'model_used': 'dialoGPT'
            }
            
        except Exception as e:
            logger.error(f"Chat response generation error: {e}")
            return {
                'response': "I apologize, but I encountered an error. Please try asking your question differently.",
                'model_used': 'error'
            }
