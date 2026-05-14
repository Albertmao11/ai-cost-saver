"""
Engine 2: Smart Model Router.
Routes requests to cheaper equivalent models when quality allows.
Maintains a model equivalency map and quality thresholds.
"""

from typing import Optional, Tuple, Dict

# Model equivalency groups: [expensive → cheaper alternatives]
# Format: "source_model": [(cheaper_model, quality_score_0_to_1, savings_pct)]
MODEL_EQUIVALENTS: Dict[str, list] = {
    # OpenAI
    "gpt-4.1": [
        ("gpt-4o", 0.95, 10),
        ("deepseek-v4-pro", 0.88, 75),
        ("claude-sonnet-4-6", 0.90, 30),
    ],
    "gpt-4o": [
        ("gpt-4.1-mini", 0.90, 84),
        ("deepseek-v4-pro", 0.85, 80),
        ("gemini-2.5-pro", 0.88, 50),
    ],
    "gpt-4o-mini": [
        ("gpt-4.1-nano", 0.92, 33),
        ("deepseek-v4-mini", 0.88, 33),
        ("qwen3-turbo", 0.90, 99),
        ("gemini-2.5-flash-lite", 0.85, 67),
    ],
    "gpt-4.1-mini": [
        ("gpt-4.1-nano", 0.90, 75),
        ("deepseek-v4-mini", 0.85, 75),
        ("claude-haiku-4-5", 0.88, 50),
    ],
    "o3": [
        ("o4-mini", 0.92, 89),
        ("deepseek-r1-0528", 0.82, 95),
        ("qwen3-235b", 0.78, 99),
    ],

    # Anthropic
    "claude-opus-4-7": [
        ("claude-sonnet-4-6", 0.90, 80),
        ("deepseek-v4-pro", 0.85, 97),
        ("gemini-2.5-pro", 0.88, 92),
    ],
    "claude-sonnet-4-6": [
        ("claude-haiku-4-5", 0.88, 73),
        ("deepseek-v4-pro", 0.85, 83),
        ("gemini-2.5-pro", 0.88, 58),
    ],
    "claude-haiku-4-5": [
        ("deepseek-v4-mini", 0.85, 88),
        ("qwen3-turbo", 0.82, 99),
    ],

    # Google
    "gemini-2.5-pro": [
        ("deepseek-v4-pro", 0.88, 60),
        ("gemini-2.5-flash", 0.85, 88),
        ("qwen3-max", 0.82, 97),
    ],
    "gemini-2.5-flash": [
        ("gemini-2.5-flash-lite", 0.90, 67),
        ("deepseek-v4-mini", 0.85, 33),
        ("qwen3-turbo", 0.82, 99),
    ],

    # DeepSeek
    "deepseek-v4-pro": [
        ("deepseek-v3.1", 0.90, 46),
        ("qwen3-max", 0.85, 92),
        ("deepseek-v4-mini", 0.82, 80),
    ],
    "deepseek-v3.1": [
        ("deepseek-v4-mini", 0.88, 63),
        ("qwen3-plus", 0.85, 99),
    ],
}

# Default pricing per 1M tokens (input, output)
MODEL_PRICING: Dict[str, Tuple[float, float]] = {
    "gpt-4.1": (2.00, 8.00),
    "gpt-4.1-mini": (0.40, 1.60),
    "gpt-4.1-nano": (0.10, 0.40),
    "gpt-4o": (2.50, 10.00),
    "gpt-4o-mini": (0.15, 0.60),
    "o3": (10.00, 40.00),
    "o4-mini": (1.10, 4.40),
    "claude-opus-4-7": (15.00, 75.00),
    "claude-sonnet-4-6": (3.00, 15.00),
    "claude-haiku-4-5": (0.80, 4.00),
    "gemini-2.5-pro": (1.25, 10.00),
    "gemini-2.5-flash": (0.15, 0.60),
    "gemini-2.5-flash-lite": (0.05, 0.20),
    "deepseek-v4-pro": (0.50, 2.00),
    "deepseek-v3.1": (0.27, 1.10),
    "deepseek-v4-mini": (0.10, 0.40),
    "deepseek-r1-0528": (0.55, 2.19),
    "qwen3-235b": (0.004, 0.012),
    "qwen3-max": (0.04, 0.12),
    "qwen3-plus": (0.002, 0.006),
    "qwen3-turbo": (0.0008, 0.002),
    "grok-3": (3.00, 15.00),
    "grok-3-mini": (0.30, 1.50),
    "llama-4-maverick": (0.20, 0.90),
    "llama-4-scout": (0.10, 0.40),
    "mistral-large-2": (4.00, 12.00),
    "grok-3": (3.00, 15.00),
    "grok-3-mini": (0.30, 1.50),
    "glm-4.5-plus": (0.10, 0.10),
    "glm-4.5-flash": (0.05, 0.05),
    "glm-4.5-air": (0.005, 0.005),
    "kimi-k2": (0.008, 0.024),
    "kimi-latest": (0.008, 0.024),
    "ernie-4.5-turbo": (0.015, 0.06),
    "ernie-4.5-8k": (0.02, 0.08),
    "ernie-speed-pro": (0.001, 0.004),
    "ernie-lite-v2": (0.0001, 0.0004),
    "spark-v4-ultra": (0.02, 0.06),
    "spark-v4-pro": (0.003, 0.006),
    "minimax-m1": (0.008, 0.016),
    "step-3": (0.01, 0.03),
    "step-3-mini": (0.003, 0.009),
    "yi-lightning-v2": (0.02, 0.06),
    "reka-core": (1.00, 3.00),
}

# Add routing equivalents for Chinese and additional models
MODEL_EQUIVALENTS.update({
    "o4-mini": [
        ("deepseek-v4-pro", 0.85, 55),
        ("deepseek-v3.1", 0.82, 75),
        ("qwen3-235b", 0.80, 99),
    ],
    "deepseek-r1-0528": [
        ("qwen3-235b", 0.85, 99),
        ("deepseek-v3.1", 0.80, 50),
        ("o4-mini", 0.88, 50),
    ],
    "grok-3": [
        ("deepseek-v4-pro", 0.85, 83),
        ("claude-sonnet-4-6", 0.88, 0),
        ("gemini-2.5-pro", 0.87, 58),
    ],
    "grok-3-mini": [
        ("deepseek-v4-mini", 0.85, 67),
        ("qwen3-turbo", 0.80, 99),
        ("gemini-2.5-flash", 0.85, 50),
    ],
    "llama-4-maverick": [
        ("llama-4-scout", 0.90, 50),
        ("deepseek-v4-mini", 0.85, 50),
        ("qwen3-plus", 0.82, 99),
    ],
    "llama-4-scout": [
        ("deepseek-v4-mini", 0.85, 0),
        ("qwen3-turbo", 0.80, 99),
        ("gemini-2.5-flash-lite", 0.85, 50),
    ],
    "mistral-large-2": [
        ("deepseek-v4-pro", 0.85, 88),
        ("claude-sonnet-4-6", 0.88, 25),
        ("qwen3-max", 0.82, 99),
    ],
    "qwen3-235b": [
        ("qwen3-plus", 0.85, 50),
        ("deepseek-v3.1", 0.85, 33),
    ],
    "qwen3-max": [
        ("qwen3-plus", 0.90, 95),
        ("deepseek-v4-pro", 0.85, 25),
        ("glm-4.5-plus", 0.88, 60),
    ],
    "qwen3-plus": [
        ("qwen3-turbo", 0.88, 60),
        ("deepseek-v4-mini", 0.85, 50),
        ("glm-4.5-air", 0.85, 60),
    ],
    "qwen3-turbo": [
        ("ernie-lite-v2", 0.82, 88),
        ("glm-4.5-air", 0.85, 84),
    ],
    "glm-4.5-plus": [
        ("glm-4.5-flash", 0.90, 50),
        ("qwen3-max", 0.88, 60),
        ("deepseek-v4-pro", 0.82, 80),
    ],
    "glm-4.5-flash": [
        ("glm-4.5-air", 0.88, 90),
        ("qwen3-turbo", 0.85, 98),
        ("ernie-speed-pro", 0.82, 98),
    ],
    "glm-4.5-air": [
        ("ernie-lite-v2", 0.85, 98),
    ],
    "kimi-k2": [
        ("kimi-latest", 0.95, 0),
        ("deepseek-v4-pro", 0.85, 94),
        ("qwen3-max", 0.85, 97),
    ],
    "kimi-latest": [
        ("deepseek-v3.1", 0.85, 97),
        ("qwen3-max", 0.85, 98),
        ("glm-4.5-plus", 0.82, 99),
    ],
    "ernie-4.5-turbo": [
        ("ernie-speed-pro", 0.90, 93),
        ("qwen3-plus", 0.85, 87),
        ("glm-4.5-flash", 0.85, 67),
    ],
    "ernie-4.5-8k": [
        ("ernie-speed-pro", 0.88, 95),
        ("qwen3-turbo", 0.82, 98),
    ],
    "spark-v4-ultra": [
        ("spark-v4-pro", 0.90, 85),
        ("qwen3-max", 0.85, 80),
    ],
    "spark-v4-pro": [
        ("qwen3-turbo", 0.85, 73),
        ("glm-4.5-air", 0.82, 67),
    ],
    "minimax-m1": [
        ("deepseek-v4-pro", 0.85, 94),
        ("kimi-k2", 0.88, 0),
        ("qwen3-max", 0.85, 97),
    ],
    "step-3": [
        ("step-3-mini", 0.90, 70),
        ("deepseek-v4-pro", 0.85, 50),
        ("qwen3-max", 0.85, 60),
    ],
    "step-3-mini": [
        ("qwen3-turbo", 0.82, 73),
        ("glm-4.5-air", 0.82, 67),
    ],
    "yi-lightning-v2": [
        ("qwen3-max", 0.88, 67),
        ("glm-4.5-plus", 0.85, 80),
        ("deepseek-v4-pro", 0.82, 60),
    ],
    "reka-core": [
        ("deepseek-v4-pro", 0.85, 50),
        ("claude-sonnet-4-6", 0.88, 25),
        ("qwen3-max", 0.82, 96),
    ],
})


class SmartRouter:
    """Route requests to cheaper equivalent models based on task complexity."""

    @staticmethod
    def get_alternatives(model: str) -> list:
        """Get cheaper alternatives for a model, sorted by savings."""
        if model not in MODEL_EQUIVALENTS:
            return []
        alt = MODEL_EQUIVALENTS[model]
        # Sort by savings descending
        return sorted(alt, key=lambda x: x[2], reverse=True)

    @staticmethod
    def should_route(model: str, prompt_complexity: float,
                     aggressiveness: float = 0.7) -> Optional[Tuple[str, float]]:
        """
        Decide whether to route to a cheaper model.

        Args:
            model: Current model being used
            prompt_complexity: 0.0 (simple) to 1.0 (complex)
            aggressiveness: How aggressively to downgrade (0=never, 1=always)

        Returns:
            (cheaper_model, quality_score) or None if should use original
        """
        alternatives = SmartRouter.get_alternatives(model)
        if not alternatives:
            return None

        for alt_model, quality, savings in alternatives:
            # Higher aggressiveness = more willing to accept lower quality
            threshold = 1.0 - (aggressiveness * 0.3)
            if quality >= threshold and prompt_complexity < quality:
                return (alt_model, quality)

        return None

    @staticmethod
    def estimate_complexity(messages: list) -> float:
        """
        Estimate task complexity from messages.
        Simple tasks: translation, summarization, simple Q&A
        Complex tasks: coding, reasoning, creative writing
        """
        content = " ".join(
            m.get("content", "") if isinstance(m, dict) else getattr(m, "content", "")
            for m in messages[-3:]  # Last 3 messages
        ).lower()

        # Complex signals
        complex_signals = [
            "write code", "debug", "implement", "architecture",
            "explain in detail", "analyze", "proof", "design pattern",
            "creative", "story", "poem", "novel",
            "reasoning", "logic puzzle", "step by step",
            "refactor", "optimize", "evaluate",
        ]
        # Simple signals
        simple_signals = [
            "translate", "summarize", "what is", "define",
            "hello", "hi", "thanks", "ok", "yes", "no",
            "convert", "format", "list", "simple",
        ]

        complex_score = sum(1 for s in complex_signals if s in content)
        simple_score = sum(1 for s in simple_signals if s in content)

        # Normalize to 0-1
        total = max(complex_score + simple_score, 1)
        complexity = complex_score / total

        # Adjust for message length (longer = potentially more complex)
        if len(content) > 2000:
            complexity = min(1.0, complexity + 0.2)
        elif len(content) < 100:
            complexity = max(0.0, complexity - 0.2)

        return round(min(1.0, max(0.0, complexity)), 2)

    @staticmethod
    def calculate_savings(original_model: str, new_model: str,
                          prompt_tokens: int, completion_tokens: int) -> dict:
        """Calculate estimated savings from model routing."""
        orig = MODEL_PRICING.get(original_model, (2.50, 10.00))
        new = MODEL_PRICING.get(new_model, (0.50, 2.00))

        orig_cost = (prompt_tokens / 1_000_000) * orig[0] + \
                    (completion_tokens / 1_000_000) * orig[1]
        new_cost = (prompt_tokens / 1_000_000) * new[0] + \
                   (completion_tokens / 1_000_000) * new[1]

        return {
            "original_model": original_model,
            "routed_model": new_model,
            "original_cost": round(orig_cost, 6),
            "new_cost": round(new_cost, 6),
            "savings": round(orig_cost - new_cost, 6),
            "savings_pct": round((1 - new_cost / max(orig_cost, 0.000001)) * 100, 1),
        }
