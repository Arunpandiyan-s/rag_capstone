"""
Web Search Service & Abstract Search Provider Interface.

Defines a provider-agnostic `WebSearchProvider` interface (ABC) and a concrete
`TavilySearchProvider` implementation using the Tavily REST API.
This allows easy swapping of web search providers (e.g. Brave, DuckDuckGo)
in the future without modifying business logic.
"""

from abc import ABC, abstractmethod
import logging
from typing import Optional

import requests

from app.core.config import Settings
from app.schemas.chat_schema import WebSource
from app.utils.exceptions import RagBackendError

logger = logging.getLogger(__name__)


class WebSearchError(RagBackendError):
    """Raised when web search execution fails."""


class WebSearchProvider(ABC):
    """Abstract interface for web search integrations."""

    @abstractmethod
    def search(self, query: str, max_results: int = 5) -> list[WebSource]:
        """Execute a web search for the query and return standardized WebSources."""
        pass


class TavilySearchProvider(WebSearchProvider):
    """Concrete web search provider using the Tavily Search API."""

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key
        self._endpoint = "https://api.tavily.com/search"

    def search(self, query: str, max_results: int = 5) -> list[WebSource]:
        """Query Tavily Search API and map results to WebSource objects."""
        if not self._api_key:
            logger.warning("Tavily API key is missing. Skipping web search.")
            return []

        payload = {
            "api_key": self._api_key,
            "query": query,
            "search_depth": "basic",
            "max_results": max_results,
            "include_answer": False,
            "include_raw_content": False,
        }

        try:
            logger.info("Executing Tavily web search for query: '%s'", query)
            response = requests.post(self._endpoint, json=payload, timeout=10)
            response.raise_for_status()
            data = response.json()

            raw_results = data.get("results", [])
            web_sources: list[WebSource] = []

            for item in raw_results:
                web_sources.append(
                    WebSource(
                        title=item.get("title", "Web Result"),
                        url=item.get("url", ""),
                        snippet=item.get("content", ""),
                        score=item.get("score", None),
                    )
                )

            logger.info("Retrieved %d web sources from Tavily", len(web_sources))
            return web_sources

        except Exception as exc:
            logger.exception("Tavily web search failed for query: '%s'", query)
            raise WebSearchError("Failed to fetch web search results") from exc


class WebSearchService:
    """Service layer wrapper managing the configured WebSearchProvider."""

    def __init__(self, provider: WebSearchProvider) -> None:
        self._provider = provider

    def search(self, query: str, max_results: int = 5) -> list[WebSource]:
        """Perform web search using the active provider."""
        return self._provider.search(query=query, max_results=max_results)


def build_web_search_service(settings: Settings) -> WebSearchService:
    """Factory helper to construct `WebSearchService` with `TavilySearchProvider`."""
    provider = TavilySearchProvider(api_key=settings.TAVILY_API_KEY)
    return WebSearchService(provider=provider)
