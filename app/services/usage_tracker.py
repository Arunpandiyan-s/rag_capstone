"""
Usage Tracker Service.

Responsibilities:
- Start timer
- Invoke Gemini LLM
- Capture usage metadata (input/output tokens)
- Calculate token costs based on Pydantic Settings
- Build usage object matching production analytics specification
- Persist usage metrics into PostgreSQL database
"""

import logging
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.config import Settings
from app.database.session import get_session_factory
from app.models.llm_usage import LLMUsage

logger = logging.getLogger(__name__)


class UsageTracker:
    """Centralized tracking wrapper for LLM invocations and production telemetry."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.input_cost_per_1m = settings.LLM_INPUT_COST_PER_1M
        self.output_cost_per_1m = settings.LLM_OUTPUT_COST_PER_1M
        self.model_name = settings.LLM_MODEL
        self.provider = "google"

    def calculate_cost(self, input_tokens: int, output_tokens: int) -> Tuple[float, float, float]:
        """Calculate input cost, output cost, and total cost given token counts.

        Formula:
            input_cost = (input_tokens / 1,000,000) * input_cost_per_1m
            output_cost = (output_tokens / 1,000,000) * output_cost_per_1m
            total_cost = input_cost + output_cost
        """
        input_cost = round((input_tokens / 1_000_000.0) * self.input_cost_per_1m, 6)
        output_cost = round((output_tokens / 1_000_000.0) * self.output_cost_per_1m, 6)
        total_cost = round(input_cost + output_cost, 6)
        return input_cost, output_cost, total_cost

    def _extract_tokens(self, response: Any, prompt_str: str) -> Tuple[int, int, int]:
        """Extract input, output, and total token count from LangChain response object or estimation."""
        input_tokens = 0
        output_tokens = 0
        total_tokens = 0

        # Attempt 1: Extract usage_metadata from AIMessage
        if hasattr(response, "usage_metadata") and response.usage_metadata:
            meta = response.usage_metadata
            input_tokens = meta.get("input_tokens", 0)
            output_tokens = meta.get("output_tokens", 0)
            total_tokens = meta.get("total_tokens", input_tokens + output_tokens)
        # Attempt 2: Extract response_metadata dictionary
        elif hasattr(response, "response_metadata") and response.response_metadata:
            rmeta = response.response_metadata
            token_usage = rmeta.get("token_usage") or rmeta.get("usage") or {}
            input_tokens = token_usage.get("prompt_tokens") or token_usage.get("input_tokens") or 0
            output_tokens = token_usage.get("completion_tokens") or token_usage.get("output_tokens") or 0
            total_tokens = token_usage.get("total_tokens") or (input_tokens + output_tokens)

        # Fallback estimation if API metadata is omitted
        if input_tokens == 0 and prompt_str:
            input_tokens = max(1, len(prompt_str) // 4)
        if output_tokens == 0:
            content_str = str(response.content) if hasattr(response, "content") else str(response)
            output_tokens = max(1, len(content_str) // 4)
        if total_tokens == 0:
            total_tokens = input_tokens + output_tokens

        return input_tokens, output_tokens, total_tokens

    def save_usage_to_db(self, record_data: Dict[str, Any]) -> None:
        """Persist LLM usage telemetry into PostgreSQL database."""
        try:
            session_factory = get_session_factory()
            with session_factory() as db:
                db_record = LLMUsage(**record_data)
                db.add(db_record)
                db.commit()
                logger.info(
                    "Persisted LLM usage telemetry to PostgreSQL (id=%s, stage='%s', total_cost=$%s)",
                    db_record.id,
                    db_record.stage,
                    db_record.total_cost,
                )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to store LLM usage record in PostgreSQL: %s", exc)

    def track_and_invoke(
        self,
        llm: ChatGoogleGenerativeAI,
        input_data: Any,
        stage: str,
        user_id: str = "default_user",
        session_id: str = "default_session",
        request_id: Optional[str] = None,
        document_ids: Optional[List[str]] = None,
        web_search_enabled: bool = False,
    ) -> Tuple[Any, Dict[str, Any]]:
        """Start timer, invoke Gemini API, record usage, calculate costs, store to DB, and return response + usage dict."""
        req_id = request_id or str(uuid.uuid4())
        doc_ids = document_ids or []
        start_time = time.perf_counter()

        prompt_str = str(input_data)
        error_message = None

        try:
            response = llm.invoke(input_data)
        except Exception as exc:
            latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
            error_message = str(exc)

            input_tokens = max(1, len(prompt_str) // 4)
            output_tokens = 0
            total_tokens = input_tokens
            input_cost, output_cost, total_cost = self.calculate_cost(input_tokens, output_tokens)

            usage_dict = {
                "model": self.model_name,
                "stage": stage,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": total_tokens,
                "input_cost": input_cost,
                "output_cost": output_cost,
                "total_cost": total_cost,
                "latency_ms": latency_ms,
            }

            db_record = {
                "request_id": req_id,
                "session_id": session_id,
                "user_id": user_id,
                "stage": stage,
                "model": self.model_name,
                "provider": self.provider,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": total_tokens,
                "input_cost": input_cost,
                "output_cost": output_cost,
                "total_cost": total_cost,
                "latency_ms": latency_ms,
                "document_ids": doc_ids,
                "web_search_enabled": web_search_enabled,
                "success": False,
                "error_message": error_message,
            }
            self.save_usage_to_db(db_record)
            raise

        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
        input_tokens, output_tokens, total_tokens = self._extract_tokens(response, prompt_str)
        input_cost, output_cost, total_cost = self.calculate_cost(input_tokens, output_tokens)

        usage_dict = {
            "model": self.model_name,
            "stage": stage,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "input_cost": input_cost,
            "output_cost": output_cost,
            "total_cost": total_cost,
            "latency_ms": latency_ms,
        }

        db_record = {
            "request_id": req_id,
            "session_id": session_id,
            "user_id": user_id,
            "stage": stage,
            "model": self.model_name,
            "provider": self.provider,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "input_cost": input_cost,
            "output_cost": output_cost,
            "total_cost": total_cost,
            "latency_ms": latency_ms,
            "document_ids": doc_ids,
            "web_search_enabled": web_search_enabled,
            "success": True,
            "error_message": None,
        }
        self.save_usage_to_db(db_record)

        return response, usage_dict
