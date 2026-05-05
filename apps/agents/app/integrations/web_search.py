"""Web Search Integration — pulls REAL data from Google via Serper API.

This is what makes our results factual, not AI-guessed.
Every claim in the Idea Analyzer output is backed by real search results.

Serper API: https://serper.dev
- 2,500 free searches/month (enough for MVP)
- $50/year for 50K searches
- Returns: titles, snippets, links, "people also ask"
"""

import httpx
from typing import Optional
from app.config import settings


class WebSearchClient:
    """Search Google via Serper API for real market data."""

    def __init__(self):
        self.api_key = settings.serper_api_key
        self.base_url = "https://google.serper.dev"
        self.client = httpx.AsyncClient(timeout=15.0)

    async def search(
        self,
        query: str,
        num_results: int = 10,
        search_type: str = "search",
    ) -> dict:
        """Run a Google search and return structured results.

        Args:
            query: Search query string
            num_results: Number of results (max 100)
            search_type: "search", "news", "images"

        Returns:
            Dict with organic results, "people also ask", related searches
        """
        if not self.api_key:
            return {"organic": [], "error": "No Serper API key configured"}

        endpoint = f"{self.base_url}/{search_type}"

        response = await self.client.post(
            endpoint,
            headers={"X-API-KEY": self.api_key, "Content-Type": "application/json"},
            json={"q": query, "num": num_results},
        )

        if response.status_code != 200:
            return {"organic": [], "error": f"Serper API error: {response.status_code}"}

        return response.json()

    async def search_competitors(self, idea: str) -> list[dict]:
        """Find existing competitors for an idea."""
        results = await self.search(f"{idea} SaaS tool software", num_results=10)

        competitors = []
        for item in results.get("organic", []):
            competitors.append({
                "name": item.get("title", ""),
                "url": item.get("link", ""),
                "description": item.get("snippet", ""),
            })

        return competitors

    async def search_market_size(self, market: str) -> list[dict]:
        """Search for market size data."""
        results = await self.search(
            f"{market} market size 2025 2026 billion revenue TAM",
            num_results=5,
        )

        return [
            {
                "title": item.get("title", ""),
                "snippet": item.get("snippet", ""),
                "url": item.get("link", ""),
            }
            for item in results.get("organic", [])
        ]

    async def search_demand_signals(self, problem: str) -> list[dict]:
        """Search for demand signals — people asking for solutions."""
        queries = [
            f'"{problem}" site:reddit.com "I wish" OR "looking for" OR "need a tool"',
            f'"{problem}" site:news.ycombinator.com "Show HN" OR "Ask HN"',
            f'"{problem}" alternative tool SaaS',
        ]

        all_results = []
        for query in queries:
            results = await self.search(query, num_results=5)
            for item in results.get("organic", []):
                all_results.append({
                    "title": item.get("title", ""),
                    "url": item.get("link", ""),
                    "snippet": item.get("snippet", ""),
                    "source": "reddit" if "reddit" in item.get("link", "") else
                              "hackernews" if "ycombinator" in item.get("link", "") else "web",
                })

        return all_results

    async def get_people_also_ask(self, query: str) -> list[str]:
        """Get 'People Also Ask' questions — reveals what users are searching."""
        results = await self.search(query)
        paa = results.get("peopleAlsoAsk", [])
        return [item.get("question", "") for item in paa if item.get("question")]
