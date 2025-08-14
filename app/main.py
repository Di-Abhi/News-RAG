"""
News RAG Fact-Check Application
A real-time news analysis and fact-checking system
"""

import streamlit as st
import os
from typing import Dict, List, Any

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✅ Environment variables loaded from .env file")
except ImportError:
    print("⚠️ python-dotenv not installed. Install with: pip install python-dotenv")
except Exception as e:
    print(f"⚠️ Error loading .env file: {e}")

# Import services with fallback for different execution contexts
try:
    from app.services.indexer import HybridIndex
    from app.services.process import load_registry, load_samples
    from app.services.factcheck import extract_claims, build_evidence_for_claim, temporal_consistency
    from app.services.credibility import credibility_score
    from app.services.generate import compose_answer
    from app.services import ingest
    from app.services.news_sources import NewsAggregator
    from app.services.misinformation_detector import MisinformationDetector
except ImportError:
    from services.indexer import HybridIndex
    from services.process import load_registry, load_samples
    from services.factcheck import extract_claims, build_evidence_for_claim, temporal_consistency
    from services.credibility import credibility_score
    from services.generate import compose_answer
    from services import ingest
    from services.news_sources import NewsAggregator
    from services.misinformation_detector import MisinformationDetector

# Page configuration
st.set_page_config(
    page_title="News RAG Fact-Check", 
    layout="wide",
    page_icon="📰"
)

class NewsRAGApp:
    """Main application class for News RAG Fact-Check system"""
    
    def __init__(self):
        self.idx = None
        self.registry = None
        self.news_aggregator = None
        self.misinformation_detector = None
        
    def bootstrap(self):
        """Initialize all application components"""
        try:
            self.registry = load_registry()
            self.idx = HybridIndex()
            load_samples(self.idx, self.registry)
            
            self.news_aggregator = NewsAggregator()
            self.misinformation_detector = MisinformationDetector()
            
            return True
        except Exception as e:
            st.error(f"Failed to bootstrap application: {e}")
            st.error("Please check that data files exist and are accessible")
            return False
    
    def render_header(self):
        """Render the main application header"""
        st.title("📰 Real-time News RAG with Fact-Checking")
        st.markdown("**AI-powered news analysis, misinformation detection, and fact-checking**")
    
    def render_news_sources_status(self):
        """Display the status of all news sources"""
        st.markdown("### 📡 News Sources Status")
        
        source_status = self.news_aggregator.get_source_status()
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("NewsAPI", "✅" if source_status['newsapi'] else "❌")
        with col2:
            st.metric("RSS Feeds", f"{source_status['rss_feeds']} feeds")
        with col3:
            st.metric("Reddit", "✅" if source_status['reddit'] else "❌")
    
    def fetch_and_index_news(self):
        """Fetch real-time news and index it"""
        if st.button("🔄 Fetch Latest News", type="primary"):
            with st.spinner("Fetching real-time news from all sources..."):
                try:
                    articles = self.news_aggregator.fetch_all_sources(max_articles_per_source=5)
                    if articles:
                        # Convert articles to indexer format
                        formatted_articles = self._format_articles_for_indexing(articles)
                        
                        # Index new articles
                        fetched = ingest.index_articles(self.idx, self.registry, formatted_articles)
                        st.success(f"✅ Fetched and indexed {fetched} new articles!")
                        
                        # Store in session state
                        st.session_state['latest_articles'] = formatted_articles
                        st.session_state['articles_fetched'] = True
                    else:
                        st.warning("No new articles found. Check your API keys and internet connection.")
                except Exception as e:
                    st.error(f"Fetch failed: {e}")
    
    def _format_articles_for_indexing(self, articles: List[Any]) -> List[Dict]:
        """Convert NewsArticle objects to indexer format"""
        formatted = []
        for article in articles:
            formatted.append({
                'title': article.title,
                'text': article.text,
                'url': article.url,
                'source_domain': article.source_domain,
                'author': article.author,
                'published_utc': article.published_utc,
                'category': article.category
            })
        return formatted
    
    def render_misinformation_analysis(self):
        """Render the misinformation detection section"""
        st.markdown("### 🔍 Misinformation Detection")
        
        if st.session_state.get('articles_fetched') and st.session_state.get('latest_articles'):
            if st.button("🔍 Analyze for Misinformation"):
                self._run_misinformation_analysis()
            
            # Display results if available
            if 'misinformation_analysis' in st.session_state:
                self._display_misinformation_results()
    
    def _run_misinformation_analysis(self):
        """Run misinformation analysis on fetched articles"""
        with st.spinner("Running comprehensive misinformation analysis..."):
            try:
                analysis_results = []
                for article in st.session_state['latest_articles']:
                    report = self.misinformation_detector.analyze_article(article)
                    analysis_results.append({
                        'title': article['title'],
                        'report': report
                    })
                
                st.session_state['misinformation_analysis'] = analysis_results
                st.success(f"✅ Analyzed {len(analysis_results)} articles for misinformation!")
            except Exception as e:
                st.error(f"Analysis failed: {e}")
    
    def _display_misinformation_results(self):
        """Display misinformation analysis results"""
        st.markdown("**Analysis Results:**")
        for result in st.session_state['misinformation_analysis'][:3]:
            with st.expander(f"📄 {result['title'][:50]}..."):
                report = result['report']
                st.write(f"**Risk Score:** {report.overall_risk_score:.2f}/1.0")
                st.write(f"**Status:** {report.fact_check_status.upper()}")
                
                if report.signals:
                    st.write("**Signals Detected:**")
                    for signal in report.signals[:3]:
                        st.write(f"• {signal.description} ({signal.severity})")
                
                if report.recommendations:
                    st.write("**Recommendations:**")
                    for rec in report.recommendations[:2]:
                        st.write(f"• {rec}")
    
    def render_legacy_fact_checking(self):
        """Render the legacy fact-checking interface"""
        st.markdown("### 🔍 Legacy Fact-Checking")
        st.markdown("**Query existing indexed content**")
        
        col1, col2 = st.columns([3, 1])
        with col1:
            query = st.text_input(
                "Ask about a news topic or paste a claim:", 
                "Did the central bank cut rates to 2% yesterday?"
            )
        with col2:
            k = st.slider("Top-k retrieval", 4, 12, 8)
        
        if st.button("Run Fact-Check", type="primary"):
            self._run_legacy_fact_check(query, k)
    
    def _run_legacy_fact_check(self, query: str, k: int):
        """Run fact-checking on legacy indexed content"""
        with st.spinner("Retrieving evidence..."):
            results = self.idx.hybrid_search(query, k=k)
            if not results:
                st.warning("No documents in the index yet.")
                return
            
            # Extract claims and build evidence
            top_result = results[0]
            text, meta = top_result[1], top_result[2]
            claims = extract_claims(query + " " + text)
            
            claim_to_evidence = self._build_evidence_for_claims(claims, results)
            temporal_consist = self._calculate_temporal_consistency(claims, claim_to_evidence)
            
            # Calculate credibility and compose answer
            cred = credibility_score(meta, text, 
                                   [e for ev in claim_to_evidence.values() for e in ev], 
                                   temporal_consist, self.registry)
            answer = compose_answer(query, results, claim_to_evidence, cred)
            
            # Display results
            self._display_fact_check_results(answer, results, cred)
    
    def _build_evidence_for_claims(self, claims: List[str], results: List) -> Dict:
        """Build evidence for each claim"""
        claim_to_evidence = {}
        for claim in claims:
            ev = build_evidence_for_claim(claim, results)
            claim_to_evidence[claim] = ev
        return claim_to_evidence
    
    def _calculate_temporal_consistency(self, claims: List[str], claim_to_evidence: Dict) -> float:
        """Calculate temporal consistency score"""
        temporal_consist = 0.5
        if claim_to_evidence:
            all_evidence = [e for ev in claim_to_evidence.values() for e in ev]
            if all_evidence:
                temporal_consist = max(temporal_consist, 
                                     temporal_consistency(claims[0], all_evidence[0].meta))
        return temporal_consist
    
    def _display_fact_check_results(self, answer: str, results: List, cred: float):
        """Display fact-checking results"""
        left, right = st.columns([2, 1])
        
        with left:
            st.markdown(answer)
            for score, text, meta, _id in results:
                with st.expander(f"{meta.get('title')} — {meta.get('source_domain')} ({meta.get('published_utc')})"):
                    st.write(text)
                    st.json(meta)
        
        with right:
            st.metric("Credibility", f"{cred:.1f}/100")
            st.progress(min(cred/100, 1.0))
            st.caption("Score based on source reliability, evidence agreement, and temporal consistency")
    
    def render_real_time_fact_checking(self):
        """Render the real-time news fact-checking section"""
        st.markdown("### 🔍 Real-Time News Fact-Checking")
        st.markdown("**Analyze the latest fetched news articles**")
        
        if st.session_state.get('latest_articles'):
            self._render_article_selection()
        else:
            st.info("📰 No real-time articles available yet. Click 'Fetch Latest News' above to get fresh articles.")
    
    def _render_article_selection(self):
        """Render article selection interface"""
        articles = st.session_state['latest_articles']
        st.success(f"✅ {len(articles)} real-time articles available for fact-checking")
        
        # Show available articles
        st.write("**Available Articles:**")
        for i, article in enumerate(articles[:5]):
            st.write(f"{i+1}. **{article['title']}** - {article['source_domain']}")
        
        # Article selection
        article_choice = st.selectbox(
            "Choose an article to fact-check:",
            options=[f"{i+1}. {article['title'][:50]}..." for i, article in enumerate(articles[:5])],
            index=0
        )
        
        if st.button("🔍 Fact-Check Selected Article", type="primary"):
            selected_idx = int(article_choice.split('.')[0]) - 1
            selected_article = articles[selected_idx]
            self._fact_check_real_time_article(selected_article)
    
    def _fact_check_real_time_article(self, article: Dict):
        """Fact-check a real-time article"""
        with st.spinner("Analyzing article for factual accuracy..."):
            # Extract claims and build evidence
            claims = extract_claims(article['text'])
            claim_to_evidence = {}
            
            for claim in claims:
                evidence_results = self.idx.hybrid_search(claim, k=5)
                if evidence_results:
                    ev = build_evidence_for_claim(claim, evidence_results)
                    claim_to_evidence[claim] = ev
            
            # Calculate credibility
            temporal_consist = self._calculate_temporal_consistency(claims, claim_to_evidence)
            article_meta = {
                'source_domain': article['source_domain'],
                'published_utc': article['published_utc'],
                'title': article['title'],
                'url': article['url']
            }
            
            cred = credibility_score(article_meta, article['text'], 
                                   [e for ev in claim_to_evidence.values() for e in ev], 
                                   temporal_consist, self.registry)
            
            # Display results
            self._display_real_time_fact_check_results(article, claims, claim_to_evidence, cred)
    
    def _display_real_time_fact_check_results(self, article: Dict, claims: List[str], 
                                           claim_to_evidence: Dict, cred: float):
        """Display real-time fact-checking results"""
        st.markdown(f"### 📊 Fact-Check Results for: {article['title']}")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.write(f"**Source:** {article['source_domain']}")
            st.write(f"**Published:** {article['published_utc']}")
            st.write(f"**Claims Found:** {len(claims)}")
            
            if claims:
                st.write("**Claims Identified:**")
                for i, claim in enumerate(claims[:3]):
                    st.write(f"{i+1}. {claim}")
            
            if claim_to_evidence:
                st.write("**Evidence Analysis:**")
                for claim, evidence in list(claim_to_evidence.items())[:3]:
                    if evidence:
                        st.write(f"• **{claim[:50]}...** → {len(evidence)} supporting sources")
                    else:
                        st.write(f"• **{claim[:50]}...** → No supporting evidence found")
        
        with col2:
            st.metric("Credibility Score", f"{cred:.1f}/100")
            st.progress(min(cred/100, 1.0))
            
            if cred >= 80:
                st.success("✅ High credibility")
            elif cred >= 60:
                st.warning("⚠️ Medium credibility")
            else:
                st.error("❌ Low credibility")
            
            st.caption("Score based on source reliability, evidence support, and temporal consistency")
    
    def run(self):
        """Main application runner"""
        # Bootstrap the application
        if not self.bootstrap():
            st.error("Application failed to initialize. Please check the error messages above.")
            st.stop()
        
        # Render the application
        self.render_header()
        self.render_news_sources_status()
        
        # Main functionality
        self.fetch_and_index_news()
        self.render_misinformation_analysis()
        
        # Fact-checking sections
        st.markdown("---")
        self.render_legacy_fact_checking()
        
        st.markdown("---")
        self.render_real_time_fact_checking()

# Run the application
if __name__ == "__main__":
    app = NewsRAGApp()
    app.run()
