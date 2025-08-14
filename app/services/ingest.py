
"""
services/ingest.py

Provides functions for:
- fetching articles from NewsAPI / RSS (configurable)
- cleaning/extracting text (using trafilatura or fallback)
- adding articles to the existing HybridIndex
- scheduling periodic updates (uses a simple thread-based monitor)

Set your NEWSAPI_KEY as an environment variable to enable NewsAPI fetching.
"""
import os
import threading
import time
from datetime import datetime, timezone
import logging

try:
    import requests
except Exception:
    requests = None

try:
    import feedparser
except Exception:
    feedparser = None

try:
    import trafilatura
except Exception:
    trafilatura = None

logger = logging.getLogger(__name__)

def _extract_text_from_url(url):
    if trafilatura:
        try:
            downloaded = trafilatura.fetch_url(url)
            if downloaded:
                return trafilatura.extract(downloaded) or ""
        except Exception:
            logger.exception("trafilatura extraction failed")
    if requests:
        try:
            r = requests.get(url, timeout=10)
            return r.text
        except Exception:
            logger.exception("requests fetch failed")
    return ""

def normalize_article(raw, source_domain):
    art = {}
    art["url"] = raw.get("url") or raw.get("link") or raw.get("id") or ""
    art["title"] = raw.get("title") or raw.get("headline") or ""
    art["author"] = raw.get("author") or raw.get("creator") or ""
    pub = raw.get("publishedAt") or raw.get("published") or raw.get("pubDate") or raw.get("published_utc") or ""
    art["published_utc"] = pub
    art["source_domain"] = source_domain
    content = raw.get("content") or raw.get("summary") or raw.get("description") or raw.get("text") or ""
    if not content and art["url"]:
        content = _extract_text_from_url(art["url"])
    art["text"] = content or ""
    return art

def fetch_newsapi(api_key, q=None, page_size=20):
    if not requests:
        raise RuntimeError("requests library required to fetch newsapi")
    params = {
        "apiKey": api_key,
        "pageSize": page_size,
        "language": "en",
    }
    if q:
        params["q"] = q
    url = "https://newsapi.org/v2/everything" if q else "https://newsapi.org/v2/top-headlines"
    r = requests.get(url, params=params, timeout=15)
    r.raise_for_status()
    j = r.json()
    items = j.get("articles", [])
    results = []
    for it in items:
        source = it.get("source",{}) or {}
        domain = source.get("id") or source.get("name") or ""
        if domain and "." in domain:
            domain = domain.lower()
        results.append(normalize_article(it, domain or "newsapi"))
    return results

def fetch_rss(url, max_items=20):
    if not feedparser:
        raise RuntimeError("feedparser required to fetch RSS")
    d = feedparser.parse(url)
    items = d.entries[:max_items]
    results = []
    for it in items:
        domain = url.split("/")[2] if "//" in url else "rss"
        results.append(normalize_article(it, domain))
    return results

def index_articles(index, registry, articles):
    try:
        from app.services.process import recency_boost
    except ImportError:
        from services.process import recency_boost
    to_add = []
    for a in articles:
        a["recency_boost"] = recency_boost(a.get("published_utc",""))
        prior = registry.get("domains", {}).get(a.get("source_domain",""), registry.get("defaults", {})).get("factual", 0.6)
        a["source_prior"] = prior
        to_add.append(a)
    index.add_batch(to_add)
    return len(to_add)

class Monitor:
    def __init__(self, index, registry, fetch_fn, interval_min=10, name="monitor"):
        self.index = index
        self.registry = registry
        self.fetch_fn = fetch_fn
        self.interval = max(1, interval_min)
        self.thread = None
        self.running = False
        self.name = name

    def _loop(self):
        while self.running:
            try:
                logger.info("[%s] fetching...", self.name)
                articles = self.fetch_fn()
                count = index_articles(self.index, self.registry, articles)
                logger.info("[%s] fetched %d articles", self.name, count)
            except Exception:
                logger.exception("monitor loop error")
            for _ in range(self.interval * 6):
                if not self.running:
                    break
                time.sleep(10)

    def start(self):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=2)
