"""
Model Router.
Dynamically routes cognitive requests to the optimal LLM execution engine based on configuration and task intent.
Emits telemetry events via EventBus for live observability.
"""

import os
import yaml
import time
from enum import Enum
from typing import Any, Dict, Optional

from llms.base import LanguageModel
from llms.registry import ModelCapability, ModelRegistry
from ecos.kernel.event_bus import event_bus
from ecos.kernel.resilience import CircuitBreaker, RetryPolicy

class TaskIntent(Enum):
    CODING = "coding"
    REASONING = "reasoning"
    CONVERSATION = "conversation"
    SUMMARIZATION = "summarization"
    GENERAL = "general"

class ModelRouter:
    """
    Dynamic task-based model router with fallback, circuit breakers, and live telemetry.
    """

    def __init__(self, registry: Optional[ModelRegistry] = None) -> None:
        self.registry = registry or ModelRegistry()
        self.adapters: Dict[str, LanguageModel] = {}
        self.config: Dict[str, Dict[str, str]] = {}
        self.circuits: Dict[str, CircuitBreaker] = {}
        self.retry_policy = RetryPolicy(max_attempts=3, base_delay=1.0)
        
        self._load_config()
        self._initialize_adapters()

    def _load_config(self):
        config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config", "models.yaml")
        if os.path.exists(config_path):
            try:
                with open(config_path, "r") as f:
                    data = yaml.safe_load(f)
                    if data and "models" in data:
                        self.config = data["models"]
            except Exception as e:
                print(f"[ModelRouter] Warning: Failed to parse models.yaml: {e}")
        
        # Fallbacks if config missing
        if not self.config:
            self.config = {
                "conversation": {"provider": "mock", "model": "mock-general"},
                "reasoning": {"provider": "mock", "model": "mock-reasoning"},
                "coding": {"provider": "mock", "model": "mock-coding"},
                "summarization": {"provider": "mock", "model": "mock-summarization"},
                "general": {"provider": "mock", "model": "mock-general"}
            }

    def _initialize_adapters(self):
        from llms.adapters.mock import MockAdapter
        from llms.adapters.cloud import CloudAPIAdapter
        from llms.adapters.vllm import VLLMAdapter
        from llms.adapters.anthropic import AnthropicAdapter
        from llms.adapters.ollama import OllamaAdapter

        for intent_str, conf in self.config.items():
            provider = conf.get("provider", "mock").lower()
            model = conf.get("model", "mock")
            
            if provider == "mock":
                self.adapters[intent_str] = MockAdapter(model_name=model)
            elif provider in ("openai", "groq", "deepseek"):
                self.adapters[intent_str] = CloudAPIAdapter(model_name=model, provider=provider)
            elif provider == "anthropic":
                self.adapters[intent_str] = AnthropicAdapter(model_name=model)
            elif provider == "vllm":
                self.adapters[intent_str] = VLLMAdapter(model_name=model)
            elif provider == "ollama":
                self.adapters[intent_str] = OllamaAdapter(model_name=model)
            else:
                self.adapters[intent_str] = MockAdapter(model_name=model)
                
        # Default fallback adapter
        self.adapters["fallback"] = MockAdapter(model_name="mock-fallback")

    def route_task(self, intent: TaskIntent, prompt: str, schema: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Route prompt to optimal model adapter based on task intent, with waterfall fallback."""
        request_id = f"req_{int(time.time()*1000)}"
        intent_str = intent.value
        
        # Determine configured adapter
        conf = self.config.get(intent_str, self.config.get("general", {}))
        selected_provider = conf.get("provider", "mock")
        selected_model = conf.get("model", "mock")
        adapter = self.adapters.get(intent_str, self.adapters["fallback"])

        # Emit Route Selected
        event_bus.publish_sync("telemetry", {
            "event": "ModelRouteSelected",
            "request_id": request_id,
            "task_type": intent_str,
            "selected_provider": selected_provider,
            "selected_model": selected_model
        })
        
        event_bus.publish_sync("telemetry", {
            "event": "ModelExecutionStarted",
            "request_id": request_id,
            "task_type": intent_str,
            "selected_model": selected_model
        })

        start_time = time.time()
        
        # Determine the adapter and its circuit breaker
        adapter = self.adapters.get(intent_str, self.adapters.get("fallback"))
        adapter_name = f"{selected_provider}/{selected_model}"
        
        if adapter_name not in self.circuits:
            self.circuits[adapter_name] = CircuitBreaker(adapter_name)
            
        circuit = self.circuits[adapter_name]
        
        try:
            # Execute with RetryPolicy and CircuitBreaker
            def _do_generate():
                return circuit.execute(adapter.generate, prompt=prompt, schema=schema)
                
            result = self.retry_policy.execute(_do_generate)
            
            latency = time.time() - start_time
            
            if "routed_by" not in result:
                result["routed_by"] = "ModelRouter"
            result["task_intent"] = intent_str
            result["selected_model"] = selected_model
            result["provider"] = selected_provider

            event_bus.publish_sync("telemetry", {
                "event": "ModelExecutionCompleted",
                "request_id": request_id,
                "task_type": intent_str,
                "latency": latency,
                "success": True,
                "token_usage": result.get("tokens_generated", "unknown")
            })
            return result
            
        except Exception as e:
            latency = time.time() - start_time
            event_bus.publish_sync("telemetry", {
                "event": "ModelExecutionFailed",
                "request_id": request_id,
                "task_type": intent_str,
                "error": str(e),
                "error_category": type(e).__name__,
                "latency": latency
            })
            
            # Failover logic after retries are exhausted or circuit is open
            event_bus.publish_sync("telemetry", {
                "event": "ModelRouterFailover",
                "request_id": request_id,
                "task_type": intent_str,
                "from": adapter_name,
                "to": "mock/mock-fallback"
            })
            
            try:
                fallback_circuit = self.circuits.get("mock/mock-fallback")
                if not fallback_circuit:
                    fallback_circuit = CircuitBreaker("mock/mock-fallback")
                    self.circuits["mock/mock-fallback"] = fallback_circuit
                    
                fallback_result = fallback_circuit.execute(self.adapters["fallback"].generate, prompt=prompt, schema=schema)
                
                if "routed_by" not in fallback_result:
                    fallback_result["routed_by"] = "ModelRouter_Failover"
                fallback_result["task_intent"] = intent_str
                fallback_result["selected_model"] = "mock-fallback"
                return fallback_result
            except Exception as e2:
                raise RuntimeError(f"MODEL_ERROR: Complete Fallback chain failed. {str(e2)}")

    def select_model(self, intent: TaskIntent) -> str:
        """Backward compatibility for model selection."""
        conf = self.config.get(intent.value, self.config.get("general", {}))
        return conf.get("model", "mock")
