"""
IP Analyzer Module
Provides comprehensive intellectual property analysis capabilities including
patentability assessment and prior art search functionality
"""

from .patentability import PatentabilityAnalyzer
from .prior_art import PriorArtSearcher
from .database_clients import (
    DatabaseClient,
    GooglePatentsClient,
    USPTOClient,
    GoogleScholarClient,
    SemanticScholarClient,
    DatabaseClientFactory
)
from .utils import (
    PatentInfo,
    PaperInfo,
    TextProcessor,
    PatentNumberValidator,
    ScoreCalculator,
    DataFormatter,
    CacheManager,
    ValidationUtils,
    ReportGenerator,
    global_cache
)

__version__ = "1.0.0"
__author__ = "IP Analysis Team"
__description__ = "Comprehensive IP analysis tools for patent research and evaluation"

# Module-level convenience functions
async def quick_patentability_check(invention_description: str, **kwargs) -> dict:
    """Quick patentability assessment - convenience function"""
    analyzer = PatentabilityAnalyzer()
    
    analysis_data = {
        'description': invention_description,
        'technical_details': kwargs.get('technical_details', ''),
        'industry_sector': kwargs.get('industry_sector', ''),
        'invention_type': kwargs.get('invention_type', 'software')
    }
    
    return await analyzer.analyze(analysis_data)

async def quick_prior_art_search(search_query: str, **kwargs) -> dict:
    """Quick prior art search - convenience function"""
    searcher = PriorArtSearcher()
    
    search_params = {
        'query': search_query,
        'domain': kwargs.get('technology_domain', ''),
        'scope': kwargs.get('search_scope', 'comprehensive'),
        'max_results': kwargs.get('max_results', 50),
        'date_range': kwargs.get('date_range', 'all')
    }
    
    return await searcher.search(search_params)

def get_supported_databases() -> list:
    """Get list of supported patent/literature databases"""
    return DatabaseClientFactory.get_available_databases()

def create_analysis_report(patentability_data: dict, prior_art_data: dict = None) -> str:
    """Create formatted analysis report from results"""
    report_sections = []
    
    # Executive summary
    if patentability_data:
        summary = ReportGenerator.generate_executive_summary(
            overall_score=patentability_data.get('overall_score', 0),
            recommendation=patentability_data.get('recommendation', ''),
            key_findings=patentability_data.get('strengths', [])
        )
        report_sections.append(summary)
    
    # Detailed analysis
    if patentability_data:
        detailed = ReportGenerator.generate_detailed_analysis(patentability_data)
        report_sections.append(detailed)
    
    # Prior art section
    if prior_art_data:
        prior_art_section = f"""## Prior Art Analysis

**Total Results Found**: {prior_art_data.get('total_results', 0)}
**Databases Searched**: {', '.join(prior_art_data.get('databases_searched', []))}

### High-Relevance Patents
{DataFormatter.format_patent_list(prior_art_data.get('high_relevance_patents', []))}

### Academic Literature
{DataFormatter.format_paper_list(prior_art_data.get('academic_papers', []))}
"""
        report_sections.append(prior_art_section)
    
    # Recommendations
    if patentability_data:
        recommendations = ReportGenerator.generate_recommendations_section(
            recommendations=patentability_data.get('recommendations', []),
            next_steps=patentability_data.get('next_steps', '')
        )
        report_sections.append(recommendations)
    
    return '\n\n---\n\n'.join(report_sections)

# Module initialization logging
import logging
logger = logging.getLogger(__name__)
logger.info(f"IP Analyzer module initialized (version {__version__})")

__all__ = [
    # Core analyzers
    'PatentabilityAnalyzer',
    'PriorArtSearcher',
    
    # Database clients
    'DatabaseClient',
    'GooglePatentsClient',
    'USPTOClient', 
    'GoogleScholarClient',
    'SemanticScholarClient',
    'DatabaseClientFactory',
    
    # Utilities
    'PatentInfo',
    'PaperInfo',
    'TextProcessor',
    'PatentNumberValidator',
    'ScoreCalculator',
    'DataFormatter',
    'CacheManager',
    'ValidationUtils',
    'ReportGenerator',
    'global_cache',
    
    # Convenience functions
    'quick_patentability_check',
    'quick_prior_art_search',
    'get_supported_databases',
    'create_analysis_report',
]
