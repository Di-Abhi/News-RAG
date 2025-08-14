"""
Advanced misinformation detection algorithms
Combines multiple detection methods for robust fact-checking
"""

import re
import json
import logging
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime, timezone
import numpy as np
from textblob import TextBlob
import requests

logger = logging.getLogger(__name__)

@dataclass
class MisinformationSignal:
    """Signal indicating potential misinformation"""
    signal_type: str
    confidence: float
    description: str
    evidence: str
    severity: str  # 'low', 'medium', 'high', 'critical'

@dataclass
class MisinformationReport:
    """Complete misinformation analysis report"""
    article_id: str
    overall_risk_score: float
    signals: List[MisinformationSignal]
    recommendations: List[str]
    fact_check_status: str  # 'verified', 'unverified', 'misleading', 'false'

class LinguisticDetector:
    """Detect misinformation based on linguistic patterns"""
    
    def __init__(self):
        # Suspicious language patterns
        self.suspicious_patterns = {
            'sensationalism': [
                r'\b(shocking|incredible|amazing|unbelievable|stunning)\b',
                r'\b(never seen before|first time ever|exclusive)\b',
                r'\b(you won\'t believe|this will shock you)\b'
            ],
            'conspiracy_language': [
                r'\b(they don\'t want you to know|hidden truth|secret)\b',
                r'\b(cover up|suppressed|mainstream media won\'t tell)\b',
                r'\b(deep state|elite|global conspiracy)\b'
            ],
            'emotional_manipulation': [
                r'\b(outrageous|disgusting|horrifying|terrifying)\b',
                r'\b(urgent|breaking|developing|just in)\b',
                r'\b(act now|don\'t wait|limited time)\b'
            ],
            'uncertainty_markers': [
                r'\b(allegedly|reportedly|rumored|sources say)\b',
                r'\b(may|might|could|possibly)\b',
                r'\b(unconfirmed|unverified|anonymous sources)\b'
            ]
        }
        
        # Factual language patterns (positive signals)
        self.factual_patterns = [
            r'\b(according to|data shows|research indicates)\b',
            r'\b(official statement|confirmed|verified)\b',
            r'\b(statistics|study|analysis|report)\b',
            r'\b(experts say|scientists|researchers)\b'
        ]
    
    def analyze_text(self, text: str) -> List[MisinformationSignal]:
        """Analyze text for linguistic misinformation signals"""
        signals = []
        text_lower = text.lower()
        
        # Check for suspicious patterns
        for category, patterns in self.suspicious_patterns.items():
            for pattern in patterns:
                matches = re.findall(pattern, text_lower)
                if matches:
                    confidence = min(0.8, len(matches) * 0.3)
                    severity = 'high' if confidence > 0.6 else 'medium'
                    
                    signal = MisinformationSignal(
                        signal_type=f"linguistic_{category}",
                        confidence=confidence,
                        description=f"Found {len(matches)} instances of {category} language",
                        evidence=f"Patterns: {', '.join(matches[:3])}",
                        severity=severity
                    )
                    signals.append(signal)
        
        # Check for factual language (positive signals)
        factual_count = 0
        for pattern in self.factual_patterns:
            factual_count += len(re.findall(pattern, text_lower))
        
        if factual_count > 0:
            confidence = min(0.6, factual_count * 0.2)
            signal = MisinformationSignal(
                signal_type="linguistic_factual",
                confidence=confidence,
                description=f"Found {factual_count} instances of factual language",
                evidence="Uses credible language markers",
                severity="low"
            )
            signals.append(signal)
        
        return signals

class SourceCredibilityDetector:
    """Detect misinformation based on source credibility"""
    
    def __init__(self):
        # Known reliable sources
        self.reliable_sources = {
            'bbc.com', 'reuters.com', 'apnews.com', 'npr.org',
            'nytimes.com', 'washingtonpost.com', 'wsj.com',
            'theguardian.com', 'economist.com', 'nature.com'
        }
        
        # Known unreliable sources
        self.unreliable_sources = {
            'infowars.com', 'breitbart.com', 'naturalnews.com',
            'beforeitsnews.com', 'veteranstoday.com'
        }
        
        # Suspicious domain patterns
        self.suspicious_domains = [
            r'\.wordpress\.com$', r'\.blogspot\.com$', r'\.tumblr\.com$',
            r'\.weebly\.com$', r'\.wixsite\.com$', r'\.squarespace\.com$'
        ]
    
    def analyze_source(self, domain: str, author: str = None) -> List[MisinformationSignal]:
        """Analyze source credibility"""
        signals = []
        domain_lower = domain.lower()
        
        # Check if source is known reliable
        if domain_lower in self.reliable_sources:
            signal = MisinformationSignal(
                signal_type="source_reliable",
                confidence=0.9,
                description="Source is a known reliable news outlet",
                evidence=f"Domain: {domain}",
                severity="low"
            )
            signals.append(signal)
        
        # Check if source is known unreliable
        elif domain_lower in self.unreliable_sources:
            signal = MisinformationSignal(
                signal_type="source_unreliable",
                confidence=0.9,
                description="Source is a known unreliable outlet",
                evidence=f"Domain: {domain}",
                severity="critical"
            )
            signals.append(signal)
        
        # Check for suspicious domain patterns
        for pattern in self.suspicious_domains:
            if re.search(pattern, domain_lower):
                signal = MisinformationSignal(
                    signal_type="source_suspicious_domain",
                    confidence=0.7,
                    description="Source uses suspicious domain pattern",
                    evidence=f"Domain: {domain}",
                    severity="medium"
                )
                signals.append(signal)
                break
        
        # Check for anonymous or suspicious authors
        if author and author.lower() in ['anonymous', 'anon', 'staff', 'editorial']:
            signal = MisinformationSignal(
                signal_type="source_anonymous_author",
                confidence=0.6,
                description="Article has anonymous or generic author",
                evidence=f"Author: {author}",
                severity="medium"
            )
            signals.append(signal)
        
        return signals

class TemporalConsistencyDetector:
    """Detect misinformation based on temporal inconsistencies"""
    
    def __init__(self):
        self.time_patterns = [
            r'(\d{1,2}:\d{2}\s*(?:AM|PM|am|pm))',
            r'(\d{1,2}:\d{2})',
            r'(\d{1,2}\s*(?:AM|PM|am|pm))',
            r'(yesterday|today|tomorrow)',
            r'(\d{1,2}\s+(?:hours?|days?|weeks?|months?|years?)\s+ago)',
            r'(\d{1,2}\s+(?:hours?|days?|weeks?|months?|years?)\s+from\s+now)'
        ]
    
    def analyze_temporal_consistency(self, text: str, published_date: str = None) -> List[MisinformationSignal]:
        """Analyze temporal consistency of claims"""
        signals = []
        
        # Extract time references
        time_references = []
        for pattern in self.time_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            time_references.extend(matches)
        
        if not time_references:
            return signals
        
        # Check for conflicting time references
        if len(time_references) > 1:
            # Simple check for obvious conflicts
            if any('yesterday' in ref.lower() for ref in time_references) and \
               any('tomorrow' in ref.lower() for ref in time_references):
                signal = MisinformationSignal(
                    signal_type="temporal_conflict",
                    confidence=0.8,
                    description="Conflicting time references found",
                    evidence=f"References: {', '.join(time_references)}",
                    severity="high"
                )
                signals.append(signal)
        
        # Check for future claims in past tense
        future_indicators = ['will', 'going to', 'planning to', 'scheduled to']
        past_tense_indicators = ['was', 'were', 'had', 'did', 'said']
        
        text_lower = text.lower()
        has_future_claim = any(indicator in text_lower for indicator in future_indicators)
        has_past_tense = any(indicator in text_lower for indicator in past_tense_indicators)
        
        if has_future_claim and has_past_tense:
            signal = MisinformationSignal(
                signal_type="temporal_tense_conflict",
                confidence=0.6,
                description="Mixed past and future tense in claims",
                evidence="Article mixes past and future tense",
                severity="medium"
            )
            signals.append(signal)
        
        return signals

class SentimentAnalyzer:
    """Analyze sentiment for potential bias detection"""
    
    def __init__(self):
        pass
    
    def analyze_sentiment(self, text: str) -> MisinformationSignal:
        """Analyze text sentiment for bias detection"""
        try:
            blob = TextBlob(text)
            sentiment_score = blob.sentiment.polarity
            
            if abs(sentiment_score) > 0.7:
                bias_type = "strongly negative" if sentiment_score < 0 else "strongly positive"
                severity = "medium" if abs(sentiment_score) > 0.8 else "low"
                
                signal = MisinformationSignal(
                    signal_type="sentiment_bias",
                    confidence=min(0.8, abs(sentiment_score)),
                    description=f"Article shows {bias_type} sentiment bias",
                    evidence=f"Sentiment score: {sentiment_score:.2f}",
                    severity=severity
                )
                return signal
            
            return None
            
        except Exception as e:
            logger.error(f"Sentiment analysis failed: {e}")
            return None

class FactCheckAPIDetector:
    """Integrate with external fact-checking APIs"""
    
    def __init__(self):
        self.factcheck_api_key = None  # Would need API key for production
        self.base_url = "https://factcheck.org/api/v1"
    
    def check_claim(self, claim: str) -> Optional[MisinformationSignal]:
        """Check claim against fact-checking database"""
        # This is a placeholder - would need actual API integration
        # For now, return None to indicate no external verification
        return None

class MisinformationDetector:
    """Main misinformation detection orchestrator"""
    
    def __init__(self):
        self.linguistic_detector = LinguisticDetector()
        self.source_detector = SourceCredibilityDetector()
        self.temporal_detector = TemporalConsistencyDetector()
        self.sentiment_analyzer = SentimentAnalyzer()
        self.factcheck_api = FactCheckAPIDetector()
    
    def analyze_article(self, article_data: Dict) -> MisinformationReport:
        """Perform comprehensive misinformation analysis"""
        signals = []
        
        # Extract article components
        title = article_data.get('title', '')
        text = article_data.get('text', '')
        source_domain = article_data.get('source_domain', '')
        author = article_data.get('author', '')
        published_date = article_data.get('published_utc', '')
        
        # Combine title and text for analysis
        full_text = f"{title}. {text}"
        
        # Run all detectors
        signals.extend(self.linguistic_detector.analyze_text(full_text))
        signals.extend(self.source_detector.analyze_source(source_domain, author))
        signals.extend(self.temporal_detector.analyze_temporal_consistency(full_text, published_date))
        
        # Sentiment analysis
        sentiment_signal = self.sentiment_analyzer.analyze_sentiment(full_text)
        if sentiment_signal:
            signals.append(sentiment_signal)
        
        # Calculate overall risk score
        risk_score = self._calculate_risk_score(signals)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(signals, risk_score)
        
        # Determine fact-check status
        fact_check_status = self._determine_fact_check_status(risk_score, signals)
        
        return MisinformationReport(
            article_id=article_data.get('url', ''),
            overall_risk_score=risk_score,
            signals=signals,
            recommendations=recommendations,
            fact_check_status=fact_check_status
        )
    
    def _calculate_risk_score(self, signals: List[MisinformationSignal]) -> float:
        """Calculate overall risk score (0-1)"""
        if not signals:
            return 0.0
        
        # Weight signals by severity
        severity_weights = {
            'low': 0.1,
            'medium': 0.3,
            'high': 0.6,
            'critical': 1.0
        }
        
        total_weighted_score = 0.0
        total_weight = 0.0
        
        for signal in signals:
            weight = severity_weights.get(signal.severity, 0.3)
            total_weighted_score += signal.confidence * weight
            total_weight += weight
        
        if total_weight == 0:
            return 0.0
        
        return min(1.0, total_weighted_score / total_weight)
    
    def _generate_recommendations(self, signals: List[MisinformationSignal], risk_score: float) -> List[str]:
        """Generate recommendations based on analysis"""
        recommendations = []
        
        if risk_score > 0.7:
            recommendations.append("High risk of misinformation - verify all claims independently")
        elif risk_score > 0.4:
            recommendations.append("Moderate risk - cross-reference with reliable sources")
        else:
            recommendations.append("Low risk - appears credible but always verify important claims")
        
        # Specific recommendations based on signals
        for signal in signals:
            if signal.signal_type == "source_unreliable":
                recommendations.append("Source has history of unreliable reporting")
            elif signal.signal_type == "linguistic_sensationalism":
                recommendations.append("Article uses sensationalist language - verify claims")
            elif signal.signal_type == "temporal_conflict":
                recommendations.append("Conflicting time references detected - verify timeline")
        
        return recommendations
    
    def _determine_fact_check_status(self, risk_score: float, signals: List[MisinformationSignal]) -> str:
        """Determine overall fact-check status"""
        if risk_score > 0.8:
            return "false"
        elif risk_score > 0.6:
            return "misleading"
        elif risk_score > 0.3:
            return "unverified"
        else:
            return "verified"
