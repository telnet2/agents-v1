"""Ollama client for LLM interactions."""

import json
from typing import Any, Dict, Optional

import httpx
from rich.console import Console

console = Console()


class OllamaClient:
    """Client for interacting with Ollama API."""
    
    def __init__(self, base_url: str, model: str, timeout: float = 30.0):
        """Initialize the Ollama client."""
        self.base_url = base_url
        self.model = model
        self.timeout = timeout
        self.client = httpx.AsyncClient(timeout=timeout)
    
    async def test_connection(self) -> bool:
        """Test connection to Ollama server."""
        try:
            response = await self.client.get(f"{self.base_url}/api/tags")
            if response.status_code == 200:
                data = response.json()
                models = [m['name'] for m in data.get('models', [])]
                if self.model not in models:
                    console.print(f"[yellow]Model {self.model} not found. Available: {models}[/yellow]")
                    return False
                return True
        except Exception as e:
            console.print(f"[red]Connection error: {e}[/red]")
            return False
        return False
    
    async def generate(self, prompt: str, system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """Generate a response from the LLM."""
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json"
        }
        
        if system_prompt:
            payload["system"] = system_prompt
        
        try:
            response = await self.client.post(
                f"{self.base_url}/api/generate",
                json=payload
            )
            
            if response.status_code == 200:
                result = response.json()
                try:
                    # Parse the JSON response
                    return json.loads(result.get("response", "{}"))
                except json.JSONDecodeError:
                    return {"error": "Invalid JSON response from LLM"}
            else:
                return {"error": f"API error: {response.status_code}"}
        except Exception as e:
            return {"error": f"Request failed: {str(e)}"}
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()