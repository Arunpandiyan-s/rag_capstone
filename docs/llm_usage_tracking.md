# Centralized LLM Usage Tracking Architecture & Production Analytics

## Architecture Overview

This document outlines the architecture, data flow, telemetry calculations, database persistence, and extensibility patterns for the centralized **LLM Usage Tracking System** in the Agentic RAG Backend.

```
Agent Service (AgenticRagService / RagService)
                     │
                     ▼
Routing Service (RoutingService)
                     │
                     ▼
  LLM Service (LLMService wrapper)
                     │
                     ▼
Usage Tracker (UsageTracker service)
                     │
                     ├──────────────► PostgreSQL Database (llm_usage table)
                     ▼
         Google Gemini API (ChatGoogleGenerativeAI)
```

---

## 1. Request Flow

1. **Client Request**:
   The client makes a `POST /chat` request specifying:
   - `question`: The user's query.
   - `session_id`: Unique identifier for conversational session.
   - `user_id`: Unique user identifier (defaults to `"default_user"`).
   - `request_id`: Tracing UUID (automatically assigned if omitted).
   - `selected_document_ids`: Filter vector store retrieval.
   - `enable_web_search`: Boolean toggle for web search fallback.

2. **Agentic Pipeline Execution**:
   `AgenticRagService.process_chat(...)` receives the request details and orchestrates execution:
   - **Filtered Retrieval**: Document chunks are retrieved from ChromaDB.
   - **Routing Decision**: `RoutingService.evaluate_route(...)` calls `LLMService.invoke(..., stage="routing")`.
   - **Context Engineering**: Hybrid document & web search context is assembled.
   - **Final Answer Generation**: `AgenticRagService` calls `LLMService.invoke(..., stage="final_answer")`.

3. **Centralized LLM Invocation**:
   Neither `AgenticRagService` nor `RoutingService` invokes Gemini or LangChain raw models directly. All requests pass through `LLMService.invoke(...)` which delegates execution exclusively to `UsageTracker.track_and_invoke(...)`.

---

## 2. Usage Tracking Flow

For every call passed into `UsageTracker.track_and_invoke(...)`:

1. **Timer Start**: `time.perf_counter()` captures start timestamp.
2. **Model Invocation**: Call is submitted to `ChatGoogleGenerativeAI`.
3. **Token Metadata Extraction**:
   - Primary: Extracted from `response.usage_metadata` (`input_tokens`, `output_tokens`, `total_tokens`).
   - Secondary: Extracted from `response.response_metadata['token_usage']`.
   - Fallback: Token heuristic estimator (`len(prompt) // 4`, `len(completion) // 4`).
4. **Latency Measurement**: `latency_ms = (time.perf_counter() - start_time) * 1000`.
5. **Status Tracking**: Success status (`True`/`False`) and `error_message` are recorded.
6. **Usage Object Construction**:
   ```json
   {
      "model": "gemini-2.5-flash",
      "stage": "routing",
      "input_tokens": 120,
      "output_tokens": 12,
      "total_tokens": 132,
      "input_cost": 0.000021,
      "output_cost": 0.000004,
      "total_cost": 0.000025,
      "latency_ms": 932
   }
   ```

---

## 3. Cost Calculation Flow

Token costs are calculated dynamically based on environment variables read by `pydantic-settings` (`Settings` class in `app/core/config.py`):

### Pricing Configuration (`.env`)

```env
LLM_INPUT_COST_PER_1M=0.15
LLM_OUTPUT_COST_PER_1M=0.60
LLM_CURRENCY=USD
```

### Mathematical Formula

$$\text{Input Cost} = \left(\frac{\text{Input Tokens}}{1,000,000}\right) \times \text{LLM\_INPUT\_COST\_PER\_1M}$$

$$\text{Output Cost} = \left(\frac{\text{Output Tokens}}{1,000,000}\right) \times \text{LLM\_OUTPUT\_COST\_PER\_1M}$$

$$\text{Total Cost} = \text{Input Cost} + \text{Output Cost}$$

Costs are rounded to 6 decimal places (`0.000001` precision).

---

## 4. Database Schema & Persistence Flow

Telemetry records are saved to PostgreSQL via SQLAlchemy ORM (`LLMUsage` model in `app/models/llm_usage.py`).

### DDL Schema (`llm_usage` Table)

```sql
CREATE TABLE IF NOT EXISTS llm_usage (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    request_id VARCHAR(255) NOT NULL,
    session_id VARCHAR(255) NOT NULL,
    user_id VARCHAR(255) NOT NULL,
    stage VARCHAR(100) NOT NULL,
    model VARCHAR(100) NOT NULL,
    provider VARCHAR(50) NOT NULL DEFAULT 'google',
    input_tokens INT NOT NULL DEFAULT 0,
    output_tokens INT NOT NULL DEFAULT 0,
    total_tokens INT NOT NULL DEFAULT 0,
    input_cost NUMERIC(12, 6) NOT NULL DEFAULT 0.000000,
    output_cost NUMERIC(12, 6) NOT NULL DEFAULT 0.000000,
    total_cost NUMERIC(12, 6) NOT NULL DEFAULT 0.000000,
    latency_ms FLOAT NOT NULL DEFAULT 0.0,
    document_ids JSONB,
    web_search_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    success BOOLEAN NOT NULL DEFAULT TRUE,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_llm_usage_request_id ON llm_usage(request_id);
CREATE INDEX idx_llm_usage_session_id ON llm_usage(session_id);
CREATE INDEX idx_llm_usage_user_id ON llm_usage(user_id);
CREATE INDEX idx_llm_usage_created_at ON llm_usage(created_at);
```

### Fault Tolerance & Non-Blocking Persistence
If PostgreSQL connection is unavailable or undergoes maintenance, `UsageTracker.save_usage_to_db` catches the database exception gracefully, logs an error alert, and returns the response content to the client without crashing user interactions.

---

## 5. Multi-Provider Extensibility Architecture

To add support for other LLM providers (e.g. OpenAI, Anthropic, Azure OpenAI) without modifying downstream business logic:

### Abstract Base Provider Class
Define `BaseLLMProvider` interface in `app/services/providers/base_provider.py`:

```python
from abc import ABC, abstractmethod

class BaseLLMProvider(ABC):
    @abstractmethod
    def invoke(self, prompt: str, **kwargs) -> Any:
        pass

    @abstractmethod
    def extract_usage(self, response: Any) -> Tuple[int, int]:
        pass
```

### Factory Pattern Integration
In `UsageTracker`, route provider calls dynamically based on `settings.LLM_PROVIDER`:

```python
class UsageTracker:
    def __init__(self, settings: Settings):
        self.provider_name = getattr(settings, "LLM_PROVIDER", "google")
        # Support dynamic pricing tables per model provider
```

This guarantees **Open-Closed Principle (SOLID)**: adding OpenAI (`gpt-4o`) or Anthropic (`claude-3-5-sonnet`) requires adding a new provider wrapper while keeping `llm_service.py`, `routing_service.py`, and `agent_service.py` completely unchanged.
