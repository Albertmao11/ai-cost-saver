"""
AI Cost Saver - One line to save 60% on your AI API costs.

Drop-in wrapper for OpenAI-compatible APIs. Automatically applies
5 optimization engines to reduce costs without changing your code.

Usage:
    from ai_cost_saver import wrap
    client = wrap(openai.OpenAI(api_key="..."))
    # That's it. Your costs just dropped 40-70%.
"""

from .wrapper import wrap
from .config import SaverConfig

__version__ = "1.0.0"
__all__ = ["wrap", "SaverConfig"]
