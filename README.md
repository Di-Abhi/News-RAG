# 📰 News RAG Fact-Check System

A real-time news analysis and fact-checking system powered by AI, designed to detect misinformation and provide evidence-based credibility assessments.

## 🚀 Features

### **Real-Time News Ingestion**
- **NewsAPI Integration**: Fetch breaking news from 80,000+ sources
- **RSS Feed Support**: Continuous updates from BBC, CNN, Reuters, NPR, TechCrunch
- **Reddit Integration**: Trending discussions and community insights
- **Fallback System**: Intelligent fallback articles when external sources fail

### **AI-Powered Fact-Checking**
- **Claim Extraction**: Automatically identify factual statements in news articles
- **Evidence Building**: Find supporting or refuting evidence from indexed content
- **Credibility Scoring**: Multi-factor assessment (source reliability, evidence support, temporal consistency)
- **HTML Content Cleaning**: Robust handling of mixed content types

### **Misinformation Detection**
- **Linguistic Analysis**: Detect suspicious language patterns
- **Source Credibility**: Assess reliability of news sources
- **Temporal Consistency**: Check for time-based contradictions
- **Sentiment Analysis**: Identify potential bias indicators

### **User Interface**
- **Streamlit Web App**: Clean, intuitive interface
- **Real-Time Updates**: Live news fetching and analysis
- **Interactive Fact-Checking**: Query specific claims or articles
- **Visual Analytics**: Credibility scores, evidence breakdowns, and recommendations

## 🏗️ Architecture

### **Core Components**

```
app/
├── main.py                 # Main Streamlit application
├── services/
│   ├── indexer.py         # Hybrid search (vector + BM25)
│   ├── news_sources.py    # News aggregation and fetching
│   ├── factcheck.py       # Claim extraction and evidence building
│   ├── credibility.py     # Source and content credibility scoring
│   ├── generate.py        # Answer composition and formatting
│   ├── process.py         # Data loading and preprocessing
│   ├── ingest.py          # Article indexing and management
│   └── misinformation_detector.py  # Misinformation detection algorithms
├── configs/               # Configuration files
└── data/                  # Sample data and source registry
```

### **Technology Stack**
- **Backend**: Python 3.8+
- **Web Framework**: Streamlit
- **Vector Database**: ChromaDB
- **Search**: Hybrid (Vector + BM25)
- **NLP**: TextBlob, custom claim extraction
- **APIs**: NewsAPI, Reddit API, RSS feeds

## 🛠️ Installation

### **Prerequisites**
- Python 3.8 or higher
- pip package manager
- Git

### **Setup Steps**

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd news-rag-factcheck-updated
   ```

2. **Create virtual environment**
   ```bash
   python -m venv .venv
   
   # Windows
   .venv\Scripts\activate
   
   # macOS/Linux
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   Create a `.env` file in the project root:
   ```bash
   # NewsAPI.org - Get free API key from https://newsapi.org/
   NEWSAPI_KEY=your_newsapi_key_here
   
   # Reddit API - Get from https://www.reddit.com/prefs/apps
   REDDIT_CLIENT_ID=your_reddit_client_id_here
   REDDIT_CLIENT_SECRET=your_reddit_client_secret_here
   ```

5. **Get API Keys**
   - **NewsAPI**: [Sign up here](https://newsapi.org/) (free tier: 1,000 requests/day)
   - **Reddit**: [Create app here](https://www.reddit.com/prefs/apps)

## 🚀 Usage

### **Starting the Application**
```bash
streamlit run app/main.py
```

The application will be available at `http://localhost:8501`

### **Using the System**

1. **Fetch Latest News**
   - Click "🔄 Fetch Latest News" to get real-time articles
   - System will automatically index new content

2. **Analyze for Misinformation**
   - Click "🔍 Analyze for Misinformation" on fetched articles
   - Get risk scores and detection signals

3. **Fact-Check Claims**
   - Use "Legacy Fact-Checking" for existing indexed content
   - Use "Real-Time News Fact-Checking" for fresh articles
   - Get credibility scores and evidence breakdowns

4. **Monitor Sources**
   - View status of all news sources
   - Track API health and RSS feed status

## 🔧 Configuration

### **Customizing RSS Feeds**
Edit `app/services/news_sources.py`:
```python
self.rss_feeds = [
    'https://your-feed-1.com/rss.xml',
    'https://your-feed-2.com/rss.xml',
    # Add your preferred feeds
]
```

### **Adjusting Credibility Weights**
Modify `app/services/credibility.py` to adjust scoring factors:
```python
# Source reliability weights
SOURCE_WEIGHTS = {
    'reuters.com': 0.9,
    'bbc.com': 0.85,
    'ap.org': 0.8,
    # Add your source preferences
}
```

### **Changing Search Parameters**
Update `app/main.py` to modify search behavior:
```python
# Adjust retrieval parameters
k = st.slider("Top-k retrieval", 4, 20, 8)
```

## 📊 Performance

### **System Requirements**
- **RAM**: 4GB+ (8GB recommended)
- **Storage**: 2GB+ for article database
- **CPU**: Multi-core processor recommended

### **Performance Metrics**
- **News Fetching**: 5-10 seconds for 5 articles
- **Fact-Checking**: 2-5 seconds per claim
- **Misinformation Detection**: 3-7 seconds per article
- **Search Response**: <1 second for indexed content

### **Scalability Features**
- **Caching**: Streamlit caching for repeated operations
- **Batch Processing**: Efficient handling of multiple articles
- **Fallback Mechanisms**: Graceful degradation when APIs fail
- **Memory Management**: Optimized for large document collections

## 🧪 Testing

### **Running Tests**
```bash
# Test core functionality
python -c "from app.main import NewsRAGApp; print('✅ System ready')"

# Test news fetching
python -c "from app.services.news_sources import NewsAggregator; na = NewsAggregator(); print('✅ News sources ready')"
```

### **API Testing**
```bash
# Test NewsAPI key
curl "https://newsapi.org/v2/top-headlines?apiKey=YOUR_KEY&country=us&pageSize=1"
```

## 🔍 Troubleshooting

### **Common Issues**

1. **"No module named 'app'" Error**
   - Run from project root directory
   - Ensure virtual environment is activated

2. **NewsAPI 401 Unauthorized**
   - Check API key in `.env` file
   - Verify key is active at [NewsAPI dashboard](https://newsapi.org/account)

3. **RSS Feed Failures**
   - Check internet connection
   - Some feeds may be temporarily unavailable
   - System will use fallback articles

4. **Memory Issues**
   - Reduce `max_articles_per_source` in news fetching
   - Clear Streamlit cache if needed

### **Debug Mode**
Enable verbose logging by setting environment variable:
```bash
export LOG_LEVEL=DEBUG
```

## 🤝 Contributing

### **Development Setup**
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

### **Code Style**
- Follow PEP 8 guidelines
- Add type hints where possible
- Include docstrings for all functions
- Use meaningful variable names

### **Testing Guidelines**
- Test with different news sources
- Verify fact-checking accuracy
- Check error handling scenarios
- Validate UI responsiveness

## 📈 Roadmap

### **Planned Features**
- [ ] **Multi-language Support**: Non-English news analysis
- [ ] **Image Analysis**: Fact-checking visual content
- [ ] **Social Media Integration**: Twitter, Facebook fact-checking
- [ ] **Advanced NLP**: BERT-based claim extraction
- [ ] **Real-time Alerts**: Misinformation notifications
- [ ] **API Endpoints**: RESTful API for external integration

### **Performance Improvements**
- [ ] **Vector Database Optimization**: Better indexing strategies
- [ ] **Caching Layer**: Redis integration for faster responses
- [ ] **Async Processing**: Background task processing
- [ ] **CDN Integration**: Faster content delivery

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **NewsAPI.org** for providing news data
- **Streamlit** for the excellent web framework
- **ChromaDB** for vector database capabilities
- **OpenAI** for embedding models
- **TextBlob** for sentiment analysis

## 📞 Support

### **Getting Help**
- **Issues**: Create a GitHub issue
- **Discussions**: Use GitHub Discussions
- **Documentation**: Check this README and code comments

### **Community**
- **Discord**: Join our community server
- **Twitter**: Follow for updates
- **Blog**: Read our technical blog

---

**Built with ❤️ for truth and accuracy in news media**

*Last updated: August 2025*