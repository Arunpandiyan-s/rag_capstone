"""
Prompt builder.

Constructs grounded ChatPromptTemplates for final answer generation, clearly demarcating
Document Context vs. Web Context to ensure strict prioritization of uploaded documents.
"""

from langchain_core.prompts import ChatPromptTemplate

_GROUNDED_ANSWER_SYSTEM_PROMPT = """You are an expert AI Assistant specializing in document-grounded question answering.

Answer the user's question accurately using ONLY the provided contexts below.

STRICT INSTRUCTIONS:
1. Always prioritize information from the DOCUMENT CONTEXT over the WEB CONTEXT.
2. Use the WEB CONTEXT ONLY to complement missing knowledge or answer questions when document context is insufficient.
3. If the answer cannot be determined from either context, explicitly state that the information is not available.
4. Do NOT hallucinate, infer facts beyond the provided text, or use external unverified knowledge.
5. Provide clear, concise, and structured responses.

------------------------------------
DOCUMENT CONTEXT
------------------------------------
{document_context}

------------------------------------
WEB CONTEXT
------------------------------------
{web_context}

------------------------------------
USER QUESTION
------------------------------------
{question}

Answer:"""


def build_grounded_answer_prompt() -> ChatPromptTemplate:
    """Return a `ChatPromptTemplate` configured for grounded multi-source answer generation."""
    return ChatPromptTemplate.from_template(_GROUNDED_ANSWER_SYSTEM_PROMPT)
