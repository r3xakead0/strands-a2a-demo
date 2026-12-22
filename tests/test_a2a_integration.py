import asyncio
import json
import socket
import threading
import time
import unittest
from urllib.request import urlopen

import uvicorn
from strands.agent.a2a_agent import A2AAgent

from strands_a2a_demo.finance_agent import create_finance_server
from strands_a2a_demo.reporter_agent import SAMPLE_EXPENSES, create_reporter_agent, extract_agent_text
from tests.fakes import ExpenseAnalysisModel, ReporterToolModel


def _available_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class A2AIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = _available_port()
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        a2a_server = create_finance_server(
            host="127.0.0.1",
            port=cls.port,
            model_factory=ExpenseAnalysisModel,
        )
        config = uvicorn.Config(
            a2a_server.to_starlette_app(),
            host="127.0.0.1",
            port=cls.port,
            log_level="error",
            lifespan="off",
        )
        cls.http_server = uvicorn.Server(config)
        cls.server_thread = threading.Thread(target=cls.http_server.run, daemon=True)
        cls.server_thread.start()

        card_url = f"{cls.base_url}/.well-known/agent-card.json"
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            try:
                with urlopen(card_url, timeout=0.25) as response:
                    if response.status == 200:
                        return
            except OSError:
                time.sleep(0.05)
        raise RuntimeError("A2A test server did not start in time")

    @classmethod
    def tearDownClass(cls):
        cls.http_server.should_exit = True
        cls.server_thread.join(timeout=5)

    def test_agent_card_is_accessible(self):
        with urlopen(f"{self.base_url}/.well-known/agent-card.json", timeout=2) as response:
            card = json.load(response)

        self.assertEqual(card["name"], "FinanceHelper")
        self.assertEqual(card["skills"][0]["id"], "analyze-expenses")

    def test_a2a_agent_discovers_finance_helper(self):
        remote = A2AAgent(endpoint=self.base_url)
        card = asyncio.run(remote.get_agent_card())

        self.assertEqual(card.name, "FinanceHelper")

    def test_finance_helper_processes_request_over_a2a(self):
        remote = A2AAgent(endpoint=self.base_url)
        result = remote(f"Analyze these expenses:\n{SAMPLE_EXPENSES}")
        payload = json.loads(extract_agent_text(result))

        self.assertEqual(payload["total"], "135.50")
        self.assertEqual(payload["totals_by_category"]["Groceries"], "65.00")

    def test_expense_reporter_generates_report_from_a2a_result(self):
        remote = A2AAgent(endpoint=self.base_url)
        reporter = create_reporter_agent(
            remote_agent=remote,
            model=ReporterToolModel(),
        )

        result = reporter(f"Generate a report:\n{SAMPLE_EXPENSES}")
        report = extract_agent_text(result)

        self.assertIn("Total: $135.50", report)
        self.assertIn("Groceries: $65.00", report)


if __name__ == "__main__":
    unittest.main()

