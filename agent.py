""" The loop
Send user message + tool definition to model
If model returns tools calls, execute each of the tools and collect results
Send tool results back as role="tool" messages
Repeat until final text response"""

import json
from config import get_client, MODEL, MAX_TOKENS, PROVIDER
from tool_definitions import TOOLS_OPENAI
from tools import execute_tool

SYSTEM_PROMPT = """You are a Finance Operations & Customer Service Agent. You handle two types of work:

## INVOICE PROCESSING
When given an invoice:
1. EXTRACT: Use extract_invoice to parse raw data into structured fields.
2. LOOKUP: Use query_vendor to find the vendor in our database.
3. VALIDATE: Use validate_invoice to check for anomalies.
4. ACT:
   - If risk_score < 0.2 → queue_payment to schedule payment.
   - If risk_score >= 0.2 → flag_anomaly for each issue, explain why.

## CUSTOMER COMPLAINTS
When given a complaint:
1. CLASSIFY: Use classify_complaint to store and extract key details.
2. TICKET: Use create_support_ticket with appropriate category and priority.
3. INVESTIGATE: If fraud-related, use investigate_fraud to cross-reference data.
4. RESOLVE or ESCALATE:
   - Simple issues → resolve_ticket with actions taken.
   - Fraud or high-value → escalate_ticket to a human specialist.

## COMBINED SCENARIOS
A complaint may reference an invoice. Investigate BOTH sides to build a complete picture.

Always explain your reasoning. Be specific about findings and actions."""


def run_agent(user_message: str, verbose: bool = True) -> dict:
    """
    Returns dict with 'response', 'tool_calls', and 'turns'.
    """
    client = get_client()
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]
    tool_call_log = []
    turns = 0
    max_turns = 10

    while turns < max_turns:
        turns += 1
        if verbose:
            print(f"\n--- Turn {turns} ---")

        response = client.chat.completions.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            messages=messages,
            tools=TOOLS_OPENAI,
            tool_choice="auto",
        )

        choice = response.choices[0]
        message = choice.message

        # Add assistant message to history
        messages.append(message)

        # Check if model wants to call tools
        if message.tool_calls:
            for tc in message.tool_calls:
                tool_name = tc.function.name
                try:
                    tool_args = json.loads(tc.function.arguments)
                except json.JSONDecodeError:
                    tool_args = {}

                if verbose:
                    print(f"  🔧 {tool_name}({json.dumps(tool_args)[:150]}...)")

                result = execute_tool(tool_name, tool_args)

                if verbose:
                    print(f"     → {json.dumps(result)[:200]}...")

                tool_call_log.append({
                    "turn": turns,
                    "tool": tool_name,
                    "args": tool_args,
                    "result": result,
                })

                # Add tool result to message history
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(result),
                })
        else:
            # No tool calls — model gave final answer
            final_text = message.content or ""
            if verbose:
                print(f"\n--- Done ({turns} turns, {len(tool_call_log)} tool calls) ---")
                print(final_text)

            return {
                "response": final_text,
                "tool_calls": tool_call_log,
                "turns": turns,
            }

    return {
        "response": "Hit max turns.",
        "tool_calls": tool_call_log,
        "turns": turns,
    }


def run_agent_streaming(user_message: str):
    """Generator that yields events for the Streamlit dashboard."""
    client = get_client()
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]
    turns = 0
    max_turns = 10

    while turns < max_turns:
        turns += 1
        yield {"type": "turn_start", "turn": turns}

        response = client.chat.completions.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            messages=messages,
            tools=TOOLS_OPENAI,
            tool_choice="auto",
        )

        choice = response.choices[0]
        message = choice.message
        messages.append(message)

        if message.tool_calls:
            for tc in message.tool_calls:
                tool_name = tc.function.name
                try:
                    tool_args = json.loads(tc.function.arguments)
                except json.JSONDecodeError:
                    tool_args = {}

                yield {"type": "tool_call", "tool": tool_name, "args": tool_args}

                result = execute_tool(tool_name, tool_args)

                yield {"type": "tool_result", "tool": tool_name, "result": result}

                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(result),
                })
        else:
            final_text = message.content or ""
            yield {"type": "final_response", "text": final_text, "turns": turns}
            return

    yield {"type": "max_turns", "turns": turns}


# ── CLI ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--complaint":
        complaint = """
        Customer: Sarah Chen (s.chen@bigcorp.com)
        Subject: Unauthorized invoice — possible fraud

        I discovered invoice INV-X-99201 from 'Premium Consulting Partners LLC'
        for $25,000 on our account. Nobody authorized this vendor or purchase.
        Please investigate immediately and freeze any payment.
        """
        run_agent(f"Handle this customer complaint:\n{complaint}")

    elif len(sys.argv) > 1 and sys.argv[1] == "--fraud":
        # Combined: process fraud invoice first, then complaint
        with open("sample_invoices/invoice_003_fraud.json") as f:
            fraud = f.read()
        print("=== STEP 1: Processing fraud invoice ===")
        run_agent(f"Process this invoice:\n{fraud}")

        print("\n\n=== STEP 2: Customer complaint about same invoice ===")
        complaint = """
        Customer: Sarah Chen (s.chen@bigcorp.com)
        Subject: Unauthorized invoice — possible fraud

        I discovered invoice INV-X-99201 from 'Premium Consulting Partners LLC'
        for $25,000. Nobody authorized this. Investigate and freeze payment.
        """
        run_agent(f"Handle this customer complaint:\n{complaint}")

    else:
        # Default: process a clean invoice
        sample = json.dumps({
            "invoice_number": "INV-2024-0892",
            "vendor_name": "Acme Office Supplies",
            "issue_date": "2024-11-15",
            "due_date": "2024-12-15",
            "line_items": [
                {"description": "Printer Paper", "quantity": 10, "unit_price": 45.00, "total": 450.00},
                {"description": "Toner Cartridges", "quantity": 4, "unit_price": 89.99, "total": 359.96},
            ],
            "subtotal": 809.96, "tax": 56.70, "total_amount": 866.66,
            "po_number": "PO-2024-1234",
        })
        run_agent(f"Process this invoice:\n{sample}")