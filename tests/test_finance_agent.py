import unittest

from strands_a2a_demo.finance_agent import create_finance_agent, create_finance_server
from tests.fakes import StaticTextModel


class FinanceAgentTests(unittest.TestCase):
    def test_agent_registers_financial_tools(self):
        agent = create_finance_agent(StaticTextModel())
        tools = agent.tool_registry.get_all_tools_config()

        self.assertIn("calculate_total", tools)
        self.assertIn("analyze_expense_data", tools)

    def test_server_agent_card_describes_financial_skill(self):
        server = create_finance_server(
            host="127.0.0.1",
            port=9101,
            model_factory=StaticTextModel,
        )
        card = server.public_agent_card

        self.assertEqual(card.name, "FinanceHelper")
        self.assertEqual(card.version, "1.0.0")
        self.assertEqual(card.skills[0].id, "analyze-expenses")
        self.assertEqual(str(card.url), "http://127.0.0.1:9101/")


if __name__ == "__main__":
    unittest.main()

