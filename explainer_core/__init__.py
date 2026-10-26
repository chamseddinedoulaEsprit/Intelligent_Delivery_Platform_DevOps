"""Validated explanations of externally calculated facts; no actuators."""

from .llm_client import FakeLLMClient, LLMClient, OllamaLLMClient, client_from_env
from .pipeline import explain

__all__ = ['LLMClient', 'FakeLLMClient', 'OllamaLLMClient', 'client_from_env', 'explain']
