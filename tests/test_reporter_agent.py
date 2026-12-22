from types import SimpleNamespace
import unittest

from strands_a2a_demo.reporter_agent import (
    SAMPLE_EXPENSES,
    create_analyze_expenses_tool,
    extract_agent_text,
)


class FakeRemoteAgent:
    def __init__(self) -> None:
        self.prompts: list[str] = []

    def __call__(self, prompt: str):
        self.prompts.append(prompt)
        return SimpleNamespace(
            message={"role": "assistant", "content": [{"text": '{"total": "135.50"}'}]}
        )


class ReporterAgentTests(unittest.TestCase):
    def test_a2a_result_text_is_extracted(self):
        result = SimpleNamespace(
            message={"content": [{"text": "first"}, {"text": " second"}]}
        )
        self.assertEqual(extract_agent_text(result), "first second")

    def test_analysis_tool_calls_remote_agent(self):
        remote = FakeRemoteAgent()
        analyze = create_analyze_expenses_tool(remote)

        result = analyze(SAMPLE_EXPENSES)

        self.assertEqual(result, '{"total": "135.50"}')
        self.assertEqual(len(remote.prompts), 1)
        self.assertIn("Coffee: 5.50", remote.prompts[0])


if __name__ == "__main__":
    unittest.main()

