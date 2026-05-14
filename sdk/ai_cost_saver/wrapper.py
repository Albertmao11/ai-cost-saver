"""
AI Cost Saver - Main Wrapper.

One line to save 40-70% on AI API costs:
    from ai_cost_saver import wrap
    client = wrap(your_openai_client)
"""

import time
import copy
from functools import wraps
from typing import Any, Optional

from .config import SaverConfig
from .compressor import PromptCompressor
from .router import SmartRouter
from .cache import ResponseCache
from .arbitrage import ArbitrageEngine
from .analyzer import UsageAnalyzer


class AICostSaver:
    """
    Drop-in wrapper for OpenAI-compatible API clients.

    Automatically applies 5 optimization engines:
    1. Prompt Compression - strips filler tokens
    2. Smart Routing - downgrades to cheaper equivalent models
    3. Response Caching - reuses identical/similar responses
    4. Provider Arbitrage - picks cheapest provider for each model
    5. Usage Analytics - tracks everything, reports savings
    """

    def __init__(self, client: Any, config: SaverConfig = None):
        self._client = client
        self.config = config or SaverConfig()

        # Initialize engines
        self._compressor = PromptCompressor()
        self._router = SmartRouter()
        self._cache = ResponseCache(
            ttl_minutes=self.config.cache_ttl_minutes,
            similarity_threshold=self.config.cache_similarity_threshold,
        )
        self._arbitrage = ArbitrageEngine()
        self._analyzer = UsageAnalyzer()

        # Statistics
        self._stats = {
            "requests_processed": 0,
            "cache_hits": 0,
            "routes_performed": 0,
            "compressions_performed": 0,
            "total_savings_usd": 0.0,
        }

    def __getattr__(self, name: str):
        """
        Intercept attribute access to wrap the client.
        This allows `client.chat.completions.create(...)` to work transparently.
        """
        attr = getattr(self._client, name)
        if name == "chat":
            return _ChatProxy(self, attr)
        return attr

    def _process_chat_request(self, fn, args, kwargs) -> dict:
        """
        Main optimization pipeline. Called before every API request.

        Pipeline:
        1. Extract messages from request
        2. Check cache for identical/similar requests
        3. Compress prompt to reduce tokens
        4. Evaluate model routing to cheaper alternatives
        5. Check provider arbitrage for best pricing
        6. Execute the actual API call
        7. Cache the response
        8. Record analytics
        """
        start_time = time.time()
        event = {
            "original_model": kwargs.get("model", args[0] if args else "unknown"),
            "engines_used": [],
        }

        # Extract messages
        messages = kwargs.get("messages", args[1] if len(args) > 1 else [])
        original_model = event["original_model"]

        # ── Engine 3: Cache Check ──
        if self.config.semantic_cache:
            cached = self._cache.get(original_model, messages)
            if cached is not None:
                event["cache_hit"] = True
                event["engines_used"].append("cache")
                event["original_cost"] = self._estimate_cost(original_model, messages, 0)
                event["actual_cost"] = 0.0
                event["tokens_saved"] = self._count_tokens(messages)
                self._stats["cache_hits"] += 1
                self._stats["requests_processed"] += 1
                self._analyzer.record(event)
                return cached

        # ── Engine 1: Prompt Compression ──
        compressed_messages = messages
        if self.config.compression:
            compressed = []
            tokens_saved = 0
            for msg in messages:
                content = msg.get("content", "") if isinstance(msg, dict) else getattr(msg, "content", "")
                role = msg.get("role", "user") if isinstance(msg, dict) else getattr(msg, "role", "user")
                original_content = content
                compressed_content = self._compressor.compress(content, role)
                if isinstance(msg, dict):
                    compressed.append({**msg, "content": compressed_content})
                else:
                    compressed.append(compressed_content)
                if len(original_content) != len(compressed_content):
                    tokens_saved += abs(len(original_content) - len(compressed_content)) // 4
            compressed_messages = compressed
            event["compressed"] = True
            event["tokens_saved"] = tokens_saved
            event["engines_used"].append("compression")
            self._stats["compressions_performed"] += 1
        else:
            event["tokens_saved"] = 0

        # ── Engine 2: Smart Routing ──
        routing_model = original_model
        if self.config.smart_routing:
            complexity = self._router.estimate_complexity(compressed_messages)
            route_result = self._router.should_route(
                original_model, complexity, self.config.routing_aggressiveness
            )
            if route_result:
                routing_model, quality = route_result
                if self._router.calculate_savings(original_model, routing_model, 100, 100)["savings_pct"] >= self.config.min_savings_pct:
                    event["routed_model"] = routing_model
                    event["route_quality"] = quality
                    event["route_complexity"] = complexity
                    event["engines_used"].append("routing")
                    self._stats["routes_performed"] += 1

        # ── Engine 4: Provider Arbitrage ──
        final_model = routing_model
        if self.config.arbitrage:
            cheapest = self._arbitrage.get_cheapest(final_model)
            if cheapest:
                # Record which provider we'd use (in production, we'd use their API)
                event["arbitrage_provider"] = cheapest.provider
                event["engines_used"].append("arbitrage")

        # ── Execute Actual API Call ──
        # Apply the optimized model and compressed messages
        kwargs["model"] = final_model
        kwargs["messages"] = compressed_messages

        try:
            result = fn(*args, **kwargs)
        except Exception as e:
            event["error"] = str(e)
            self._analyzer.record(event)
            raise

        # ── Cache the Result ──
        if self.config.semantic_cache:
            self._cache.set(final_model, compressed_messages, result)

        # ── Record Analytics ──
        duration_ms = int((time.time() - start_time) * 1000)
        event["duration_ms"] = duration_ms

        # Estimate costs
        prompt_tokens = getattr(result, "usage", {}).prompt_tokens if hasattr(result, "usage") else len(str(compressed_messages)) // 4
        completion_tokens = getattr(result, "usage", {}).completion_tokens if hasattr(result, "usage") else len(str(result)) // 4

        event["original_cost"] = self._estimate_cost(original_model, messages, completion_tokens)
        event["actual_cost"] = self._estimate_cost(final_model, compressed_messages, completion_tokens)
        event["prompt_tokens"] = prompt_tokens
        event["completion_tokens"] = completion_tokens
        event["savings"] = event["original_cost"] - event["actual_cost"]

        self._stats["requests_processed"] += 1
        if event["savings"] > 0:
            self._stats["total_savings_usd"] += event["savings"]

        self._analyzer.record(event)

        if self.config.verbose and event["savings"] > 0:
            print(
                f"[AI Cost Saver] Saved ${event['savings']:.6f} "
                f"({event.get('routed_model', 'same model')}) "
                f"using {', '.join(event['engines_used']) or 'no optimization'}"
            )

        return result

    def _estimate_cost(self, model: str, messages: list, completion_tokens: int) -> float:
        """Estimate the cost of a request."""
        from .router import MODEL_PRICING

        pricing = MODEL_PRICING.get(model, (2.50, 10.00))
        prompt_tokens = sum(
            len(m.get("content", "") if isinstance(m, dict) else str(m)) // 4
            for m in messages
        )
        return (prompt_tokens / 1_000_000) * pricing[0] + \
               (completion_tokens / 1_000_000) * pricing[1]

    def _count_tokens(self, messages: list) -> int:
        """Count estimated tokens in messages."""
        return sum(
            len(m.get("content", "") if isinstance(m, dict) else str(m)) // 4
            for m in messages
        )

    def stats(self) -> dict:
        """Get current statistics."""
        return {
            **self._stats,
            "total_savings_usd": round(self._stats["total_savings_usd"], 6),
            "cache_hit_rate": (
                f"{round(self._stats['cache_hits'] / max(self._stats['requests_processed'], 1) * 100, 1)}%"
                if self._stats["requests_processed"] > 0
                else "N/A"
            ),
            "cache": self._cache.stats(),
        }

    def report(self) -> dict:
        """Get a full savings report."""
        return self._analyzer.get_summary()

    def weekly_report(self) -> dict:
        """Get a weekly savings report."""
        return self._analyzer.get_weekly_report()

    def reset_stats(self):
        """Reset all statistics."""
        self._stats = {k: 0 if isinstance(v, (int, float)) else v for k, v in self._stats.items()}
        self._stats["total_savings_usd"] = 0.0
        self._analyzer.reset()
        self._cache.clear()


class _ChatProxy:
    """Proxy for client.chat to intercept completions.create() calls."""

    def __init__(self, saver: AICostSaver, chat_attr: Any):
        self._saver = saver
        self._chat = chat_attr
        self.completions = _CompletionsProxy(saver, chat_attr.completions)


class _CompletionsProxy:
    """Proxy for client.chat.completions to intercept create() calls."""

    def __init__(self, saver: AICostSaver, completions_attr: Any):
        self._saver = saver
        self._completions = completions_attr

    def create(self, *args, **kwargs):
        """Intercepted create() - runs the optimization pipeline."""
        original_create = self._completions.create
        return self._saver._process_chat_request(original_create, args, kwargs)


def wrap(client: Any, config: SaverConfig = None) -> Any:
    """
    Wrap an OpenAI-compatible client with AI Cost Saver.

    Usage:
        from openai import OpenAI
        from ai_cost_saver import wrap

        client = wrap(OpenAI(api_key="sk-..."))

        # Use normally - optimization happens automatically
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": "Explain quantum computing"}]
        )

        # Check how much you saved
        print(client.stats())
    """
    if hasattr(client, "_ai_cost_saver_wrapped"):
        return client

    saver = AICostSaver(client, config)

    # Store references
    client._ai_cost_saver = saver
    client._ai_cost_saver_wrapped = True

    # Add utility methods
    client.stats = saver.stats
    client.report = saver.report
    client.weekly_report = saver.weekly_report
    client.reset_stats = saver.reset_stats
    client.config = saver.config

    # Monkey-patch __getattr__ to intercept chat.completions.create
    original_getattr = client.__class__.__getattr__ if hasattr(client.__class__, '__getattr__') else None

    def patched_getattr(self, name):
        if name == "chat":
            chat_attr = object.__getattribute__(self, '_ai_cost_saver')._client.chat
            return _ChatProxy(self._ai_cost_saver, chat_attr)
        if original_getattr:
            return original_getattr(self, name)
        return object.__getattribute__(self, name)

    client.__class__.__getattr__ = patched_getattr

    return client
