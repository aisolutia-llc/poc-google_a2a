"""Local SLM client for LLM operations."""

import json
import logging
import os
from typing import Dict, Any, List, Optional
import httpx

logger = logging.getLogger(__name__)


class LocalLLMClient:
    """Client for local SLM endpoint."""
    
    def __init__(self, base_url: str = None, model: str = None):
        """
        Initialize local LLM client.
        
        Args:
            base_url: Base URL of local LLM server (default: http://localhost:1434)
            model: Model name to use (default: phi3:mini)
        """
        self.base_url = (base_url or os.getenv("LOCAL_LLM_URL", "http://localhost:11434")).rstrip('/')
        # self.model = model or os.getenv("LOCAL_LLM_MODEL", "phi3:mini")
        self.model = model or os.getenv("LOCAL_LLM_MODEL", "mistral-small")
        self.client = httpx.AsyncClient(timeout=120.0)
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 500
    ) -> str:
        """
        Get chat completion from local LLM.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            
        Returns:
            Generated text response
        """
        try:
            # Try OpenAI-compatible endpoint first
            try:
                response = await self.client.post(
                    f"{self.base_url}/v1/chat/completions",
                    json={
                        "model": self.model,
                        "messages": messages,
                        "temperature": temperature,
                        "max_tokens": max_tokens
                    }
                )
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]
            except Exception as e1:
                logger.debug(f"OpenAI-compatible endpoint failed: {e1}, trying Ollama format")
                
                # Try Ollama-compatible endpoint
                try:
                    # Convert messages to Ollama format
                    prompt = self._messages_to_prompt(messages)
                    response = await self.client.post(
                        f"{self.base_url}/api/generate",
                        json={
                            "model": self.model,
                            "prompt": prompt,
                            "stream": False,
                            "options": {
                                "temperature": temperature,
                                "num_predict": max_tokens
                            }
                        }
                    )
                    response.raise_for_status()
                    data = response.json()
                    return data.get("response", "")
                except Exception as e2:
                    logger.debug(f"Ollama endpoint failed: {e2}, trying simple prompt")
                    
                    # Try simple prompt endpoint
                    prompt = self._messages_to_prompt(messages)
                    response = await self.client.post(
                        f"{self.base_url}/api/prompt",
                        json={
                            "model": self.model,
                            "prompt": prompt,
                            "temperature": temperature,
                            "max_tokens": max_tokens
                        }
                    )
                    response.raise_for_status()
                    data = response.json()
                    return data.get("text", data.get("response", ""))
                    
        except Exception as e:
            logger.error(f"Local LLM request failed: {str(e)}")
            raise ValueError(f"Local LLM execution error: {str(e)}")
    
    def _messages_to_prompt(self, messages: List[Dict[str, str]]) -> str:
        """Convert messages to a single prompt string."""
        prompt_parts = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "system":
                prompt_parts.append(f"System: {content}")
            elif role == "user":
                prompt_parts.append(f"User: {content}")
            elif role == "assistant":
                prompt_parts.append(f"Assistant: {content}")
        return "\n\n".join(prompt_parts)
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
