
"""ExpenseReporter: orchestrates FinanceHelper over A2A and writes a report."""

from __future__ import annotations

import os
import sys
from typing import Any

from strands import Agent, tool
from strands.agent.a2a_agent import A2AAgent
from strands.models.model import Model

from strands_a2a_demo.aws_config import (
    AwsConfigurationError,
    AwsSettings,
    create_bedrock_model,
    create_boto_session,
    load_aws_settings,
    validate_aws_session,
)

__all__ = [
    "SAMPLE_EXPENSES",
    "create_analyze_expenses_tool",
    "create_reporter_agent",
    "extract_agent_text",
    "main",
]


DEFAULT_FINANCE_AGENT_URL = "http://127.0.0.1:9001"
SAMPLE_EXPENSES = """\
Coffee: 5.50
Uber: 25.00
Restaurant: 40.00
Groceries: 65.00
"""


def extract_agent_text(result: Any) -> str:
    """Extract all text blocks from a Strands/A2A AgentResult."""

    message = getattr(result, "message", None)
    if not isinstance(message, dict):
        raise RuntimeError("FinanceHelper returned no A2A message.")
    text = "".join(
        block.get("text", "")
        for block in message.get("content", [])
        if isinstance(block, dict)
    ).strip()
    if not text:
        raise RuntimeError("FinanceHelper returned an A2A message without text content.")
    return text


def create_analyze_expenses_tool(remote_agent: A2AAgent):
    """Wrap the remote A2A agent as a Strands tool for ExpenseReporter."""

    @tool
    def analyze_expenses(expenses: str) -> str:
        """Send expense transactions to FinanceHelper over A2A.

        Args:
            expenses: Expense transactions to analyze.

        Returns:
            FinanceHelper's structured financial analysis.
        """

        result = remote_agent(
            "Analyze these expenses. Return the exact total, totals by category, and patterns.\n\n"
            f"{expenses}"
        )
        return extract_agent_text(result)

    return analyze_expenses


def create_reporter_agent(
    *,
    remote_agent: A2AAgent | None = None,
    model: Model | None = None,
    settings: AwsSettings | None = None,
) -> Agent:
    """Build ExpenseReporter with an A2A-backed analysis tool."""

    if remote_agent is None:
        endpoint = os.getenv("FINANCE_AGENT_URL", DEFAULT_FINANCE_AGENT_URL)
        remote_agent = A2AAgent(endpoint=endpoint, name="FinanceHelper")

    if model is None:
        settings = settings or load_aws_settings()
        session = create_boto_session(settings)
        validate_aws_session(session, settings)
        model = create_bedrock_model(settings, session=session)

    return Agent(
        name="ExpenseReporter",
        description="Creates expense reports using remote financial analysis over A2A.",
        model=model,
        system_prompt=(
            "You are an expense reporting assistant. You must call analyze_expenses exactly once "
            "for every request containing expense transactions; FinanceHelper is the source of "
            "truth for calculations. Then prepare a concise report that preserves the exact total, "
            "category totals, and patterns returned by FinanceHelper."
        ),
        tools=[create_analyze_expenses_tool(remote_agent)],
        callback_handler=None,
    )


def main() -> int:
    try:
        reporter = create_reporter_agent()
        response = reporter(
            "Generate a financial report for these expenses:\n\n"
            f"{SAMPLE_EXPENSES}"
        )
    except AwsConfigurationError as exc:
        print(f"ExpenseReporter could not authenticate with AWS: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"ExpenseReporter failed: {exc}", file=sys.stderr)
        return 1

    print(response)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
