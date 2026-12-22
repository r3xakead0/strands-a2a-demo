from decimal import Decimal
import json
import unittest

from strands_a2a_demo.financial_tools import analysis_as_json, analyze_expenses, calculate_total
from strands_a2a_demo.reporter_agent import SAMPLE_EXPENSES


class FinancialToolsTests(unittest.TestCase):
    def test_calculate_total_uses_decimal_safe_sum(self):
        self.assertEqual(calculate_total([5.50, 25.00, 40.00, 65.00]), 135.50)

    def test_analyze_expenses_returns_expected_total_and_categories(self):
        analysis = analyze_expenses(SAMPLE_EXPENSES)

        self.assertEqual(analysis.total, Decimal("135.50"))
        self.assertEqual(analysis.totals_by_category["Food & Dining"], Decimal("45.50"))
        self.assertEqual(analysis.totals_by_category["Transport"], Decimal("25.00"))
        self.assertEqual(analysis.totals_by_category["Groceries"], Decimal("65.00"))
        self.assertEqual(analysis.patterns["largest_expense"], "Groceries: 65.00")

    def test_analysis_json_is_structured(self):
        payload = json.loads(analysis_as_json(SAMPLE_EXPENSES))

        self.assertEqual(payload["total"], "135.50")
        self.assertEqual(payload["patterns"]["transaction_count"], 4)

    def test_empty_input_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "No expenses were found"):
            analyze_expenses("nothing to parse")


if __name__ == "__main__":
    unittest.main()

