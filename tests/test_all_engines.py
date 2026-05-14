"""
Comprehensive self-test suite for AI Cost Saver.
Tests all 5 engines, all supported models, and edge cases.
"""

import sys
import os
import json
import time
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "sdk"))

from ai_cost_saver.config import SaverConfig
from ai_cost_saver.compressor import PromptCompressor
from ai_cost_saver.router import SmartRouter, MODEL_EQUIVALENTS, MODEL_PRICING
from ai_cost_saver.cache import ResponseCache
from ai_cost_saver.arbitrage import ArbitrageEngine
from ai_cost_saver.analyzer import UsageAnalyzer


class TestSuite:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []

    def check(self, name: str, condition: bool, detail: str = ""):
        if condition:
            self.passed += 1
            print(f"  [PASS] {name}")
        else:
            self.failed += 1
            self.errors.append((name, detail))
            print(f"  [FAIL] {name} - {detail}")

    def summary(self):
        total = self.passed + self.failed
        print(f"\n{'=' * 60}")
        print(f"  Results: {self.passed}/{total} passed, {self.failed} failed")
        if self.errors:
            print(f"\n  Failures:")
            for name, detail in self.errors:
                print(f"    - {name}: {detail}")
        print(f"{'=' * 60}")
        return self.failed == 0


# ── Round 1: Prompt Compression ──
def test_compression():
    print("\n" + "=" * 60)
    print("  ROUND 1: Prompt Compression Engine")
    print("=" * 60)

    t = TestSuite()
    c = PromptCompressor()

    # Test filler stripping
    original = "Please could you kindly explain what quantum computing is? Thank you very much!"
    compressed = c.compress(original, "user")
    t.check("Strips filler phrases", len(compressed) < len(original),
            f"Original: {len(original)} chars, Compressed: {len(compressed)} chars")
    t.check("Keeps core meaning", "quantum computing" in compressed.lower())

    # Test system prompt compression
    long_system = (
        "You are an experienced and professional AI assistant with years of experience "
        "and extensive knowledge in software engineering. You are skilled at writing code, "
        "debugging issues, and explaining technical concepts clearly. "
        "Always provide thorough, well-documented responses with examples when appropriate. "
        "Be polite, helpful, and professional at all times. "
        "If you're unsure about something, acknowledge it and suggest alternatives."
    ) * 3  # Make it really long

    comp_system = c.compress(long_system, "system")
    t.check("Compresses long system prompts", len(comp_system) < len(long_system),
            f"Original: {len(long_system)}, Compressed: {len(comp_system)}")

    # Test no-op on short content
    short = "Hello"
    comp = c.compress(short, "user")
    t.check("Does not break short content", len(comp) > 0)

    # Test assistant messages pass through
    assistant_msg = "The answer is 42. This is the meaning of life."
    comp = c.compress(assistant_msg, "assistant")
    t.check("Passes through assistant messages", comp == assistant_msg)

    return t


# ── Round 2: Smart Router ──
def test_router():
    print("\n" + "=" * 60)
    print("  ROUND 2: Smart Model Router")
    print("=" * 60)

    t = TestSuite()
    r = SmartRouter()

    # Test all international models have equivalents
    all_models = [
        "gpt-4.1", "gpt-4o", "gpt-4o-mini", "o3",
        "claude-opus-4-7", "claude-sonnet-4-6", "claude-haiku-4-5",
        "gemini-2.5-pro", "gemini-2.5-flash",
        "deepseek-v4-pro", "deepseek-v3.1",
    ]

    for model in all_models:
        alternatives = r.get_alternatives(model)
        t.check(f"Has alternatives for {model}", len(alternatives) > 0,
                f"Found {len(alternatives)} alternatives")

    # Test complexity estimation
    simple_msgs = [{"role": "user", "content": "translate hello to Spanish"}]
    complex_msgs = [{"role": "user", "content": "design a distributed system architecture for real-time video processing with fault tolerance and implement the code"}]

    simple_score = r.estimate_complexity(simple_msgs)
    complex_score = r.estimate_complexity(complex_msgs)
    t.check("Simple tasks score lower", simple_score < complex_score,
            f"Simple: {simple_score}, Complex: {complex_score}")

    # Test routing decision
    route_result = r.should_route("gpt-4o", 0.2, aggressiveness=0.7)
    t.check("Routes simple GPT-4o tasks to cheaper model", route_result is not None)

    route_result_hard = r.should_route("gpt-4o", 0.95, aggressiveness=0.3)
    t.check("Keeps complex tasks on original model", route_result_hard is None)

    # Test all models have pricing info
    for model in all_models:
        has_price = model in MODEL_PRICING
        t.check(f"Pricing exists for {model}", has_price)

    return t


# ── Round 3: Response Cache ──
def test_cache():
    print("\n" + "=" * 60)
    print("  ROUND 3: Semantic Response Cache")
    print("=" * 60)

    t = TestSuite()
    cache = ResponseCache(max_entries=100, ttl_minutes=30)

    # Test exact match
    messages = [{"role": "user", "content": "What is the capital of France?"}]
    response = {"choices": [{"message": {"content": "Paris"}}]}

    cache.set("gpt-4o", messages, response)
    cached = cache.get("gpt-4o", messages)
    t.check("Exact cache hit", cached is not None)
    t.check("Correct cached response", cached == response)

    # Test cache miss on different query
    diff_messages = [{"role": "user", "content": "What is the capital of Germany?"}]
    miss = cache.get("gpt-4o", diff_messages)
    t.check("Cache miss on different query", miss is None)

    # Test get/set cycle
    for i in range(5):
        msgs = [{"role": "user", "content": f"Test query {i}"}]
        resp = {"content": f"Response {i}"}
        cache.set("gpt-4o", msgs, resp)

    for i in range(5):
        msgs = [{"role": "user", "content": f"Test query {i}"}]
        retrieved = cache.get("gpt-4o", msgs)
        t.check(f"Set/get cycle #{i}", retrieved == {"content": f"Response {i}"})

    # Test stats
    stats = cache.stats()
    t.check("Cache tracks entries", stats["exact_entries"] > 0)

    # Test clear
    cache.clear()
    stats = cache.stats()
    t.check("Cache clears", stats["exact_entries"] == 0)

    return t


# ── Round 4: Provider Arbitrage ──
def test_arbitrage():
    print("\n" + "=" * 60)
    print("  ROUND 4: Provider Arbitrage Engine")
    print("=" * 60)

    t = TestSuite()
    a = ArbitrageEngine()

    # Test all supported models
    models = a.get_supported_models()
    t.check("Has supported models", len(models) > 10, f"Found {len(models)} models")

    # Test cheapest quote
    for model in ["gpt-4o", "claude-sonnet-4-6", "gemini-2.5-pro", "deepseek-v4-pro", "qwen3-max"]:
        cheapest = a.get_cheapest(model)
        t.check(f"Cheapest quote for {model}", cheapest is not None,
                f"From {cheapest.provider if cheapest else 'N/A'}")

    # Test multi-provider comparison
    quotes = a.get_all_quotes("claude-sonnet-4-6")
    t.check("Claude Sonnet available from multiple providers", len(quotes) >= 2,
            f"Found {len(quotes)} providers")

    # Test compare across models
    comparison = a.compare_models(["gpt-4o", "deepseek-v4-pro", "qwen3-max", "gpt-4o-mini"])
    t.check("Cross-model comparison works", len(comparison) == 4)

    # Verify pricing order
    if len(comparison) >= 3:
        # qwen3 should be cheaper than gpt-4o
        qwen_prices = [x for x in comparison if "qwen" in x["model"].lower()]
        gpt_prices = [x for x in comparison if "gpt" in x["model"].lower()]
        if qwen_prices and gpt_prices:
            qwen_avg = qwen_prices[0]["input_price"] + qwen_prices[0]["output_price"]
            gpt_avg = gpt_prices[0]["input_price"] + gpt_prices[0]["output_price"]
            t.check("Qwen is cheaper than GPT", qwen_avg < gpt_avg)

    return t


# ── Round 5: Usage Analyzer ──
def test_analyzer():
    print("\n" + "=" * 60)
    print("  ROUND 5: Usage Analyzer & Reporting")
    print("=" * 60)

    t = TestSuite()
    a = UsageAnalyzer()

    # Simulate requests
    models = ["gpt-4o", "gpt-4o", "deepseek-v4-pro", "claude-sonnet-4-6", "qwen3-max"]
    for i, model in enumerate(models):
        is_cached = i == 1  # Second GPT-4o request is cached
        is_routed = i == 2  # Third request is routed

        a.record({
            "original_model": model,
            "routed_model": "deepseek-v4-pro" if is_routed else None,
            "cache_hit": is_cached,
            "compressed": not is_cached,
            "prompt_tokens": 500,
            "completion_tokens": 200,
            "original_cost": 0.005 if "gpt" in model else 0.002,
            "actual_cost": 0.0 if is_cached else 0.001,
            "tokens_saved": 150 if not is_cached else 500,
        })

    # Get summary
    summary = a.get_summary()
    t.check("Summary generated", summary["status"] != "no_data" if "status" in summary else True)
    t.check("Tracks total requests", summary["total_requests"] == 5)
    t.check("Tracks cache hits", summary["optimizations"]["cache_hits"] == 1)
    t.check("Tracks savings", summary["cost"]["savings"] > 0)

    # Weekly report
    weekly = a.get_weekly_report()
    t.check("Weekly report generated", "report_type" in weekly)

    # Test empty state
    fresh = UsageAnalyzer()
    empty_summary = fresh.get_summary()
    t.check("Empty analyzer returns gracefully", empty_summary["status"] == "no_data")

    return t


# ── Round 6: All International Models Coverage ──
def test_model_coverage():
    print("\n" + "=" * 60)
    print("  ROUND 6: International Model Coverage")
    print("=" * 60)

    t = TestSuite()

    # Every major provider must have at least one model
    required_providers = {
        "OpenAI": ["gpt-4.1", "gpt-4o", "gpt-4o-mini", "o3", "o4-mini"],
        "Anthropic": ["claude-opus-4-7", "claude-sonnet-4-6", "claude-haiku-4-5"],
        "Google": ["gemini-2.5-pro", "gemini-2.5-flash"],
        "DeepSeek": ["deepseek-v4-pro", "deepseek-v3.1", "deepseek-r1-0528"],
        "xAI": ["grok-3", "grok-3-mini"],
        "Meta": ["llama-4-maverick", "llama-4-scout"],
        "Mistral": ["mistral-large-2"],
        "Qwen": ["qwen3-235b", "qwen3-max", "qwen3-plus", "qwen3-turbo"],
        "GLM": ["glm-4.5-plus", "glm-4.5-flash", "glm-4.5-air"],
        "Kimi": ["kimi-k2", "kimi-latest"],
        "ERNIE": ["ernie-4.5-turbo", "ernie-4.5-8k"],
        "Spark": ["spark-v4-ultra", "spark-v4-pro"],
        "MiniMax": ["minimax-m1"],
        "StepFun": ["step-3", "step-3-mini"],
        "Yi": ["yi-lightning-v2"],
        "Reka": ["reka-core"],
    }

    all_router_models = set(MODEL_EQUIVALENTS.keys())
    all_pricing_models = set(MODEL_PRICING.keys())

    for provider, models in required_providers.items():
        for model in models:
            in_router = model in all_router_models
            in_pricing = model in all_pricing_models
            t.check(f"{provider}/{model} in router", in_router)
            t.check(f"{provider}/{model} has pricing", in_pricing)

    return t


def main():
    print("╔══════════════════════════════════════════════╗")
    print("║     AI Cost Saver - Self Test Suite          ║")
    print("║     Testing all engines & all models         ║")
    print("╚══════════════════════════════════════════════╝")

    all_passed = True

    for test_fn in [
        test_compression,
        test_router,
        test_cache,
        test_arbitrage,
        test_analyzer,
        test_model_coverage,
    ]:
        result = test_fn()
        all_passed = all_passed and result.summary()

    print(f"\n{'╔' + '═' * 48 + '╗'}")
    if all_passed:
        print(f"  ║  ALL TESTS PASSED - Ready for Production    ║")
    else:
        print(f"  ║  SOME TESTS FAILED - Review above           ║")
    print(f"  ╚{'═' * 48}╝")

    return 0 if all_passed else 1


if __name__ == "__main__":
    exit(main())
