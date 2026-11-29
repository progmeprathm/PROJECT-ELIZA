"""
Anthropic API Adapter.
Connects ECOS Kernel to Anthropic Claude endpoints.
"""

import os
import json
import urllib.request
import urllib.error
from typing import Any, Dict, Generator, List, Optional
from llms.base import LanguageModel
from llms.keys import get_api_key, load_dotenv

load_dotenv()

class AnthropicAdapter(LanguageModel):
    """Adapter for Anthropic LLM API."""

    def __init__(self, model_name: str = "claude-3-5-sonnet-20240620", endpoint_url: str = "https://api.anthropic.com/v1") -> None:
        super().__init__(model_name, endpoint_url)

    def generate(self, prompt: str, schema: Optional[Dict[str, Any]] = None, temperature: float = 0.7) -> Dict[str, Any]:
        api_key = get_api_key("anthropic") or os.environ.get("ANTHROPIC_API_KEY", "")
        if not api_key:
            raise ValueError(f"Missing API key for Anthropic provider '{self.model_name}'")

        messages = [{"role": "user", "content": prompt}]
        
        # Anthropic doesn't have strict JSON schema enforcement natively in the messages API exactly like OpenAI,
        # but we can instruct it or use tool use if needed. For now, simple prompting.
        system = ""
        if schema:
            system = f"Return ONLY a valid JSON object matching this schema: {json.dumps(schema)}"

        payload = {
            "model": self.model_name,
            "max_tokens": 4096,
            "messages": messages,
            "temperature": temperature
        }
        if system:
            payload["system"] = system

        req = urllib.request.Request(
            f"{self.endpoint_url}/messages",
            data=json.dumps(payload).encode('utf-8'),
            headers={
                "Content-Type": "application/json",
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01"
            },
            method="POST"
        )
        
        try:
            with urllib.request.urlopen(req, timeout=45) as response:
                result = json.loads(response.read().decode('utf-8'))
                content = result["content"][0]["text"]
                
                if schema:
                    try:
                        parsed_content = json.loads(content)
                        if isinstance(parsed_content, dict):
                            return {**parsed_content, "model": self.model_name, "provider": "anthropic"}
                    except Exception:
                        pass
                
                return {
                    "model": self.model_name,
                    "provider": "anthropic",
                    "output_text": content
                }
        except urllib.error.URLError as e:
            raise RuntimeError(f"MODEL_ERROR: Anthropic Provider unavailable or timeout: {e}")

    def embed(self, text: str) -> List[float]:
        return [float(ord(c)) / 255.0 for c in text[:64]] + [0.0] * max(0, 64 - len(text))

    def tokenize(self, text: str) -> List[int]:
        return [ord(c) for c in text[:8]]

    def stream(self, prompt: str) -> Generator[str, None, None]:
        yield f"Anthropic stream response for {self.model_name}"
