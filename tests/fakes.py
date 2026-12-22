"""Token-free model doubles used by unit and integration tests."""

from __future__ import annotations

import json
from typing import Any

from strands.models.model import Model

from strands_a2a_demo.financial_tools import analysis_as_json


def _text_from_content(content: list[dict[str, Any]]) -> str:
    return "".join(block.get("text", "") for block in content if "text" in block)


def _latest_user_text(messages: list[dict[str, Any]]) -> str:
    for message in reversed(messages):
        if message.get("role") == "user":
            text = _text_from_content(message.get("content", []))
            if text:
                return text
    return ""


def _latest_tool_result(messages: list[dict[str, Any]]) -> str | None:
    for message in reversed(messages):
        for block in message.get("content", []):
            result = block.get("toolResult")
            if result:
                return _text_from_content(result.get("content", []))
    return None


class StaticTextModel(Model):
    """Return one deterministic final text response."""

    def __init__(self, text: str = "ok") -> None:
        self.config = {"model_id": "test.static"}
        self.text = text

    def update_config(self, **model_config: Any) -> None:
        self.config.update(model_config)

    def get_config(self) -> dict[str, Any]:
        return self.config

    async def structured_output(self, *args: Any, **kwargs: Any):
        if False:
            yield {}
        raise NotImplementedError

    async def response_text(self, messages: list[dict[str, Any]]) -> str:
        del messages
        return self.text

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        del tool_specs, system_prompt, kwargs
        text = await self.response_text(messages)
        yield {"messageStart": {"role": "assistant"}}
        yield {"contentBlockDelta": {"delta": {"text": text}}}
        yield {"contentBlockStop": {}}
        yield {"messageStop": {"stopReason": "end_turn"}}
        yield {
            "metadata": {
                "usage": {"inputTokens": 0, "outputTokens": 0, "totalTokens": 0},
                "metrics": {"latencyMs": 0},
            }
        }


class ExpenseAnalysisModel(StaticTextModel):
    """Mock FinanceHelper's LLM while exercising the real financial logic."""

    async def response_text(self, messages: list[dict[str, Any]]) -> str:
        return analysis_as_json(_latest_user_text(messages))


class ReporterToolModel(Model):
    """Request the A2A-backed tool, then turn its result into a report."""

    def __init__(self) -> None:
        self.config = {"model_id": "test.reporter"}

    def update_config(self, **model_config: Any) -> None:
        self.config.update(model_config)

    def get_config(self) -> dict[str, Any]:
        return self.config

    async def structured_output(self, *args: Any, **kwargs: Any):
        if False:
            yield {}
        raise NotImplementedError

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        del tool_specs, system_prompt, kwargs
        tool_result = _latest_tool_result(messages)
        yield {"messageStart": {"role": "assistant"}}

        if tool_result is None:
            tool_input = json.dumps({"expenses": _latest_user_text(messages)})
            yield {
                "contentBlockStart": {
                    "start": {
                        "toolUse": {
                            "toolUseId": "expense-analysis-1",
                            "name": "analyze_expenses",
                        }
                    }
                }
            }
            yield {"contentBlockDelta": {"delta": {"toolUse": {"input": tool_input}}}}
            yield {"contentBlockStop": {}}
            yield {"messageStop": {"stopReason": "tool_use"}}
        else:
            analysis = json.loads(tool_result)
            categories = ", ".join(
                f"{name}: ${amount}"
                for name, amount in analysis["totals_by_category"].items()
            )
            report = (
                "Expense report\n"
                f"Total: ${analysis['total']}\n"
                f"Categories: {categories}\n"
                f"Largest: {analysis['patterns']['largest_expense']}"
            )
            yield {"contentBlockDelta": {"delta": {"text": report}}}
            yield {"contentBlockStop": {}}
            yield {"messageStop": {"stopReason": "end_turn"}}

        yield {
            "metadata": {
                "usage": {"inputTokens": 0, "outputTokens": 0, "totalTokens": 0},
                "metrics": {"latencyMs": 0},
            }
        }

