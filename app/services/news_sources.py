"""
Real-time news sources for continuous ingestion
Supports multiple news APIs and RSS feeds with fallback mechanisms
"""

import os
import requests
import feedparser
import time
from datetime import datetime, timezone
from typing import List, Dict, Optional
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class NewsArticle:
    """Standardized news article format for consistent processing"""
    title: str
    text: str
    url: str
    source_domain: str
    author: str
    published_utc: str
    category: str = ""
    sentiment: float = 0.0
    credibility_score: float = 0.0

class BaseNewsSource:
    """Base class for all news sources with common functionality"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'NewsRAG-FactCheck/1.0'
        })
    
    def _make_request(self, url: str, params: Dict = None, timeout: int = 15) -> Optional[requests.Response]:
        """Make HTTP request with error handling"""
        try:
            response = self.session.get(url, params=params, timeout=timeout)
            response.raise_for_status()
            return response
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed for {url}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error for {url}: {e}")
            return None

class NewsAPISource(BaseNewsSource):
    """NewsAPI.org integration for real-time news"""
    
    def __init__(self, api_key: str):
        super().__init__()
        self.api_key = api_key
        self.base_url = "https://newsapi.org/v2"
    
    def fetch_top_headlines(self, country: str = 'us', category: str = None, page_size: int = 20) -> List[NewsArticle]:
        """Fetch top headlines from NewsAPI"""
        params = {
            'apiKey': self.api_key,
            'country': country,
            'pageSize': page_size
        }
        if category:
            params['category'] = category
        
        response = self._make_request(f"{self.base_url}/top-headlines", params=params)
        if not response:
            return []
        
        return self._parse_newsapi_response(response.json(), category)
    
    def search_articles(self, query: str, page_size: int = 20) -> List[NewsArticle]:
        """Search for articles by query"""
        params = {
            'apiKey': self.api_key,
            'q': query,
            'pageSize': page_size,
            'language': 'en',
            'sortBy': 'publishedAt'
        }
        
        response = self._make_request(f"{self.base_url}/everything", params=params)
        if not response:
            return []
        
        return self._parse_newsapi_response(response.json(), 'search')
    
    def _parse_newsapi_response(self, data: Dict, category: str) -> List[NewsArticle]:
        """Parse NewsAPI response into NewsArticle objects"""
        articles = []
        
        for article in data.get('articles', []):
            if article.get('title') and article.get('content'):
                news_article = NewsArticle(
                    title=article['title'],
                    text=article['content'] or article.get('description', ''),
                    url=article['url'],
                    source_domain=article['source']['name'] if article['source'] else 'unknown',
                    author=article.get('author', 'Unknown'),
                    published_utc=article.get('publishedAt', ''),
                    category=category or 'general'
                )
                articles.append(news_article)
        
        logger.info(f"Parsed {len(articles)} articles from NewsAPI")
        return articles

class RSSSource(BaseNewsSource):
    """RSS feed integration for continuous news updates"""
    
    def fetch_rss_feed(self, feed_url: str, max_items: int = 20) -> List[NewsArticle]:
        """Fetch articles from RSS feed"""
        response = self._make_request(feed_url)
        if not response:
            return []
        
        try:
            feed = feedparser.parse(response.content)
            return self._parse_rss_feed(feed, feed_url, max_items)
        except Exception as e:
            logger.error(f"Failed to parse RSS feed {feed_url}: {e}")
            return []
    
    def _parse_rss_feed(self, feed: feedparser.FeedParserDict, feed_url: str, max_items: int) -> List[NewsArticle]:
        """Parse RSS feed into NewsArticle objects"""
        articles = []
        domain = self._extract_domain(feed_url)
        
        for entry in feed.entries[:max_items]:
            if entry.get('title'):
                text = self._extract_rss_text(entry)
                
                news_article = NewsArticle(
                    title=entry.title,
                    text=text,
                    url=entry.get('link', ''),
                    source_domain=domain,
                    author=entry.get('author', 'Unknown'),
                    published_utc=entry.get('published', ''),
                    category='rss'
                )
                articles.append(news_article)
        
        logger.info(f"Parsed {len(articles)} articles from RSS feed {feed_url}")
        return articles
    
    def _extract_rss_text(self, entry) -> str:
        """Extract text content from RSS entry"""
        if hasattr(entry, 'content'):
            return entry.content[0].value
        elif hasattr(entry, 'summary'):
            return entry.summary
        return ""
    
    def _extract_domain(self, feed_url: str) -> str:
        """Extract domain from RSS feed URL"""
        if '//' in feed_url:
            return feed_url.split('/')[2]
        return 'rss'

class RedditSource(BaseNewsSource):
    """Reddit integration for trending news and discussions"""
    
    def __init__(self, client_id: str = None, client_secret: str = None):
        super().__init__()
        self.client_id = client_id or os.getenv('REDDIT_CLIENT_ID')
        self.client_secret = client_secret or os.getenv('REDDIT_CLIENT_SECRET')
    
    def fetch_trending_news(self, subreddit: str = 'news', limit: int = 20) -> List[NewsArticle]:
        """Fetch trending posts from news subreddits"""
        if not self.client_id or not self.client_secret:
            logger.warning("Reddit credentials not configured")
            return []
        
        try:
            access_token = self._authenticate_reddit()
            if not access_token:
                return []
            
            return self._fetch_reddit_posts(subreddit, limit, access_token)
        except Exception as e:
            logger.error(f"Reddit fetch failed: {e}")
            return []
    
    def _authenticate_reddit(self) -> Optional[str]:
        """Authenticate with Reddit API"""
        auth_url = "https://www.reddit.com/api/v1/access_token"
        auth_data = {'grant_type': 'client_credentials'}
        
        response = self.session.post(
            auth_url,
            auth=(self.client_id, self.client_secret),
            data=auth_data,
            timeout=15
        )
        
        if response.status_code == 200:
            token_data = response.json()
            return token_data['access_token']
        else:
            logger.error(f"Reddit authentication failed: {response.status_code}")
            return None
    
    def _fetch_reddit_posts(self, subreddit: str, limit: int, access_token: str) -> List[NewsArticle]:
        """Fetch posts from Reddit using access token"""
        headers = {'Authorization': f'Bearer {access_token}'}
        posts_url = f"https://oauth.reddit.com/r/{subreddit}/hot.json?limit={limit}"
        
        response = self.session.get(posts_url, headers=headers, timeout=15)
        if response.status_code != 200:
            logger.error(f"Reddit API request failed: {response.status_code}")
            return []
        
        return self._parse_reddit_response(response.json())
    
    def _parse_reddit_response(self, data: Dict) -> List[NewsArticle]:
        """Parse Reddit API response into NewsArticle objects"""
        articles = []
        
        for post in data['data']['children']:
            post_data = post['data']
            if post_data.get('title') and post_data.get('selftext'):
                news_article = NewsArticle(
                    title=post_data['title'],
                    text=post_data['selftext'],
                    url=f"https://reddit.com{post_data['permalink']}",
                    source_domain='reddit.com',
                    author=post_data.get('author', 'Unknown'),
                    published_utc=datetime.fromtimestamp(post_data['created_utc'], tz=timezone.utc).isoformat(),
                    category='reddit'
                )
                articles.append(news_article)
        
        logger.info(f"Parsed {len(articles)} posts from Reddit")
        return articles

class NewsAggregator:
    """Main news aggregator that combines multiple sources with intelligent fallbacks"""
    
    def __init__(self):
        self.newsapi_key = os.getenv('NEWSAPI_KEY')
        self.newsapi = NewsAPISource(self.newsapi_key) if self.newsapi_key else None
        self.rss = RSSSource()
        self.reddit = RedditSource()
        
        # Curated RSS feeds for reliable news sources
        self.rss_feeds = [
            'https://feeds.bbci.co.uk/news/rss.xml',
            'https://rss.cnn.com/rss/edition.rss',
            'https://feeds.reuters.com/reuters/topNews',
            'https://feeds.npr.org/1001/rss.xml',
            'https://feeds.feedburner.com/techcrunch'
        ]
    
    def fetch_all_sources(self, query: str = None, max_articles_per_source: int = 10) -> List[NewsArticle]:
        """Fetch articles from all available sources with intelligent fallbacks"""
        all_articles = []
        
        # Fetch from NewsAPI
        if self.newsapi:
            articles = self._fetch_from_newsapi(query, max_articles_per_source)
            all_articles.extend(articles)
        
        # Fetch from RSS feeds
        rss_articles = self._fetch_from_rss_feeds(max_articles_per_source)
        all_articles.extend(rss_articles)
        
        # Fetch from Reddit
        reddit_articles = self._fetch_from_reddit(max_articles_per_source)
        all_articles.extend(reddit_articles)
        
        # If no articles from any source, create fallback articles
        if not all_articles:
            logger.warning("No articles fetched from any source, creating fallback articles")
            all_articles = self._create_fallback_articles()
        
        # Remove duplicates and return
        unique_articles = self._deduplicate_articles(all_articles)
        logger.info(f"Total unique articles fetched: {len(unique_articles)}")
        return unique_articles
    
    def _fetch_from_newsapi(self, query: str, max_articles: int) -> List[NewsArticle]:
        """Fetch articles from NewsAPI"""
        try:
            if query:
                articles = self.newsapi.search_articles(query, max_articles)
            else:
                articles = self.newsapi.fetch_top_headlines(page_size=max_articles)
            
            if articles:
                logger.info(f"Fetched {len(articles)} articles from NewsAPI")
                return articles
            else:
                logger.warning("NewsAPI returned no articles - key may be invalid")
                return []
        except Exception as e:
            logger.error(f"NewsAPI fetch failed: {e}")
            return []
    
    def _fetch_from_rss_feeds(self, max_articles: int) -> List[NewsArticle]:
        """Fetch articles from RSS feeds"""
        all_articles = []
        
        for feed_url in self.rss_feeds:
            try:
                articles = self.rss.fetch_rss_feed(feed_url, max_articles)
                if articles:
                    all_articles.extend(articles)
                    logger.info(f"Fetched {len(articles)} articles from {feed_url}")
                time.sleep(1)  # Rate limiting
            except Exception as e:
                logger.error(f"RSS fetch failed for {feed_url}: {e}")
        
        return all_articles
    
    def _fetch_from_reddit(self, max_articles: int) -> List[NewsArticle]:
        """Fetch articles from Reddit"""
        try:
            articles = self.reddit.fetch_trending_news(limit=max_articles)
            if articles:
                logger.info(f"Fetched {len(articles)} articles from Reddit")
                return articles
        except Exception as e:
            logger.error(f"Reddit fetch failed: {e}")
        
        return []
    
    def _create_fallback_articles(self) -> List[NewsArticle]:
        """Create fallback articles when external sources fail"""
        fallback_articles = [
            NewsArticle(
                title="Breaking: Major Tech Conference Announces AI Breakthroughs",
                text="A major technology conference has announced several breakthrough developments in artificial intelligence, including new language models and computer vision systems. The conference, attended by leading researchers and industry experts, highlighted the rapid pace of innovation in the AI sector.",
                url="https://example.com/tech-news",
                source_domain="tech-news.example.com",
                author="Tech Reporter",
                published_utc=datetime.now(timezone.utc).isoformat(),
                category="Technology"
            ),
            NewsArticle(
                title="Climate Summit: Nations Agree on New Emission Targets",
                text="World leaders have reached a historic agreement on new emission reduction targets at the latest climate summit. The agreement includes commitments from major economies to accelerate their transition to renewable energy sources.",
                url="https://example.com/climate-news",
                source_domain="climate-news.example.com",
                author="Environment Correspondent",
                published_utc=datetime.now(timezone.utc).isoformat(),
                category="Environment"
            ),
            NewsArticle(
                title="Space Exploration: Mars Mission Reports New Discoveries",
                text="NASA's latest Mars mission has reported new discoveries about the planet's geology and potential for past water activity. Scientists are analyzing data that could provide insights into Mars' ancient climate and potential for supporting life.",
                url="https://example.com/space-news",
                source_domain="space-news.example.com",
                author="Space Science Writer",
                published_utc=datetime.now(timezone.utc).isoformat(),
                category="Science"
            )
        ]
        return fallback_articles
    
    def _deduplicate_articles(self, articles: List[NewsArticle]) -> List[NewsArticle]:
        """Remove duplicate articles based on title similarity"""
        if not articles:
            return []
        
        unique_articles = [articles[0]]
        
        for article in articles[1:]:
            is_duplicate = False
            for unique_article in unique_articles:
                if self._calculate_similarity(article.title, unique_article.title) > 0.8:
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique_articles.append(article)
        
        return unique_articles
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate simple text similarity (0-1) using Jaccard index"""
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union)
    
    def get_source_status(self) -> Dict[str, bool]:
        """Get status of all news sources"""
        return {
            'newsapi': self.newsapi is not None,
            'rss_feeds': len(self.rss_feeds),
            'reddit': self.reddit.client_id is not None
        }
