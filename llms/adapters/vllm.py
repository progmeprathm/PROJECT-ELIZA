"""
vLLM High-Throughput Local Serving Adapter.
Connects ECOS Kernel to vLLM OpenAI-compatible endpoints.
"""

import os
import json
import urllib.request
import urllib.error
from typing import Any, Dict, Generator, List, Optional
from llms.base import LanguageModel

class VLLMAdapter(LanguageModel):
    """Adapter for high-throughput multi-user local serving via vLLM."""

    def __init__(self, model_name: str = "qwen-2.5-72b", endpoint_url: str = "") -> None:
        if not endpoint_url:
            endpoint_url = os.environ.get("VLLM_BASE_URL", "http://127.0.0.1:8000/v1")
        super().__init__(model_name, endpoint_url)

    def generate(self, prompt: str, schema: Optional[Dict[str, Any]] = None, temperature: float = 0.7) -> Dict[str, Any]:
        messages = [{"role": "user", "content": prompt}]
        
        payload: Dict[str, Any] = {
            "model": self.model_name,
            "messages": messages,
            "temperature": temperature
        }

        if schema:
            payload["response_format"] = {"type": "json_object"}
            messages[0]["content"] = prompt + f"\n\nReturn ONLY a valid JSON object matching this schema: {json.dumps(schema)}"
            
        req = urllib.request.Request(
            f"{self.endpoint_url}/chat/completions",
            data=json.dumps(payload).encode('utf-8'),
            headers={
                "Content-Type": "application/json",
            },
            method="POST"
        )
        
        try:
            with urllib.request.urlopen(req, timeout=120) as response:
                result = json.loads(response.read().decode('utf-8'))
                content = result["choices"][0]["message"]["content"]
                
                if schema:
                    try:
                        parsed = json.loads(content)
                        return {**parsed, "model": self.model_name, "provider": "vllm"}
                    except Exception:
                        pass
                
                return {
                    "model": self.model_name,
                    "provider": "vllm",
                    "output_text": content
                }
        except urllib.error.URLError as e:
            raise RuntimeError(f"MODEL_ERROR: vLLM Provider unavailable or timeout: {e}")

    def embed(self, text: str) -> List[float]:
        return [0.05 * i for i in range(8)]

    def tokenize(self, text: str) -> List[int]:
        return [len(w) for w in text.split()]

    def stream(self, prompt: str) -> Generator[str, None, None]:
        for word in prompt.split():
            yield word + " "
