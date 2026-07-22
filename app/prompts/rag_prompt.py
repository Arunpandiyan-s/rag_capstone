"""
Prompt construction.

Identical template to notebook cell 94, extracted into a function so
it has a single source of truth and can be unit-tested / swapped
independently of the chain that uses it.
"""

from langchain_core.prompts import ChatPromptTemplate

from app.core.constants import RAG_PROMPT_TEMPLATE


def build_rag_prompt() -> ChatPromptTemplate:
    """Build the RAG answer-generation prompt template.

    Returns:
        A `ChatPromptTemplate` expecting `context` and `question` inputs.
    """
    return ChatPromptTemplate.from_template(RAG_PROMPT_TEMPLATE)
