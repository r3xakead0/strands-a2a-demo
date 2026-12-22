
"""FinanceHelper: a Strands agent exposed through the A2A protocol."""

from __future__ import annotations

import os
import sys
from collections.abc import Callable

from a2a.types import AgentSkill
from strands import Agent
from strands.models.model import Model
from strands.multiagent.a2a import A2AServer

from strands_a2a_demo.aws_config import (
    AwsConfigurationError,
    AwsSettings,
    create_bedrock_model,
    create_boto_session,
    load_aws_settings,
    validate_aws_session,
)
from strands_a2a_demo.financial_tools import analyze_expense_data, calculate_total

__all__ = ["create_finance_agent", "create_finance_server", "main"]


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 9001


FINANCE_SKILLS = [
    AgentSkill(
        id="analyze-expenses",
        name="Analyze expenses",
        description="Calculate totals, group expenses by category, and identify spending patterns.",
        tags=["finance", "expenses", "analysis"],
        examples=["Analyze Coffee: 5.50 and Uber: 25.00"],
        inputModes=["text"],
        outputModes=["text"],
    )
]


def create_finance_agent(model: Model) -> Agent:
    """Build an isolated FinanceHelper agent for one A2A conversation."""

    return Agent(
        name="FinanceHelper",
        description=(
            "Financial analysis agent that calculates totals, groups expenses by category, "
            "and identifies spending patterns."
        ),
        model=model,
        system_prompt=(
            "You are a financial analysis specialist. Always call analyze_expense_data when "
            "the request contains expense transactions. Use calculate_total for any additional "
            "arithmetic. Preserve exact monetary values from the tool result and return a clear, "
            "structured analysis with total, categories, and notable patterns."
        ),
        tools=[analyze_expense_data, calculate_total],
        callback_handler=None,
    )


def create_finance_server(
    *,
    settings: AwsSettings | None = None,
    model_factory: Callable[[], Model] | None = None,
    host: str | None = None,
    port: int | None = None,
    public_url: str | None = None,
) -> A2AServer:
    """Create the A2A server; production validates AWS once before serving."""

    resolved_host = host or os.getenv("FINANCE_AGENT_HOST", DEFAULT_HOST)
    resolved_port = port or int(os.getenv("FINANCE_AGENT_PORT", str(DEFAULT_PORT)))
    resolved_public_url = public_url or os.getenv("FINANCE_AGENT_PUBLIC_URL")

    if model_factory is None:
        settings = settings or load_aws_settings()
        session = create_boto_session(settings)
        validate_aws_session(session, settings)
        shared_model = create_bedrock_model(settings, session=session)
        model_factory = lambda: shared_model

    def agent_factory(context_id: str) -> Agent:
        del context_id
        return create_finance_agent(model_factory())

    return A2AServer(
        agent_factory=agent_factory,
        host=resolved_host,
        port=resolved_port,
        http_url=resolved_public_url,
        version="1.0.0",
        skills=FINANCE_SKILLS,
        enable_a2a_compliant_streaming=True,
    )


def main() -> int:
    try:
        server = create_finance_server()
    except (AwsConfigurationError, ValueError) as exc:
        print(f"FinanceHelper could not start: {exc}", file=sys.stderr)
        return 2

    server.serve()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
