# AI Cost Saver

**One line to save 60% on AI API costs.**

Drop-in wrapper for OpenAI-compatible APIs. Automatically applies 5 optimization engines. No data leaves your machine.

```python
from openai import OpenAI
from ai_cost_saver import wrap

client = wrap(OpenAI(api_key="sk-..."))

# Use normally — savings happen automatically
response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Explain quantum computing"}]
)

# Check your savings
print(client.stats())
# {'cache_hits': 12, 'routes_performed': 34, 'total_savings_usd': 0.0234}
```

## How It Works

Five optimization engines run transparently before every API call:

| Engine | What It Does | Typical Savings |
|---|---|---|
| **Prompt Compression** | Strips filler words from prompts | 15-30% |
| **Smart Routing** | Downgrades to cheaper equivalent models | 30-80% |
| **Response Caching** | Reuses identical/similar responses | 20-40% |
| **Provider Arbitrage** | Picks the cheapest provider | 10-25% |
| **Usage Analytics** | Tracks everything, reports savings | Visibility |

## Supported Models

All major international and Chinese models — 50+ models across 17 providers:

**Global:** GPT-4.1, GPT-4o, o3, o4-mini · Claude Opus 4.7, Sonnet 4.6, Haiku 4.5 · Gemini 2.5 Pro/Flash · DeepSeek V4 Pro, V3.1, R1 · Grok-3 · Llama 4 Maverick/Scout · Mistral Large 2 · Reka Core

**Chinese:** Qwen3-235b/Max/Plus/Turbo · GLM-4.5 Plus/Flash/Air · Kimi K2 · ERNIE 4.5 Turbo/8K · Spark V4 Ultra/Pro · MiniMax M1 · Step-3 · Yi Lightning V2

## Installation

```bash
pip install ai-cost-saver
```

## Configuration

```python
from ai_cost_saver import wrap, SaverConfig

config = SaverConfig(
    compression=True,        # Strip filler tokens
    smart_routing=True,       # Route to cheaper models
    semantic_cache=True,      # Cache similar responses
    arbitrage=True,           # Pick cheapest provider
    routing_aggressiveness=0.7,  # 0=conservative, 1=aggressive
    min_savings_pct=20.0,     # Minimum savings before switching
    verbose=True,             # Print savings to stdout
)

client = wrap(openai_client, config)
```

## Privacy & Security

- **All processing happens locally.** Prompts never leave your machine before reaching the API provider.
- **Your API keys are never stored or transmitted.**
- **No cloud dependency.** Caching is local (in-memory or on-disk).
- **Open source.** MIT license. Audit every line.

## Business Model

The SDK is **free and open source** (MIT). We offer an optional cloud dashboard for teams:

| Plan | Price | Features |
|---|---|---|
| **Open Source** | Free | All 5 engines, local caching, CLI stats |
| **Pro** | $99/month | Cloud dashboard, team analytics, shared cache |
| **Enterprise** | $499/month | Custom routing rules, priority support, SLA |

## Why Not Just Use Cheaper Models?

You should. But "just use cheaper models" is harder than it sounds:

- Which cheaper model is equivalent? (We map 50+ models)
- When is it safe to downgrade? (We estimate complexity)
- What about response caching? (We cache semantically similar requests)
- How much did you save? (We track every dollar)

AI Cost Saver automates all of this. One line.

## Comparison

| | AI Cost Saver | CodeContext | LLM Cost Optimizer | TokenSense |
|---|---|---|---|---|
| Prompt compression | ✅ | ✅ | ❌ | ❌ |
| Model routing | ✅ | ❌ | ❌ (manual) | ❌ |
| Semantic cache | ✅ | ❌ | ❌ | ❌ |
| Provider arbitrage | ✅ | ❌ | ❌ | ❌ |
| Usage analytics | ✅ | ❌ | ✅ | ✅ |
| Open source | ✅ | ✅ | ✅ | ✅ |
| Enterprise SDK | ✅ | ❌ | ❌ | ❌ |
| Chinese model support | ✅ Full | ❌ | ❌ | ❌ |

## Contributing

```bash
git clone https://github.com/oneai-hub/ai-cost-saver
cd ai-cost-saver
pip install -e ".[dev]"
python tests/test_all_engines.py
```

## License

MIT © 2026 AI Cost Saver
