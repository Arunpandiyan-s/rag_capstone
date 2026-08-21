"""
Unit tests for UsageTracker, cost calculation, and LLM usage telemetry.
"""

import unittest
from unittest.mock import MagicMock
from app.core.config import Settings
from app.services.usage_tracker import UsageTracker


class TestUsageTracker(unittest.TestCase):
    def test_cost_calculation(self):
        settings = Settings(
            GOOGLE_API_KEY="test_key",
            LLM_INPUT_COST_PER_1M=0.15,
            LLM_OUTPUT_COST_PER_1M=0.60,
        )
        tracker = UsageTracker(settings)

        # 120 input tokens, 12 output tokens
        input_cost, output_cost, total_cost = tracker.calculate_cost(120, 12)

        # (120 / 1_000_000) * 0.15 = 0.000018
        # (12 / 1_000_000) * 0.60 = 0.0000072 -> rounded 0.000007
        self.assertEqual(input_cost, 0.000018)
        self.assertEqual(output_cost, 0.000007)
        self.assertEqual(total_cost, 0.000025)

    def test_track_and_invoke_mock(self):
        settings = Settings(
            GOOGLE_API_KEY="test_key",
            LLM_INPUT_COST_PER_1M=0.15,
            LLM_OUTPUT_COST_PER_1M=0.60,
        )
        tracker = UsageTracker(settings)

        mock_llm = MagicMock()
        mock_response = MagicMock()
        mock_response.content = "DOCUMENT_ONLY"
        mock_response.usage_metadata = {
            "input_tokens": 100,
            "output_tokens": 20,
            "total_tokens": 120,
        }
        mock_llm.invoke.return_value = mock_response

        # Disable DB save for unit test
        tracker.save_usage_to_db = MagicMock()

        response, usage = tracker.track_and_invoke(
            llm=mock_llm,
            input_data="Is AI quantum?",
            stage="routing",
            user_id="user_123",
            session_id="session_abc",
            request_id="req_999",
        )

        self.assertEqual(response.content, "DOCUMENT_ONLY")
        self.assertEqual(usage["stage"], "routing")
        self.assertEqual(usage["input_tokens"], 100)
        self.assertEqual(usage["output_tokens"], 20)
        self.assertEqual(usage["total_tokens"], 120)
        self.assertEqual(usage["input_cost"], 0.000015)
        self.assertEqual(usage["output_cost"], 0.000012)
        self.assertEqual(usage["total_cost"], 0.000027)


if __name__ == "__main__":
    unittest.main()
