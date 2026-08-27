"""
Exceptions raised by LLM providers and agent routing pipelines.
"""


class LLMError(Exception):
    """Base exception for all LLM errors."""
    pass


class MissingAPIKeyError(LLMError):
    """Raised when an API key is required but missing or unconfigured."""
    pass


class ProviderUnavailableError(LLMError):
    """Raised when a remote or local LLM provider is unreachable or down."""
    pass


class ModelTimeoutError(LLMError):
    """Raised when an LLM inference call times out."""
    pass


class InvalidProviderError(LLMError):
    """Raised when an unrecognized provider name is requested."""
    pass
