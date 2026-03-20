import json
import os
from datetime import datetime
from urllib.parse import urlparse

from langchain_core.prompts import ChatPromptTemplate
from tavily import TavilyClient


class AINewsNode:
    def __init__(self, llm):
        """
        Initialize the AINewsNode with API keys for Tavily and GROQ.
        """
        self.tavily = TavilyClient()
        self.llm = llm
        self.state = {}

    def _extract_frequency(self, state: dict) -> str:
        config_frequency = state.get("news_config", {}).get("frequency")
        if config_frequency:
            return str(config_frequency).strip().lower()

        messages = state.get("messages", [])
        if not messages:
            return "weekly"

        last_message = messages[-1]
        if isinstance(last_message, tuple) and len(last_message) > 1:
            return str(last_message[1]).strip().lower()
        if isinstance(last_message, str):
            return last_message.strip().lower()

        content = getattr(last_message, "content", "weekly")
        return str(content).strip().lower()

    @staticmethod
    def _parse_domains(domains_csv: str):
        if not domains_csv:
            return []
        return [item.strip() for item in domains_csv.split(",") if item.strip()]

    @staticmethod
    def _extract_domain(url: str) -> str:
        if not url:
            return "unknown"
        try:
            return urlparse(url).netloc.replace("www.", "") or "unknown"
        except Exception:
            return "unknown"

    @staticmethod
    def _to_datetime(date_str: str):
        if not date_str:
            return datetime.min
        raw = date_str.strip().replace("Z", "+00:00")
        try:
            return datetime.fromisoformat(raw)
        except ValueError:
            for fmt in [
                "%Y-%m-%d",
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%dT%H:%M:%S.%f",
            ]:
                try:
                    return datetime.strptime(raw, fmt)
                except ValueError:
                    continue
        return datetime.min

    def _build_query(self, config: dict) -> str:
        geography = config.get("geography", "Global")
        focus_topics = config.get("focus_topics", [])
        topic_text = ", ".join(focus_topics) if focus_topics else "LLMs, AI products, AI policy"

        return (
            f"Top Artificial Intelligence news for {geography}. "
            f"Prioritize latest updates on {topic_text}. "
            "Include major company launches, open-source releases, funding, and policy changes."
        )

    def fetch_news(self, state: dict) -> dict:
        """
        Fetch AI news based on advanced controls.
        """

        config = dict(state.get("news_config", {}))
        frequency = self._extract_frequency(state)

        frequency_alias = {
            "daily": "daily",
            "weekly": "weekly",
            "monthly": "monthly",
            "year": "yearly",
            "yearly": "yearly",
        }
        frequency = frequency_alias.get(frequency, "weekly")

        time_range_map = {"daily": "d", "weekly": "w", "monthly": "m", "yearly": "y"}
        days_map = {"daily": 1, "weekly": 7, "monthly": 30, "yearly": 366}

        include_domains = self._parse_domains(config.get("include_domains", ""))
        exclude_domains = self._parse_domains(config.get("exclude_domains", ""))
        max_results = int(config.get("max_results", 20))

        tavily_kwargs = {
            "query": self._build_query(config),
            "topic": "news",
            "time_range": time_range_map[frequency],
            "include_answer": "advanced",
            "max_results": max_results,
            "days": days_map[frequency],
        }
        if include_domains:
            tavily_kwargs["include_domains"] = include_domains
        if exclude_domains:
            tavily_kwargs["exclude_domains"] = exclude_domains

        response = self.tavily.search(**tavily_kwargs)

        results = response.get("results", [])
        articles = []
        for item in results:
            article = {
                "title": item.get("title", "Untitled"),
                "content": item.get("content", ""),
                "url": item.get("url", ""),
                "published_date": item.get("published_date", ""),
                "score": item.get("score", 0),
            }
            article["domain"] = self._extract_domain(article["url"])
            articles.append(article)

        if config.get("deduplicate", True):
            deduped = []
            seen = set()
            for article in articles:
                key = (article.get("url") or article.get("title", "")).strip().lower()
                if key and key in seen:
                    continue
                seen.add(key)
                deduped.append(article)
            articles = deduped

        articles.sort(
            key=lambda item: (self._to_datetime(item.get("published_date", "")), float(item.get("score", 0))),
            reverse=True,
        )

        source_breakdown = {}
        for article in articles:
            domain = article.get("domain", "unknown")
            source_breakdown[domain] = source_breakdown.get(domain, 0) + 1

        state["news_config"] = config
        state["frequency"] = frequency
        state["news_data"] = articles
        state["source_breakdown"] = source_breakdown
        state["total_articles"] = len(articles)
        self.state.update(state)
        return state

    def summarize_news(self, state: dict) -> dict:
        """
        Summarize the fetched news using an LLM.
        """

        news_items = state.get("news_data", [])
        config = state.get("news_config", {})
        summary_style = config.get("summary_style", "Concise Bullet Digest")
        focus_topics = config.get("focus_topics", [])
        focus_topics_text = ", ".join(focus_topics) if focus_topics else "General AI"

        prompt_template = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    """You are an AI news analyst. Create a high-quality markdown briefing with this structure:
# {frequency_cap} AI News Summary
## Executive Summary
- 4 to 6 bullets with major signals
## Key Trends
- 3 concise trend bullets tied to evidence in the article list
## News Digest
For each date section, include bullets in this format:
- **Headline**: one sentence impact summary ([source-domain](URL))
Rules:
- Use only the provided articles.
- Sort by date descending (latest first).
- Keep writing crisp and practical for busy readers.
- If the same event appears from multiple sources, merge it into one bullet.
- Add a final section "## Watchlist" with 3 things to monitor next week.
""",
                ),
                (
                    "user",
                    "Summary style: {summary_style}\nFocus topics: {focus_topics}\nArticles:\n{articles}",
                ),
            ]
        )

        articles_str = "\n\n".join(
            [
                (
                    f"Title: {item.get('title', '')}\n"
                    f"Date: {item.get('published_date', '')}\n"
                    f"Source: {item.get('domain', '')}\n"
                    f"URL: {item.get('url', '')}\n"
                    f"Content: {item.get('content', '')}"
                )
                for item in news_items
            ]
        )

        messages = prompt_template.format_messages(
            frequency_cap=state.get("frequency", "weekly").capitalize(),
            summary_style=summary_style,
            focus_topics=focus_topics_text,
            articles=articles_str,
        )
        response = self.llm.invoke(messages)

        state["summary"] = response.content
        self.state.update(state)
        return state

    def save_result(self, state):
        frequency = state.get("frequency", "weekly")
        summary = state.get("summary", "")
        news_data = state.get("news_data", [])

        os.makedirs("./AINews", exist_ok=True)
        filename = f"./AINews/{frequency}_summary.md"
        data_filename = f"./AINews/{frequency}_summary_data.json"

        with open(filename, "w", encoding="utf-8") as file:
            file.write(summary)

        with open(data_filename, "w", encoding="utf-8") as file:
            json.dump(
                {
                    "frequency": frequency,
                    "generated_at": datetime.utcnow().isoformat() + "Z",
                    "total_articles": len(news_data),
                    "source_breakdown": state.get("source_breakdown", {}),
                    "config": state.get("news_config", {}),
                    "articles": news_data,
                },
                file,
                indent=2,
            )

        state["filename"] = filename
        state["data_filename"] = data_filename
        self.state.update(state)
        return state
