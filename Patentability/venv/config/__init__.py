"""
Configuration module for IP Analysis MCP Server
Provides centralized configuration management and validation
"""

from .settings import (
    PERPLEXITY_API_KEY,
    PERPLEXITY_API_URL,
    PATENT_API_KEYS,
    IP_CONFIG,
    DATABASE_ENDPOINTS,
    PATENTABILITY_WEIGHTS
)

__version__ = "1.0.0"
__author__ = "IP Analysis Team"

# Configuration validation
def validate_config():
    """Validate configuration settings"""
    errors = []
    
    if not PERPLEXITY_API_KEY:
        errors.append("PERPLEXITY_API_KEY is required")
    
    if not PERPLEXITY_API_URL:
        errors.append("PERPLEXITY_API_URL is required")
    
    # Validate patentability weights sum to 1.0
    total_weight = sum(PATENTABILITY_WEIGHTS.values())
    if abs(total_weight - 1.0) > 0.01:
        errors.append(f"Patentability weights must sum to 1.0, got {total_weight}")
    
    if errors:
        raise ValueError(f"Configuration errors: {'; '.join(errors)}")
    
    return True

# Auto-validate on import
try:
    validate_config()
except ValueError as e:
    import logging
    logging.warning(f"Configuration validation failed: {e}")

__all__ = [
    'PERPLEXITY_API_KEY',
    'PERPLEXITY_API_URL', 
    'PATENT_API_KEYS',
    'IP_CONFIG',
    'DATABASE_ENDPOINTS',
    'PATENTABILITY_WEIGHTS',
    'validate_config'
]
