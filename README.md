# Finance & Customer Service Ops Agent

> **Track 3: Agents for Finance Operations & Customer Service**
> Resolve customer complaints, fight fraud, read invoices, and more.

## Architecture

```
              ┌─────────────────────────┐
              │   Streamlit Dashboard    │
              └────────────┬────────────┘
                           │
              ┌────────────▼────────────┐
              │  LLM (via OpenRouter)    │
              │  Qwen 3.6 / Claude /    │
              │  Subconscious TIM       │
              │  ── tool-use loop ──    │
              └────────────┬────────────┘
                           │ decides which tools to call
         ┌─────────┬──────┼──────┬──────────┐
         ▼         ▼      ▼      ▼          ▼
    ┌─────────┐ ┌──────┐ ┌────┐ ┌────────┐ ┌───────┐
    │extract  │ │query │ │val-│ │classify│ │invest-│
    │invoice  │ │vendor│ │idate│ │complnt│ │igate  │
    └─────────┘ └──────┘ └────┘ └────────┘ └───────┘
         └─────────┴──────┴──────┴──────────┘
                           │
                  ┌────────▼────────┐
                  │  In-Memory DB   │
                  └─────────────────┘
```

**Everything runs in one Python process.** No separate server needed.
The LLM decides which tools to call via OpenAI-compatible function calling.

## Swap Providers in One Line

```bash
# (practice): OpenRouter + Qwen
PROVIDER=openrouter MODEL=qwen/qwen3.6-27b

# Hackathon day: Subconscious (use their credits)
PROVIDER=subconscious MODEL=subconscious/tim-qwen3.6-27b

# if Claude access:
PROVIDER=openrouter MODEL=anthropic/claude-sonnet-4
```

All three use the same OpenAI-compatible SDK. Zero code changes.

## Quick Start

```bash
pip install -r requirements.txt

# Copy and fill in your key
cp .env.example .env
# Edit .env → set OPENROUTER_API_KEY

# Terminal mode
python agent.py                  # process a clean invoice
python agent.py --complaint      # handle a fraud complaint
python agent.py --fraud          # full demo: fraud invoice → complaint

# Streamlit dashboard
streamlit run dashboard.py
```

## File Structure

```
├── config.py              # Provider/model config (OpenRouter, Subconscious, Anthropic)
├── models.py              # Pydantic schemas (Invoice, Vendor, Ticket, etc.)
├── database.py            # In-memory store with 5 seeded vendors
├── tools.py               # 11 tool implementations (pure functions)
├── tool_definitions.py    # OpenAI-format tool schemas
├── agent.py               # Agentic loop (works with any OpenAI-compatible API)
├── dashboard.py           # Streamlit UI with 4 tabs
├── .env.example           # All config options documented
├── requirements.txt
└── sample_invoices/
    ├── invoice_001.json        # Clean — passes validation
    ├── invoice_002.json        # Suspicious — medium flags
    └── invoice_003_fraud.json  # Fraud — multiple red flags
```

## 11 Tools

**Finance:** extract_invoice, query_vendor, validate_invoice, flag_anomaly, queue_payment
**Customer Service:** classify_complaint, create_support_ticket, investigate_fraud, resolve_ticket, escalate_ticket
**Dashboard:** get_dashboard

## Demo Script

1. **Tab 1** — Process the clean invoice → agent extracts, validates, pays ✅
2. **Tab 1** — Process the fraud invoice → agent flags anomalies 🚩
3. **Tab 2** — Handle the fraud complaint → agent investigates, escalates ⬆️
4. **Tab 3** — Combined scenario (showstopper): fraud invoice + complaint cross-referenced
5. **Tab 4** — Dashboard shows all processed data in one view