"""
Engine 5: Usage Analyzer.
Tracks all API calls, measures savings, and generates reports.
"""

import time
from collections import defaultdict
from typing import Dict, List


class UsageAnalyzer:
    """Tracks and analyzes API usage and savings."""

    def __init__(self):
        self.requests: List[dict] = []
        self._start_time = time.time()

    def record(self, event: dict):
        """Record an API event."""
        event["timestamp"] = time.time()
        self.requests.append(event)

        # Keep last 10,000 entries
        if len(self.requests) > 10000:
            self.requests = self.requests[-5000:]

    def get_summary(self) -> dict:
        """Get a summary of all tracked usage."""
        if not self.requests:
            return {"status": "no_data", "message": "No requests recorded yet."}

        total_requests = len(self.requests)
        cached_hits = sum(1 for r in self.requests if r.get("cache_hit"))
        routed = sum(1 for r in self.requests if r.get("routed_model"))
        compressed = sum(1 for r in self.requests if r.get("compressed"))

        total_orig_cost = sum(r.get("original_cost", 0) for r in self.requests)
        total_actual_cost = sum(r.get("actual_cost", 0) for r in self.requests)
        total_savings = total_orig_cost - total_actual_cost
        savings_pct = round(total_savings / max(total_orig_cost, 0.000001) * 100, 1)

        total_prompt_tokens = sum(r.get("prompt_tokens", 0) for r in self.requests)
        total_completion_tokens = sum(r.get("completion_tokens", 0) for r in self.requests)
        tokens_saved = sum(r.get("tokens_saved", 0) for r in self.requests)

        # Per-model breakdown
        by_model = defaultdict(lambda: {"requests": 0, "savings": 0.0, "original_cost": 0.0})
        for r in self.requests:
            model = r.get("original_model", "unknown")
            by_model[model]["requests"] += 1
            by_model[model]["savings"] += r.get("original_cost", 0) - r.get("actual_cost", 0)
            by_model[model]["original_cost"] += r.get("original_cost", 0)

        model_breakdown = []
        for model, data in by_model.items():
            model_savings_pct = round(
                data["savings"] / max(data["original_cost"], 0.000001) * 100, 1
            )
            model_breakdown.append({
                "model": model,
                "requests": data["requests"],
                "original_cost": round(data["original_cost"], 4),
                "savings": round(data["savings"], 4),
                "savings_pct": model_savings_pct,
            })

        # Sort by savings descending
        model_breakdown.sort(key=lambda x: x["savings"], reverse=True)

        uptime_seconds = time.time() - self._start_time

        return {
            "period": f"{uptime_seconds / 3600:.1f} hours",
            "total_requests": total_requests,
            "total_tokens": {
                "prompt": total_prompt_tokens,
                "completion": total_completion_tokens,
                "total": total_prompt_tokens + total_completion_tokens,
            },
            "cost": {
                "original": round(total_orig_cost, 4),
                "actual": round(total_actual_cost, 4),
                "savings": round(total_savings, 4),
                "savings_pct": savings_pct,
            },
            "optimizations": {
                "cache_hits": cached_hits,
                "cache_hit_rate": f"{round(cached_hits / max(total_requests, 1) * 100, 1)}%",
                "model_routes": routed,
                "compressions": compressed,
                "tokens_saved_by_compression": tokens_saved,
            },
            "by_model": model_breakdown[:10],
        }

    def get_weekly_report(self) -> dict:
        """Generate a weekly savings report."""
        summary = self.get_summary()
        if summary.get("status") == "no_data":
            return summary

        savings = summary["cost"]["savings"]
        annual_projection = savings * 52  # Rough annual projection

        return {
            **summary,
            "report_type": "weekly",
            "projected_annual_savings": round(annual_projection, 2),
            "recommendation": (
                f"Great! You saved ${savings:.2f} this week. "
                f"That's ~${annual_projection:.2f} per year. "
                "Consider increasing routing aggressiveness for even more savings."
                if savings > 0
                else "No savings recorded yet. Make some API calls to see results."
            ),
        }

    def reset(self):
        """Reset all tracking data."""
        self.requests.clear()
        self._start_time = time.time()
