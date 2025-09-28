"""
Utility functions for IP Analysis MCP Server
Provides common helper functions for patent analysis, text processing, and data formatting
"""

import re
import json
import logging
import asyncio
from typing import Dict, List, Any, Optional, Tuple, Union
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import hashlib
import urllib.parse

logger = logging.getLogger(__name__)

@dataclass
class PatentInfo:
    """Structured patent information"""
    title: str
    patent_number: str
    publication_date: str
    inventors: str
    assignee: str
    abstract: str
    key_claims: str
    classification_codes: List[str]
    legal_status: str
    relevance_score: int
    database_source: str

@dataclass
class PaperInfo:
    """Structured academic paper information"""
    title: str
    authors: str
    venue: str
    year: str
    abstract: str
    citation_count: int
    doi: str
    url: str
    relevance_score: int
    database_source: str

class TextProcessor:
    """Text processing utilities for patent analysis"""
    
    @staticmethod
    def extract_technical_terms(text: str, min_length: int = 3) -> List[str]:
        """Extract technical terms from text"""
        # Common technical term patterns
        technical_patterns = [
            r'\b[A-Z]{2,}\b',  # Acronyms (AI, ML, API, etc.)
            r'\b\w*(?:ing|ion|tion|sion|ment|ance|ence)\b',  # Technical suffixes
            r'\b(?:system|method|apparatus|device|algorithm|protocol|framework|architecture|interface|module|component|engine|service|platform|infrastructure|technology|mechanism|process|procedure|technique|approach|solution|implementation|application|tool|utility|software|hardware|firmware|network|database|server|client|api|sdk|library|framework)\b',  # Technical terms
            r'\b(?:machine\s+learning|artificial\s+intelligence|neural\s+network|deep\s+learning|natural\s+language|computer\s+vision|data\s+mining|big\s+data|cloud\s+computing|edge\s+computing|blockchain|cryptocurrency|cybersecurity|internet\s+of\s+things|augmented\s+reality|virtual\s+reality)\b',  # Multi-word technical terms
        ]
        
        technical_terms = set()
        
        for pattern in technical_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                clean_term = match.strip().lower()
                if len(clean_term) >= min_length and clean_term not in ['the', 'and', 'for', 'with', 'that', 'this', 'from', 'they', 'have', 'been', 'were', 'said']:
                    technical_terms.add(clean_term)
        
        return sorted(list(technical_terms))
    
    @staticmethod
    def extract_key_phrases(text: str, max_phrases: int = 20) -> List[str]:
        """Extract key phrases from text using simple n-gram analysis"""
        # Clean text
        cleaned_text = re.sub(r'[^\w\s]', ' ', text.lower())
        words = cleaned_text.split()
        
        # Generate bigrams and trigrams
        phrases = []
        
        # Bigrams
        for i in range(len(words) - 1):
            if len(words[i]) > 2 and len(words[i + 1]) > 2:
                phrase = f"{words[i]} {words[i + 1]}"
                if not any(stop in phrase for stop in ['the ', ' the', 'and ', ' and', 'for ', ' for']):
                    phrases.append(phrase)
        
        # Trigrams
        for i in range(len(words) - 2):
            if all(len(word) > 2 for word in words[i:i + 3]):
                phrase = f"{words[i]} {words[i + 1]} {words[i + 2]}"
                if not any(stop in phrase for stop in ['the ', ' the', 'and ', ' and', 'for ', ' for']):
                    phrases.append(phrase)
        
        # Count frequency and return most common
        phrase_counts = {}
        for phrase in phrases:
            phrase_counts[phrase] = phrase_counts.get(phrase, 0) + 1
        
        # Sort by frequency and return top phrases
        sorted_phrases = sorted(phrase_counts.items(), key=lambda x: x[1], reverse=True)
        return [phrase for phrase, count in sorted_phrases[:max_phrases] if count > 1]
    
    @staticmethod
    def calculate_text_similarity(text1: str, text2: str) -> float:
        """Calculate basic text similarity using Jaccard similarity"""
        if not text1 or not text2:
            return 0.0
        
        # Extract words
        words1 = set(re.findall(r'\b\w+\b', text1.lower()))
        words2 = set(re.findall(r'\b\w+\b', text2.lower()))
        
        # Calculate Jaccard similarity
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))
        
        return intersection / union if union > 0 else 0.0
    
    @staticmethod
    def clean_patent_text(text: str) -> str:
        """Clean and normalize patent text"""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove common patent boilerplate
        boilerplate_patterns = [
            r'(?i)field\s+of\s+the\s+invention',
            r'(?i)background\s+of\s+the\s+invention',
            r'(?i)brief\s+description\s+of\s+the\s+drawings',
            r'(?i)detailed\s+description\s+of\s+the\s+invention',
            r'(?i)what\s+is\s+claimed\s+is',
            r'(?i)the\s+present\s+invention\s+relates\s+to',
        ]
        
        for pattern in boilerplate_patterns:
            text = re.sub(pattern, '', text)
        
        return text.strip()

class PatentNumberValidator:
    """Utilities for validating and parsing patent numbers"""
    
    # Patent number patterns for different jurisdictions
    PATTERNS = {
        'US': [
            r'US\d{7,8}[A-Z]\d?',  # US1234567A1
            r'US\d{4}/\d{6,7}',    # US2024/1234567
            r'US\d{10,11}',        # US20241234567
            r'\d{7,8}'             # 1234567 (US implied)
        ],
        'EP': [
            r'EP\d{7}[A-Z]\d?',    # EP1234567A1
            r'EP\d{4}/\d{6,7}'     # EP2024/123456
        ],
        'WO': [
            r'WO\d{4}/\d{6}',      # WO2024/123456
            r'PCT/[A-Z]{2}\d{4}/\d{6}'  # PCT/US2024/123456
        ],
        'JP': [
            r'JP\d{7,10}[A-Z]?',   # JP1234567A
            r'JP\d{4}-\d{6}'       # JP2024-123456
        ]
    }
    
    @classmethod
    def validate_patent_number(cls, patent_number: str) -> Tuple[bool, str]:
        """Validate patent number and determine jurisdiction"""
        if not patent_number:
            return False, "Unknown"
        
        patent_number = patent_number.strip().upper()
        
        for jurisdiction, patterns in cls.PATTERNS.items():
            for pattern in patterns:
                if re.match(f'^{pattern}$', patent_number):
                    return True, jurisdiction
        
        return False, "Unknown"
    
    @staticmethod
    def normalize_patent_number(patent_number: str) -> str:
        """Normalize patent number format"""
        if not patent_number:
            return ""
        
        # Remove spaces and normalize
        normalized = re.sub(r'\s+', '', patent_number.upper())
        
        # Add jurisdiction prefix if missing
        if re.match(r'^\d{7,8}$', normalized):
            normalized = f"US{normalized}A1"
        
        return normalized

class ScoreCalculator:
    """Utilities for calculating various scores in patent analysis"""
    
    @staticmethod
    def calculate_novelty_score(
        prior_art_count: int,
        high_relevance_count: int,
        similarity_scores: List[float]
    ) -> int:
        """Calculate novelty score based on prior art analysis"""
        base_score = 100
        
        # Reduce score based on prior art volume
        if prior_art_count > 20:
            base_score -= 30
        elif prior_art_count > 10:
            base_score -= 20
        elif prior_art_count > 5:
            base_score -= 10
        
        # Reduce score based on high-relevance patents
        if high_relevance_count > 3:
            base_score -= 25
        elif high_relevance_count > 1:
            base_score -= 15
        elif high_relevance_count > 0:
            base_score -= 5
        
        # Reduce score based on similarity
        if similarity_scores:
            max_similarity = max(similarity_scores)
            if max_similarity > 0.8:
                base_score -= 30
            elif max_similarity > 0.6:
                base_score -= 20
            elif max_similarity > 0.4:
                base_score -= 10
        
        return max(0, min(100, base_score))
    
    @staticmethod
    def calculate_patentability_score(
        novelty_score: int,
        non_obviousness_score: int,
        utility_score: int,
        subject_matter_eligible: bool,
        weights: Dict[str, float] = None
    ) -> int:
        """Calculate overall patentability score"""
        if not subject_matter_eligible:
            return 0
        
        if weights is None:
            weights = {'novelty': 0.4, 'non_obviousness': 0.4, 'utility': 0.2}
        
        weighted_score = (
            novelty_score * weights.get('novelty', 0.4) +
            non_obviousness_score * weights.get('non_obviousness', 0.4) +
            utility_score * weights.get('utility', 0.2)
        )
        
        return int(weighted_score)
    
    @staticmethod
    def calculate_confidence_level(
        search_completeness: float,
        data_quality: float,
        analysis_depth: float
    ) -> str:
        """Calculate confidence level for analysis"""
        overall_confidence = (search_completeness + data_quality + analysis_depth) / 3
        
        if overall_confidence >= 0.8:
            return "High"
        elif overall_confidence >= 0.6:
            return "Medium"
        else:
            return "Low"

class DataFormatter:
    """Utilities for formatting analysis results"""
    
    @staticmethod
    def format_patent_list(patents: List[Dict[str, Any]], max_items: int = 10) -> str:
        """Format patent list for display"""
        if not patents:
            return "No patents found."
        
        formatted_patents = []
        for i, patent in enumerate(patents[:max_items], 1):
            formatted = f"""
### {i}. {patent.get('title', 'Unknown Title')}
- **Patent Number**: {patent.get('patent_number', 'Unknown')}
- **Publication Date**: {patent.get('publication_date', 'Unknown')}
- **Relevance Score**: {patent.get('relevance_score', 0)}/100
- **Inventor(s)**: {patent.get('inventors', 'Unknown')}
- **Assignee**: {patent.get('assignee', 'Unknown')}
- **Abstract**: {patent.get('abstract', 'No abstract available')[:200]}...
"""
            formatted_patents.append(formatted.strip())
        
        return '\n\n'.join(formatted_patents)
    
    @staticmethod
    def format_paper_list(papers: List[Dict[str, Any]], max_items: int = 8) -> str:
        """Format academic paper list for display"""
        if not papers:
            return "No papers found."
        
        formatted_papers = []
        for i, paper in enumerate(papers[:max_items], 1):
            formatted = f"""
### {i}. {paper.get('title', 'Unknown Title')}
- **Authors**: {paper.get('authors', 'Unknown')}
- **Venue**: {paper.get('venue', 'Unknown')} ({paper.get('year', 'Unknown')})
- **Relevance Score**: {paper.get('relevance_score', 0)}/100
- **Citations**: {paper.get('citation_count', 0)}
- **Abstract**: {paper.get('abstract', 'No abstract available')[:150]}...
"""
            if paper.get('doi'):
                formatted += f"- **DOI**: {paper['doi']}\n"
            
            formatted_papers.append(formatted.strip())
        
        return '\n\n'.join(formatted_papers)
    
    @staticmethod
    def format_score_breakdown(scores: Dict[str, int]) -> str:
        """Format score breakdown for display"""
        formatted_scores = []
        
        for category, score in scores.items():
            # Format category name
            category_name = category.replace('_', ' ').title()
            
            # Determine score level
            if score >= 80:
                level = "🟢 Excellent"
            elif score >= 60:
                level = "🟡 Good"
            elif score >= 40:
                level = "🟠 Fair"
            else:
                level = "🔴 Poor"
            
            formatted_scores.append(f"- **{category_name}**: {score}/100 ({level})")
        
        return '\n'.join(formatted_scores)
    
    @staticmethod
    def create_summary_table(data: Dict[str, Any]) -> str:
        """Create a summary table from analysis data"""
        table_rows = []
        
        for key, value in data.items():
            # Format key
            formatted_key = key.replace('_', ' ').title()
            
            # Format value
            if isinstance(value, (int, float)):
                formatted_value = str(value)
            elif isinstance(value, list):
                formatted_value = f"{len(value)} items"
            elif isinstance(value, bool):
                formatted_value = "✅ Yes" if value else "❌ No"
            else:
                formatted_value = str(value)[:50] + "..." if len(str(value)) > 50 else str(value)
            
            table_rows.append(f"| {formatted_key} | {formatted_value} |")
        
        if table_rows:
            header = "| Metric | Value |\n|--------|-------|"
            return header + "\n" + "\n".join(table_rows)
        else:
            return "No summary data available."

class CacheManager:
    """Simple caching utilities for search results"""
    
    def __init__(self, max_size: int = 100, ttl_hours: int = 24):
        self.cache = {}
        self.max_size = max_size
        self.ttl_seconds = ttl_hours * 3600
    
    def _generate_key(self, query: str, params: Dict[str, Any] = None) -> str:
        """Generate cache key from query and parameters"""
        if params:
            params_str = json.dumps(params, sort_keys=True)
            key_data = f"{query}:{params_str}"
        else:
            key_data = query
        
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def get(self, query: str, params: Dict[str, Any] = None) -> Optional[Any]:
        """Get cached result"""
        key = self._generate_key(query, params)
        
        if key in self.cache:
            result, timestamp = self.cache[key]
            
            # Check if cache entry is still valid
            if datetime.now().timestamp() - timestamp < self.ttl_seconds:
                logger.debug(f"Cache hit for query: {query[:50]}...")
                return result
            else:
                # Remove expired entry
                del self.cache[key]
                logger.debug(f"Cache expired for query: {query[:50]}...")
        
        return None
    
    def set(self, query: str, result: Any, params: Dict[str, Any] = None) -> None:
        """Cache result"""
        key = self._generate_key(query, params)
        
        # Remove oldest entries if cache is full
        if len(self.cache) >= self.max_size:
            oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k][1])
            del self.cache[oldest_key]
        
        self.cache[key] = (result, datetime.now().timestamp())
        logger.debug(f"Cached result for query: {query[:50]}...")
    
    def clear(self) -> None:
        """Clear all cached results"""
        self.cache.clear()
        logger.info("Cache cleared")

class ValidationUtils:
    """Utilities for data validation"""
    
    @staticmethod
    def validate_search_params(params: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate search parameters"""
        errors = []
        
        # Required fields
        if not params.get('query', '').strip():
            errors.append("Search query is required")
        
        # Validate max_results
        max_results = params.get('max_results', 50)
        if not isinstance(max_results, int) or max_results < 1 or max_results > 100:
            errors.append("max_results must be an integer between 1 and 100")
        
        # Validate search_scope
        valid_scopes = ['quick', 'comprehensive', 'exhaustive']
        if params.get('search_scope') and params['search_scope'] not in valid_scopes:
            errors.append(f"search_scope must be one of: {', '.join(valid_scopes)}")
        
        # Validate date_range
        valid_ranges = ['1_year', '5_years', '10_years', 'all']
        if params.get('date_range') and params['date_range'] not in valid_ranges:
            errors.append(f"date_range must be one of: {', '.join(valid_ranges)}")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def sanitize_input(text: str, max_length: int = 10000) -> str:
        """Sanitize text input"""
        if not text:
            return ""
        
        # Remove potentially dangerous characters
        sanitized = re.sub(r'[<>"\']', '', text)
        
        # Truncate if too long
        if len(sanitized) > max_length:
            sanitized = sanitized[:max_length] + "..."
        
        return sanitized.strip()

class ReportGenerator:
    """Utilities for generating formatted reports"""
    
    @staticmethod
    def generate_executive_summary(
        overall_score: int,
        recommendation: str,
        key_findings: List[str]
    ) -> str:
        """Generate executive summary section"""
        summary = f"""## Executive Summary

**Overall Assessment Score**: {overall_score}/100
**Recommendation**: {recommendation}

### Key Findings:
"""
        
        for i, finding in enumerate(key_findings[:5], 1):
            summary += f"{i}. {finding}\n"
        
        return summary
    
    @staticmethod
    def generate_detailed_analysis(analysis_data: Dict[str, Any]) -> str:
        """Generate detailed analysis section"""
        sections = []
        
        if 'novelty_analysis' in analysis_data:
            sections.append(f"""### Novelty Assessment
Score: {analysis_data.get('novelty_score', 0)}/100

{analysis_data['novelty_analysis']}
""")
        
        if 'non_obviousness_analysis' in analysis_data:
            sections.append(f"""### Non-Obviousness Evaluation
Score: {analysis_data.get('non_obviousness_score', 0)}/100

{analysis_data['non_obviousness_analysis']}
""")
        
        if 'utility_analysis' in analysis_data:
            sections.append(f"""### Utility Assessment
Score: {analysis_data.get('utility_score', 0)}/100

{analysis_data['utility_analysis']}
""")
        
        return "\n\n".join(sections)
    
    @staticmethod
    def generate_recommendations_section(
        recommendations: List[str],
        next_steps: str
    ) -> str:
        """Generate recommendations section"""
        section = "## Recommendations\n\n"
        
        for i, rec in enumerate(recommendations, 1):
            section += f"{i}. {rec}\n"
        
        section += f"\n## Suggested Next Steps\n\n{next_steps}"
        
        return section

# Initialize global cache manager
global_cache = CacheManager()

# Export utility classes and functions
__all__ = [
    'PatentInfo',
    'PaperInfo',
    'TextProcessor',
    'PatentNumberValidator',
    'ScoreCalculator',
    'DataFormatter',
    'CacheManager',
    'ValidationUtils',
    'ReportGenerator',
    'global_cache'
]
