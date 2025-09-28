"""
Configuration settings for IP Analysis MCP Server
"""

import os
from typing import Dict

# Perplexity API Configuration
PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY", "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")
PERPLEXITY_API_URL = "https://api.perplexity.ai/chat/completions"

# Patent API Keys (for future direct API integration)
PATENT_API_KEYS = {
    "uspto": os.getenv("USPTO_API_KEY", ""),
    "google_patents": os.getenv("GOOGLE_PATENTS_API_KEY", ""),
    "epo": os.getenv("EPO_API_KEY", ""),
}

# Search Configuration
IP_CONFIG = {
    "default_max_results": 50,
    "timeout_seconds": 45,
    "max_concurrent_searches": 4,
    "confidence_thresholds": {
        "high": 80,
        "medium": 60,
        "low": 40
    }
}

# Database URLs and endpoints
DATABASE_ENDPOINTS = {
    "uspto": "https://api.uspto.gov/patents/",
    "google_patents": "https://patents.google.com/",
    "epo": "https://ops.epo.org/",
    "wipo": "https://patentscope.wipo.int/"
}

# Scoring weights for patentability analysis
PATENTABILITY_WEIGHTS = {
    "novelty": 0.4,
    "non_obviousness": 0.4,
    "utility": 0.2
}
