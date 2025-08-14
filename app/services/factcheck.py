"""
Fact-checking service for news articles
Provides claim extraction, evidence building, and stance detection
"""

from dataclasses import dataclass
from typing import List, Dict, Optional
import re
from datetime import datetime, timezone

# Stance constants
SUPPORT = "supports"
REFUTE = "refutes"
INSUFF = "insufficient"

@dataclass
class Evidence:
    """Evidence object for fact-checking claims"""
    text: str
    meta: Dict
    stance: str
    reason: str

class TextCleaner:
    """Utility class for cleaning and normalizing text content"""
    
    @staticmethod
    def clean_html(text: str) -> str:
        """Remove HTML tags and clean up text"""
        if '<' in text and '>' in text:
            # Remove HTML tags
            text = re.sub(r'<[^>]+>', '', text)
            # Clean up extra whitespace
            text = re.sub(r'\s+', ' ', text).strip()
        return text
    
    @staticmethod
    def normalize_text(text: str) -> str:
        """Normalize text for consistent processing"""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        # Remove special characters that might interfere with processing
        text = re.sub(r'[^\w\s\.\,\!\?\-\:\;]', '', text)
        return text

class ClaimExtractor:
    """Extract factual claims from text content"""
    
    def __init__(self):
        self.text_cleaner = TextCleaner()
        
        # Patterns that indicate factual statements
        self.factual_indicators = [
            r'\d+',  # Numbers
            r'percent|%',  # Percentages
            r'most|least|best|worst',  # Superlatives
            r'record|never|always',  # Absolute terms
            r'is|are|was|were|has|have|had',  # State verbs
            r'announced|confirmed|found|discovered',  # Action verbs
            r'according to|reports|data shows',  # Attribution
            r'study|research|analysis',  # Research terms
        ]
    
    def extract_claims(self, text: str, max_claims: int = 5) -> List[str]:
        """Extract factual claims from text"""
        # Clean the text
        text = self.text_cleaner.clean_html(text)
        text = self.text_cleaner.normalize_text(text)
        
        # Split into sentences
        sentences = self._split_sentences(text)
        
        # Extract claims
        claims = []
        for sentence in sentences:
            if self._is_factual_claim(sentence):
                claims.append(sentence)
                if len(claims) >= max_claims:
                    break
        
        return claims
    
    def _split_sentences(self, text: str) -> List[str]:
        """Split text into sentences"""
        # Split on sentence endings, preserving abbreviations
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def _is_factual_claim(self, sentence: str) -> bool:
        """Determine if a sentence contains a factual claim"""
        if len(sentence) < 20:  # Skip very short sentences
            return False
        
        # Check for factual indicators
        sentence_lower = sentence.lower()
        for pattern in self.factual_indicators:
            if re.search(pattern, sentence_lower):
                return True
        
        return False

class StanceDetector:
    """Detect the stance of evidence relative to claims"""
    
    def __init__(self):
        self.text_cleaner = TextCleaner()
        
        # Supporting evidence patterns
        self.support_patterns = [
            r'according to', r'officials said', r'confirmed', r'data shows',
            r'reports', r'announced', r'found', r'discovered', r'study shows',
            r'research indicates', r'analysis reveals', r'experts say'
        ]
        
        # Refuting evidence patterns
        self.refute_patterns = [
            r'false', r'not true', r'incorrect', r'debunked', r'denied',
            r'rejected', r'disproven', r'misleading', r'fabricated'
        ]
        
        # Insufficient evidence patterns
        self.insufficient_patterns = [
            r'unclear', r'unknown', r'uncertain', r'may', r'might', r'could',
            r'possibly', r'perhaps', r'seems', r'appears', r'allegedly'
        ]
    
    def detect_stance(self, claim: str, evidence_text: str) -> str:
        """Determine if evidence supports, refutes, or is insufficient for a claim"""
        # Clean evidence text
        evidence_text = self.text_cleaner.clean_html(evidence_text)
        evidence_lower = evidence_text.lower()
        
        # Check for supporting evidence
        if self._has_patterns(evidence_lower, self.support_patterns):
            return SUPPORT
        
        # Check for refuting evidence
        if self._has_patterns(evidence_lower, self.refute_patterns):
            return REFUTE
        
        # Check for insufficient evidence
        if self._has_patterns(evidence_lower, self.insufficient_patterns):
            return INSUFF
        
        # Default to insufficient if no clear stance
        return INSUFF
    
    def _has_patterns(self, text: str, patterns: List[str]) -> bool:
        """Check if text contains any of the given patterns"""
        return any(re.search(pattern, text) for pattern in patterns)

class TemporalAnalyzer:
    """Analyze temporal consistency of claims and evidence"""
    
    @staticmethod
    def calculate_temporal_consistency(claim: str, evidence_meta: Dict) -> float:
        """Calculate temporal consistency score (0-1)"""
        try:
            published_date = evidence_meta.get("published_utc", "")
            if not published_date:
                return 0.5  # Default score if no date
            
            # Parse the published date
            if 'T' in published_date:
                # ISO format
                pub_date = datetime.fromisoformat(published_date.replace("Z", "+00:00"))
            else:
                # Try other common formats
                try:
                    pub_date = datetime.strptime(published_date, "%Y-%m-%d")
                except ValueError:
                    return 0.5
            
            # Calculate days difference
            current_date = datetime.now(timezone.utc)
            if pub_date.tzinfo is None:
                pub_date = pub_date.replace(tzinfo=timezone.utc)
            
            days_diff = (current_date - pub_date).days
            
            # Score based on recency (higher score for more recent evidence)
            if days_diff <= 1:
                return 1.0  # Same day or yesterday
            elif days_diff <= 7:
                return 0.9  # Within a week
            elif days_diff <= 30:
                return 0.7  # Within a month
            elif days_diff <= 90:
                return 0.5  # Within 3 months
            else:
                return max(0.1, 1.0 - (days_diff / 365))  # Older than 3 months
                
        except Exception as e:
            # Log error and return default score
            print(f"Error calculating temporal consistency: {e}")
            return 0.5

# Main fact-checking functions
def extract_claims(text: str, max_claims: int = 5) -> List[str]:
    """Extract factual claims from text"""
    extractor = ClaimExtractor()
    return extractor.extract_claims(text, max_claims)

def stance_heuristic(claim: str, evidence_text: str) -> str:
    """Determine if evidence supports, refutes, or is insufficient for a claim"""
    detector = StanceDetector()
    return detector.detect_stance(claim, evidence_text)

def temporal_consistency(claim: str, evidence_meta: Dict) -> float:
    """Calculate temporal consistency between claim and evidence"""
    return TemporalAnalyzer.calculate_temporal_consistency(claim, evidence_meta)

def build_evidence_for_claim(claim: str, retrieved_results: List) -> List[Evidence]:
    """Build evidence objects for a given claim"""
    evidence_list = []
    
    for score, text, meta, _id in retrieved_results:
        stance = stance_heuristic(claim, text)
        reason = _get_stance_reason(stance)
        
        evidence = Evidence(
            text=text,
            meta=meta,
            stance=stance,
            reason=reason
        )
        evidence_list.append(evidence)
    
    return evidence_list[:5]  # Return top 5 pieces of evidence

def _get_stance_reason(stance: str) -> str:
    """Get human-readable reason for stance"""
    reasons = {
        SUPPORT: "Evidence supports the claim",
        REFUTE: "Evidence refutes the claim", 
        INSUFF: "Insufficient evidence to determine stance"
    }
    return reasons.get(stance, "Unknown stance")
