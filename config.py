"""Config — supports OpenRouter, Anthropic, or Bedrock.

OpenRouter is the default since it gives access to Qwen, Claude, GPT, etc.
through one API key + OpenAI-compatible SDK.

Provider swap is one env var change.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ── Provider Selection ─────────────────────────────────────────────────────
# "openrouter" (default) — uses OpenAI SDK pointed at OpenRouter
# "anthropic"            — uses Anthropic SDK directly
# "subconscious"         — uses OpenAI SDK pointed at Subconscious (for hackathon day)

PROVIDER = os.getenv("PROVIDER", "openrouter")

# ── API Keys ───────────────────────────────────────────────────────────────
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
SUBCONSCIOUS_API_KEY = os.getenv("SUBCONSCIOUS_API_KEY", "")

# ── Model Selection ────────────────────────────────────────────────────────
# Good OpenRouter options with tool calling support:
#   "qwen/qwen3.6-27b"          — $0.30/$3.20 per M tokens, great for agentic tasks
#   "qwen/qwen3.6-plus"         — $0.33/$1.95 per M tokens, strong agentic coding
#   "qwen/qwen3.5-plus-20260420"— $0.30/$1.80 per M tokens, solid all-around
#   "deepseek/deepseek-v4-flash" — cheap and fast
#   "anthropic/claude-sonnet-4"  — if you want Claude via OpenRouter
#   "openrouter/free"            — free but inconsistent (rotating models)

MODEL = os.getenv("MODEL", "qwen/qwen3.6-27b")
MAX_TOKENS = int(os.getenv("MAX_TOKENS", "4096"))


def get_client():
    """Return the appropriate client based on provider."""

    if PROVIDER == "openrouter":
        from openai import OpenAI
        return OpenAI(
            api_key=OPENROUTER_API_KEY,
            base_url="https://openrouter.ai/api/v1",
        )

    elif PROVIDER == "subconscious":
        # Subconscious is also OpenAI-compatible
        from openai import OpenAI
        return OpenAI(
            api_key=SUBCONSCIOUS_API_KEY,
            base_url="https://api.subconscious.dev/v1",
        )

    elif PROVIDER == "anthropic":
        from anthropic import Anthropic
        return Anthropic(api_key=ANTHROPIC_API_KEY)

    else:
        raise ValueError(f"Unknown provider: {PROVIDER}")