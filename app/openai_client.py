"""OpenAI client wrapper with Structured Outputs support."""
import os
from typing import Any
from openai import OpenAI


class OpenAIClient:
    """Wrapper for OpenAI API calls with structured outputs."""
    
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable is required")
        
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o-2024-08-06")
        self.client = OpenAI(api_key=api_key)
    
    def create_structured_completion(
        self,
        messages: list[dict[str, str]],
        response_format: dict[str, Any],
        temperature: float = 0.7,
    ) -> dict[str, Any]:
        """
        Call OpenAI API with structured outputs (strict JSON schema).
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            response_format: JSON schema for structured output
            temperature: Sampling temperature (0-2)
        
        Returns:
            Parsed JSON response matching the schema
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                response_format=response_format,
                temperature=temperature,
            )
            
            # Extract the structured JSON from response
            content = response.choices[0].message.content
            if not content:
                raise ValueError("Empty response from OpenAI API")
            
            # The response is already JSON when using structured outputs
            import json
            return json.loads(content)
            
        except Exception as e:
            raise RuntimeError(f"OpenAI API call failed: {str(e)}") from e
