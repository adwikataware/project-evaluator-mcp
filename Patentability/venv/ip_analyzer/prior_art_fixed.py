"""
Fixed Prior Art Search Module with Enhanced Error Handling
"""

import asyncio
import json
import logging
from typing import Dict, List, Any
import httpx
from datetime import datetime
from config.settings import PERPLEXITY_API_KEY

# Configure logger
logger = logging.getLogger(__name__)

class PriorArtSearcher:
    """Fixed version with better error handling"""
    
    def __init__(self):
        self.api_headers = {
            "Authorization": f"Bearer {PERPLEXITY_API_KEY}",
            "Content-Type": "application/json"
        }
    
    async def search(self, search_params: Dict) -> Dict[str, Any]:
        """Main prior art search with comprehensive error handling"""
        
        query = search_params['query']
        scope = search_params.get('scope', 'comprehensive')
        max_results = search_params.get('max_results', 50)
        
        if not query or len(query.strip()) < 3:
            return self._create_empty_result('Error: Search query too short or empty')
        
        try:
            # Simplified search approach
            simple_result = await self._simple_search(query, max_results)
            return simple_result
            
        except Exception as e:
            logger.error(f"Prior art search failed: {e}")
            return self._create_empty_result(f'Search failed due to: {str(e)}')
    
    def _create_empty_result(self, error_message: str) -> Dict[str, Any]:
        """Create standardized empty result"""
        return {
            'total_results': 0,
            'databases_searched': ['error'],
            'high_relevance_patents': [],
            'medium_relevance_patents': [],
            'academic_papers': [],
            'commercial_products': [],
            'landscape_analysis': error_message,
            'key_findings': [f'Error: {error_message}'],
            'novelty_gaps_identified': 'Unable to assess due to search error',
            'recommendations': ['Please try again with different search terms', 'Check server connection and API key']
        }
    
    async def _simple_search(self, query: str, max_results: int) -> Dict[str, Any]:
        """Simplified search with basic error handling"""
        
        prompt = f"""
        Find patents and research related to: "{query}"
        
        Please provide 5-10 relevant patents in this exact format:
        
        PATENT 1:
        Title: [Patent title]
        Number: [Patent number or Unknown]
        Year: [Publication year or Unknown]
        Summary: [Brief description]
        Relevance: [Score 1-100]
        
        PATENT 2:
        Title: [Patent title]  
        Number: [Patent number or Unknown]
        Year: [Publication year or Unknown]
        Summary: [Brief description]
        Relevance: [Score 1-100]
        
        Continue for additional patents...
        """
        
        try:
            ai_response = await self._query_ai(prompt)
            patents = self._parse_simple_response(ai_response)
            
            return {
                'total_results': len(patents),
                'databases_searched': ['ai_search'],
                'high_relevance_patents': patents[:3],
                'medium_relevance_patents': patents[3:6],
                'academic_papers': [],
                'commercial_products': [],
                'landscape_analysis': f'Found {len(patents)} potentially relevant patents for query: {query}',
                'key_findings': [f'{len(patents)} patents found', 'Analysis completed successfully'],
                'novelty_gaps_identified': 'Basic patent search completed - recommend detailed analysis',
                'recommendations': ['Review high-relevance patents', 'Consider more specific search terms if needed']
            }
            
        except Exception as e:
            raise Exception(f"AI search failed: {str(e)}")
    
    def _parse_simple_response(self, ai_response: str) -> List[Dict[str, Any]]:
        """Simple parsing with comprehensive error handling"""
        patents = []
        
        if not ai_response or len(ai_response.strip()) < 10:
            logger.warning("Empty or very short AI response")
            return patents
        
        try:
            # Split by "PATENT" sections
            sections = ai_response.split('PATENT ')
            
            for i, section in enumerate(sections):
                if i == 0 and not section.strip().startswith('1:'):
                    continue  # Skip intro text
                
                try:
                    patent = self._create_default_patent()
                    lines = section.strip().split('\n')
                    
                    for line in lines:
                        line = line.strip()
                        if not line:
                            continue
                            
                        # Safe parsing with multiple possible field names
                        if any(starter in line.lower() for starter in ['title:', '1:', '2:', '3:']):
                            # Extract title, handling numbered entries
                            title = line
                            for prefix in ['Title:', 'title:', '1:', '2:', '3:', '4:', '5:', '6:', '7:', '8:', '9:', '10:']:
                                if line.startswith(prefix):
                                    title = line.replace(prefix, '').strip()
                                    break
                            if title and title != line:
                                patent['title'] = title
                            
                        elif any(starter in line.lower() for starter in ['number:', 'patent number:', 'patent:', 'no:']):
                            number = self._safe_extract_value(line, ['Number:', 'Patent Number:', 'Patent:', 'No:', 'number:', 'patent number:'])
                            if number:
                                patent['patent_number'] = number
                                
                        elif any(starter in line.lower() for starter in ['year:', 'date:', 'published:', 'publication:']):
                            year = self._safe_extract_value(line, ['Year:', 'Date:', 'Published:', 'Publication:', 'year:', 'date:'])
                            if year:
                                patent['publication_date'] = year
                                # Also set pub_date for compatibility
                                patent['pub_date'] = year
                                
                        elif any(starter in line.lower() for starter in ['summary:', 'abstract:', 'description:']):
                            summary = self._safe_extract_value(line, ['Summary:', 'Abstract:', 'Description:', 'summary:', 'abstract:'])
                            if summary:
                                patent['abstract'] = summary
                                
                        elif any(starter in line.lower() for starter in ['relevance:', 'score:', 'rating:']):
                            relevance = self._safe_extract_value(line, ['Relevance:', 'Score:', 'Rating:', 'relevance:', 'score:'])
                            if relevance and relevance.isdigit():
                                patent['relevance_score'] = min(100, max(0, int(relevance)))
                    
                    # Only add patents with actual titles
                    if patent['title'] and patent['title'] != 'Unknown Title':
                        patents.append(patent)
                        
                except Exception as e:
                    logger.debug(f"Error parsing patent section {i}: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error in response parsing: {e}")
        
        return patents[:10]  # Limit to 10 results
    
    def _create_default_patent(self) -> Dict[str, Any]:
        """Create a patent dictionary with all required fields"""
        return {
            'title': 'Unknown Title',
            'patent_number': 'Unknown',
            'publication_date': 'Unknown',
            'pub_date': 'Unknown',  # Add this for compatibility
            'inventors': 'Unknown',
            'assignee': 'Unknown',
            'abstract': 'No abstract available',
            'key_claims': 'Not available',
            'classification_codes': [],
            'legal_status': 'Unknown',
            'relevance_score': 50,
            'database_source': 'ai_search'
        }
    
    def _safe_extract_value(self, line: str, prefixes: List[str]) -> str:
        """Safely extract value from line with multiple possible prefixes"""
        for prefix in prefixes:
            if prefix.lower() in line.lower():
                try:
                    parts = line.split(prefix, 1)
                    if len(parts) > 1:
                        value = parts[1].strip()
                        return value if value else None
                except:
                    continue
        return None
    
    async def _query_ai(self, prompt: str) -> str:
        """Simple AI query with enhanced error handling"""
        if not PERPLEXITY_API_KEY or PERPLEXITY_API_KEY == "your-api-key-here":
            raise Exception("Invalid or missing Perplexity API key")
        
        payload = {
            "model": "sonar",
            "messages": [
                {"role": "system", "content": "You are a patent researcher. Provide clear, structured responses with consistent formatting."},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 1500,
            "temperature": 0.1
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    "https://api.perplexity.ai/chat/completions",
                    headers=self.api_headers,
                    json=payload
                )
                
                if response.status_code == 401:
                    raise Exception("Invalid API key")
                elif response.status_code == 429:
                    raise Exception("API rate limit exceeded")
                elif response.status_code != 200:
                    raise Exception(f"API error: {response.status_code}")
                
                result = response.json()
                
                if "choices" not in result or not result["choices"]:
                    raise Exception("Invalid API response format")
                
                content = result["choices"][0]["message"]["content"]
                if not content:
                    raise Exception("Empty response from AI")
                
                return content
                
        except httpx.TimeoutException:
            raise Exception("Request timeout - please try again")
        except httpx.RequestError as e:
            raise Exception(f"Network error: {str(e)}")
        except Exception as e:
            if "API" in str(e) or "timeout" in str(e):
                raise e
            else:
                raise Exception(f"Query failed: {str(e)}")
