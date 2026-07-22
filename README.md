# Agentic RAG Backend

Production-grade FastAPI backend for a document-grounded RAG assistant.
Refactored from an experimental Jupyter notebook into a modular,
Clean-Architecture-style service, with the exact same pipeline logic:

**PDF load → text clean → metadata tagging → fixed chunking → MixedBread
embeddings → ChromaDB → retriever → Gemini 2.5 Flash → answer.**

## Project structure

```
backend/
├── app/
│   ├── api/            # FastAPI routes + dependency injection
│   ├── core/            # config, logging, constants, security (placeholder)
│   ├── services/        # orchestration layer (one class per concern)
│   ├── loaders/          # PDF loading
│   ├── preprocess/        # text cleaning
│   ├── chunking/           # fixed-size chunking
│   ├── embeddings/          # MixedBread embedding generation
│   ├── vectorstore/          # ChromaDB wrapper
│   ├── retrieval/             # retriever construction
│   ├── prompts/                 # RAG prompt template
│   ├── models/                   # internal (non-API) dataclasses
│   ├── schemas/                    # Pydantic request/response models
│   ├── utils/                        # custom exception hierarchy
│   ├── database/, memory/, agents/     # empty placeholders for Phases 1/3/5
│   └── main.py                           # app factory + exception handlers
├── uploads/, chroma_db/                    # runtime data (gitignored)
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

## Known issue carried over from the notebook — rotate your API key

The source notebook had a Google API key hardcoded in plaintext. If that
key is real, **rotate/revoke it in Google AI Studio or Google Cloud
Console** before deploying this backend. This project never hardcodes
the key anywhere — it's read exclusively from the environment.

## Endpoints

| Method | Path       | Description                                  |
|--------|------------|-----------------------------------------------|
| GET    | `/health`  | Liveness + vector store connectivity check     |
| POST   | `/upload`  | Upload a PDF; ingest it into the vector store   |
| POST   | `/chat`    | Ask a question; returns an answer + sources      |
| GET    | `/history` | Get the logged Q&A pairs for a `session_id`       |
| POST   | `/clear`   | Clear the chat history log for a `session_id`      |

Interactive API docs are available at `/docs` once the server is running.

## Local setup (without Docker)

1. **Create a virtual environment and install dependencies:**
   ```bash
   python3.11 -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configure environment variables:**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and set `GOOGLE_API_KEY` to a valid Gemini API key.
   Leave `EMBEDDING_DEVICE=cpu` unless you have a CUDA GPU available.

3. **Run the server:**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

4. **Try it:**
   ```bash
   curl -X POST http://localhost:8000/upload \
     -F "file=@/path/to/your.pdf" \
     -F "paper_title=My Paper"

   curl -X POST http://localhost:8000/chat \
     -H "Content-Type: application/json" \
     -d '{"question": "What is this document about?", "session_id": "demo"}'
   ```

## Local setup (with Docker)

1. `cp .env.example .env` and fill in `GOOGLE_API_KEY`.
2. `docker compose up --build`
3. The API is available at `http://localhost:8000`, with `./uploads` and
   `./chroma_db` persisted to your host via bind mounts.

## Notes on what was intentionally *not* changed

- Chunking strategy: fixed-size (`CharacterTextSplitter`, 500/100), matching
  the notebook's evaluated winner — recursive/semantic chunking and the
  BGE-small embedding comparison were exploratory and are not part of the
  runtime pipeline.
- Prompt template, retrieval `k`, and the LCEL chain shape
  (`retriever → prompt → llm → StrOutputParser`) are unchanged.

## Notes on what *was* changed, and why

- `EMBEDDING_DEVICE` defaults to `cpu` instead of the notebook's hardcoded
  `cuda`, since most deployment targets have no GPU.
- `/upload` clears any existing chunks for a re-uploaded `document_id`
  before inserting new ones, to avoid silent duplication — the notebook
  never re-ingested, so this case didn't exist there.
- `document_id` / `paper_title` are now generated per-upload (UUID +
  optional client-supplied title) instead of the notebook's hardcoded
  `"paper_001"`.

## Roadmap (not implemented in this release)

`app/database/`, `app/memory/`, and `app/agents/` are present but empty —
reserved for the planned Phase 1–6 upgrade (JWT auth + Postgres, per-user
document isolation, conversation memory, web search fallback, a LangGraph
agent, and streaming/citations/diagnostics), to be implemented in a
follow-up pass without rewriting this architecture.
