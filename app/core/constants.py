"""Static constants shared across the application.

Values here are fixed by design (not environment-tunable). Anything a
deployer might reasonably want to change belongs in `core.config`
instead.
"""

# Metadata / chunking
CHUNKING_STRATEGY_FIXED = "fixed"
DEFAULT_PAPER_TITLE = "Untitled Document"
CHUNK_ID_PREFIX = "chunk"

# Metadata keys used on LangChain Document objects throughout the
# pipeline. Centralized here so a typo doesn't silently break retrieval.
META_DOCUMENT_ID = "document_id"
META_PAPER_TITLE = "paper_title"
META_FILE_NAME = "file_name"
META_SOURCE = "source"
META_PAGE_NUMBER = "page_number"
META_CHUNK_ID = "chunk_id"
META_CHUNKING_STRATEGY = "chunking_strategy"

# RAG prompt template (kept identical to the notebook's logic)
RAG_PROMPT_TEMPLATE = """
You are an AI assistant.

Answer the question using ONLY the provided context.

Context:
{context}

Question:
{question}

Answer:
"""

# History log
MAX_HISTORY_MESSAGES_PER_SESSION = 200
DEFAULT_SESSION_ID = "default"
