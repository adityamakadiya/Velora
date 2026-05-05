"""Reddit Integration — finds real demand signals from Reddit.

Scans subreddits for:
- People asking for a solution to the problem
- Complaints about existing tools
- "I wish someone would build X" posts
- Competitor mentions and sentiment

Uses Serper to search Reddit (no Reddit API key needed for search).
Falls back to Reddit API if configured.
"""

from app.integrations.web_search import WebSearchClient


class RedditScanner:
    """Scan Reddit for demand signals without needing Reddit API credentials."""

    def __init__(self):
        self.search = WebSearchClient()

    async def find_demand_signals(self, problem: str, niche: str = "") -> dict:
        """Find Reddit posts indicating demand for a solution.

        Returns:
            {
                "total_signals": int,
                "posts": [{title, url, snippet, subreddit, signal_type}],
                "top_subreddits": [str],
                "sentiment": "high_demand" | "moderate_demand" | "low_demand"
            }
        """
        # Search queries designed to find demand signals
        search_queries = [
            f'site:reddit.com "{problem}" "I wish" OR "anyone know" OR "looking for"',
            f'site:reddit.com "{problem}" "tool" OR "app" OR "software" OR "solution"',
            f'site:reddit.com {niche} "{problem}" frustrated OR annoying OR hate',
        ]

        all_posts = []
        subreddits = set()

        for query in search_queries:
            results = await self.search.search(query, num_results=10)

            for item in results.get("organic", []):
                url = item.get("link", "")
                # Extract subreddit from URL
                subreddit = self._extract_subreddit(url)
                if subreddit:
                    subreddits.add(subreddit)

                signal_type = self._classify_signal(
                    item.get("title", ""), item.get("snippet", "")
                )

                all_posts.append({
                    "title": item.get("title", ""),
                    "url": url,
                    "snippet": item.get("snippet", ""),
                    "subreddit": subreddit,
                    "signal_type": signal_type,
                })

        # Deduplicate by URL
        seen_urls = set()
        unique_posts = []
        for post in all_posts:
            if post["url"] not in seen_urls:
                seen_urls.add(post["url"])
                unique_posts.append(post)

        # Determine sentiment
        total = len(unique_posts)
        if total >= 10:
            sentiment = "high_demand"
        elif total >= 5:
            sentiment = "moderate_demand"
        else:
            sentiment = "low_demand"

        return {
            "total_signals": total,
            "posts": unique_posts[:15],  # Top 15 most relevant
            "top_subreddits": sorted(list(subreddits))[:10],
            "sentiment": sentiment,
        }

    async def find_competitor_complaints(self, competitor_name: str) -> list[dict]:
        """Find Reddit posts complaining about a competitor."""
        results = await self.search.search(
            f'site:reddit.com "{competitor_name}" '
            f'frustrated OR terrible OR sucks OR alternative OR switching OR hate',
            num_results=10,
        )

        complaints = []
        for item in results.get("organic", []):
            complaints.append({
                "title": item.get("title", ""),
                "url": item.get("link", ""),
                "snippet": item.get("snippet", ""),
                "subreddit": self._extract_subreddit(item.get("link", "")),
            })

        return complaints

    @staticmethod
    def _extract_subreddit(url: str) -> str:
        """Extract subreddit name from Reddit URL."""
        if "reddit.com/r/" in url:
            parts = url.split("/r/")
            if len(parts) > 1:
                return "r/" + parts[1].split("/")[0]
        return ""

    @staticmethod
    def _classify_signal(title: str, snippet: str) -> str:
        """Classify the type of demand signal."""
        text = (title + " " + snippet).lower()

        if any(w in text for w in ["wish", "need", "looking for", "anyone know"]):
            return "explicit_demand"
        elif any(w in text for w in ["frustrated", "hate", "terrible", "sucks"]):
            return "pain_signal"
        elif any(w in text for w in ["alternative", "switching", "replace"]):
            return "competitor_dissatisfaction"
        elif any(w in text for w in ["built", "launched", "show", "made"]):
            return "existing_solution"
        else:
            return "related_discussion"
