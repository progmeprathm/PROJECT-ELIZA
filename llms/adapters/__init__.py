"""
LLM Model Adapters Suite.
"""

from llms.adapters.cloud import CloudAPIAdapter
from llms.adapters.ollama import OllamaAdapter
from llms.adapters.specialized import DeepSeekAdapter, GemmaAdapter, LlamaAdapter, QwenAdapter
from llms.adapters.vllm import VLLMAdapter
from llms.adapters.anthropic import AnthropicAdapter

__all__ = [
    "OllamaAdapter",
    "VLLMAdapter",
    "CloudAPIAdapter",
    "AnthropicAdapter",
    "DeepSeekAdapter",
    "QwenAdapter",
    "LlamaAdapter",
    "GemmaAdapter",
]
