"""Configuration for AI Cost Saver."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class SaverConfig:
    # Which engines to enable
    compression: bool = True        # Strip boilerplate from prompts
    smart_routing: bool = True      # Route to cheaper equivalent models
    semantic_cache: bool = True     # Cache and reuse similar responses
    arbitrage: bool = True          # Compare providers, pick cheapest
    batching: bool = True           # Queue and batch non-urgent requests

    # Cache settings
    cache_ttl_minutes: int = 30
    cache_similarity_threshold: float = 0.85

    # Routing aggressiveness (higher = more savings, lower quality risk)
    routing_aggressiveness: float = 0.7  # 0.0 = conservative, 1.0 = aggressive

    # Minimum savings threshold before switching models
    min_savings_pct: float = 20.0

    # Maximum price multiplier we'll ever charge (safety floor for costs)
    max_price_multiplier: float = 2.0

    # Where to store cache (None = in-memory only)
    cache_dir: Optional[str] = None

    # Dashboard endpoint (None = local tracking only)
    dashboard_url: Optional[str] = None

    # API key for dashboard
    dashboard_api_key: Optional[str] = None

    # Track usage locally
    track_usage: bool = True

    # Log savings (prints to stdout)
    verbose: bool = False
