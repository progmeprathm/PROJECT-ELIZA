from litellm import completion
import os
from typing import Dict, Any, List
import httpx
from .event_bus import event_bus


class LLMRouter:
    def __init__(self):
        self.primary_model = os.environ.get("ELIZA_PRIMARY_MODEL", "huggingface/HuggingFaceH4/zephyr-7b-beta")
        self.fallback_model = os.environ.get("ELIZA_FALLBACK_MODEL", "ollama/llama3")

    def _active_cloud_model(self) -> tuple[str, str]:
        if os.environ.get("OPENAI_API_KEY"):
            return ("openai/gpt-4o-mini", os.environ["OPENAI_API_KEY"])
        if os.environ.get("ANTHROPIC_API_KEY"):
            return ("anthropic/claude-3-5-sonnet-20240620", os.environ["ANTHROPIC_API_KEY"])
        if os.environ.get("GEMINI_API_KEY"):
            return ("gemini/gemini-2.0-flash", os.environ["GEMINI_API_KEY"])
        return (self.primary_model, os.environ.get("HUGGINGFACE_API_KEY", ""))

    async def detect_available_models(self) -> Dict[str, Any]:
        """Auto-detect local Ollama/vLLM servers and configured cloud API keys."""
        local_models: List[Dict[str, str]] = []
        try:
            async with httpx.AsyncClient(timeout=0.5) as client:
                resp = await client.get("http://127.0.0.1:11434/api/tags")
                if resp.status_code == 200:
                    for m in resp.json().get("models", []):
                        local_models.append({"provider": "ollama", "model": m.get("name", "unknown"), "status": "online"})
        except Exception:
            pass

        try:
            async with httpx.AsyncClient(timeout=0.5) as client:
                resp = await client.get("http://127.0.0.1:8000/v1/models")
                if resp.status_code == 200:
                    for m in resp.json().get("data", []):
                        local_models.append({"provider": "vllm", "model": m.get("id", "unknown"), "status": "online"})
        except Exception:
            pass

        cloud_providers = {
            "openai": bool(os.environ.get("OPENAI_API_KEY")),
            "anthropic": bool(os.environ.get("ANTHROPIC_API_KEY")),
            "gemini": bool(os.environ.get("GEMINI_API_KEY")),
            "huggingface": bool(os.environ.get("HUGGINGFACE_API_KEY")),
        }
        active_model, _ = self._active_cloud_model()
        return {
            "active_primary": active_model,
            "fallback": self.fallback_model,
            "local_models": local_models,
            "cloud_providers": cloud_providers,
        }

    async def generate(self, prompt: str, system_prompt: str = "") -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        model_to_use, api_key = self._active_cloud_model()
        try:
            response = completion(
                model=model_to_use,
                messages=messages,
                api_key=api_key,
            )
            return response.choices[0].message.content
        except Exception as e:
            await event_bus.emit_event(
                "ModelRouterFailover",
                {"from_model": model_to_use, "to_model": self.fallback_model, "reason": str(e)},
                module="ModelRouter",
            )
            try:
                response = completion(
                    model=self.fallback_model,
                    messages=messages,
                    api_base="http://localhost:11434",
                )
                return response.choices[0].message.content
            except Exception as fallback_e:
                await event_bus.emit_event(
                    "ModelRouterFailover",
                    {"from_model": self.fallback_model, "to_model": "mock-engine", "reason": str(fallback_e)},
                    module="ModelRouter",
                )
                # If this is a planning request, return mock JSON so the UI doesn't crash
                if "Planner module" in system_prompt:
                    return '''
                    {
                        "plan_a": [
                            {"name": "Safe: Initialize Core Systems", "status": "pending"},
                            {"name": "Safe: Configure Database Schema", "status": "pending"}
                        ],
                        "plan_b": [
                            {"name": "Agile: Deploy API Endpoints immediately", "status": "pending"},
                            {"name": "Agile: Mock Database until later", "status": "pending"}
                        ]
                    }
                    '''
                elif "World Model" in system_prompt:
                    return '''
                    {
                      "entities": [
                        {
                          "name": "WebApp",
                          "type": "Entity",
                          "attributes": {"confidence": 0.9, "progress": "Planning", "status": "active"}
                        },
                        {
                          "name": "Fast Backend",
                          "type": "Goal",
                          "attributes": {"confidence": 0.8, "progress": "Pending", "status": "active"}
                        },
                        {
                          "name": "FastAPI",
                          "type": "Skill",
                          "attributes": {"confidence": 0.95, "progress": "Known", "status": "active"}
                        },
                        {
                          "name": "Async DB Connections",
                          "type": "Obstacle",
                          "attributes": {"confidence": 0.7, "progress": "Blocking", "status": "active"}
                        },
                        {
                          "name": "SQLAlchemy 2.0",
                          "type": "Belief",
                          "attributes": {"confidence": 0.85, "progress": "Validating", "status": "active"}
                        },
                        {
                          "name": "Tiny AWS EC2",
                          "type": "Constraint",
                          "attributes": {"confidence": 1.0, "progress": "Enforced", "status": "active"}
                        },
                        {
                          "name": "OOM Crash",
                          "type": "Event",
                          "attributes": {"confidence": 1.0, "progress": "Occurred", "status": "past"}
                        }
                      ],
                      "relationships": [
                        {"source": "WebApp", "target": "Fast Backend", "relation": "REQUIRES"},
                        {"source": "Fast Backend", "target": "FastAPI", "relation": "ENABLES"},
                        {"source": "FastAPI", "target": "Async DB Connections", "relation": "BLOCKS"},
                        {"source": "Fast Backend", "target": "SQLAlchemy 2.0", "relation": "BELIEVES"},
                        {"source": "WebApp", "target": "Tiny AWS EC2", "relation": "CONSTRAINED_BY"},
                        {"source": "WebApp", "target": "OOM Crash", "relation": "AFFECTED_BY"}
                      ]
                    }
                    '''
                # Otherwise, return a mock chat response
                return "This is ELIZA's Tertiary Mock Engine. Your cloud API key was invalid and Ollama is not running locally, so I am providing this offline fallback response!"
llm_router = LLMRouter()
