"""Provider implementations for Consult7."""

from .google import GoogleProvider, GOOGLE_AVAILABLE
from .openai import OpenAIProvider, OPENAI_AVAILABLE
from .openrouter import OpenRouterProvider
from .gemini_cli import GeminiCLIProvider
from .codex_cli import CodexCLIProvider

# Only include available providers
PROVIDERS = {
    "openrouter": OpenRouterProvider(),
    "gemini-cli": GeminiCLIProvider(),
    "codex-cli": CodexCLIProvider(),
}

if GOOGLE_AVAILABLE:
    PROVIDERS["google"] = GoogleProvider()

if OPENAI_AVAILABLE:
    PROVIDERS["openai"] = OpenAIProvider()

__all__ = [
    "PROVIDERS", 
    "GoogleProvider", 
    "OpenAIProvider", 
    "OpenRouterProvider",
    "GeminiCLIProvider",
    "CodexCLIProvider"
]
