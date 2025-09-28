"""
Prior Art Search Module
Searches multiple patent and literature databases for prior art
"""

import asyncio
import json
from typing import Dict, List, Any
import httpx
from datetime import datetime, timedelta
from config.settings import PATENT_API_KEYS, PERPLEXITY_API_KEY, PERPLEXITY_API_URL

class PriorArtSearcher:
    """Searches for prior art across multiple databases"""
    
    def __init__(self):
        self.api_headers = {
            "Authorization": f"Bearer {PERPLEXITY_API_KEY}",
            "Content-Type": "application/json"
        }
        
        # Initialize database clients
        self.databases = {
            'google_patents': GooglePatentsClient(),
            'uspto': USPTOClient(),
            'google_scholar': GoogleScholarClient(),
            'semantic_scholar': SemanticScholarClient()
        }
    
    async def search(self, search_params: Dict) -> Dict[str, Any]:
        """Main prior art search function"""
        
        query = search_params['query']
        scope = search_params.get('scope', 'comprehensive')
        max_results = search_params.get('max_results', 50)
        
        # Prepare search tasks based on scope
        search_tasks = []
        
        if scope in ['quick', 'comprehensive', 'exhaustive']:
            # Always search patents
            search_tasks.extend([
                self._search_google_patents(query, max_results),
                self._search_uspto(query, max_results)
            ])
        
        if scope in ['comprehensive', 'exhaustive']:
            # Add literature search
            search_tasks.extend([
                self._search_google_scholar(query, max_results // 2),
                self._search_semantic_scholar(query, max_results // 2)
            ])
        
        if scope == 'exhaustive':
            # Add commercial product search
            search_tasks.append(
                self._search_commercial_products(query, max_results // 4)
            )
        
        # Execute all searches concurrently
        search_results = await asyncio.gather(*search_tasks, return_exceptions=True)
        
        # Process and consolidate results
        consolidated_results = await self._consolidate_results(search_results, query)
        
        return consolidated_results
    
    async def _search_google_patents(self, query: str, max_results: int) -> Dict:
        """Search Google Patents database"""
        try:
            # Use AI to search and analyze patents
            prompt = f"""
            Search for patents related to: "{query}"
            
            Provide a comprehensive analysis including:
            1. Most relevant patents with titles, numbers, and publication dates
            2. Key inventors and assignees
            3. Abstract summaries
            4. Relevance assessment (0-100 score)
            5. Key claims or technical features
            
            Focus on the top {min(max_results, 20)} most relevant results.
            Format as structured data that can be parsed.
            """
            
            result = await self._query_ai_search(prompt)
            
            # Parse AI response into structured data
            patents = self._parse_patent_results(result)
            
            return {
                'database': 'google_patents',
                'results': patents,
                'success': True,
                'total_found': len(patents)
            }
            
        except Exception as e:
            return {
                'database': 'google_patents',
                'results': [],
                'success': False,
                'error': str(e)
            }
    
    async def _search_uspto(self, query: str, max_results: int) -> Dict:
        """Search USPTO patent database"""
        try:
            prompt = f"""
            Search USPTO patent database for: "{query}"
            
            Focus on:
            1. US patents and published applications
            2. Recent filings (last 10 years preferred)
            3. Detailed technical analysis of relevance
            4. Patent classification codes
            5. Legal status information
            
            Provide top {min(max_results, 15)} most relevant US patents.
            """
            
            result = await self._query_ai_search(prompt)
            patents = self._parse_patent_results(result)
            
            return {
                'database': 'uspto',
                'results': patents,
                'success': True,
                'total_found': len(patents)
            }
            
        except Exception as e:
            return {
                'database': 'uspto',
                'results': [],
                'success': False,
                'error': str(e)
            }
    
    async def _search_google_scholar(self, query: str, max_results: int) -> Dict:
        """Search Google Scholar for academic literature"""
        try:
            prompt = f"""
            Search academic literature for: "{query}"
            
            Find relevant research papers, theses, and technical publications including:
            1. Paper titles and authors
            2. Publication venues and dates
            3. Abstract summaries
            4. Citation counts
            5. Relevance to the search query (0-100 score)
            6. DOI or URL if available
            
            Focus on top {min(max_results, 10)} most relevant academic sources.
            """
            
            result = await self._query_ai_search(prompt)
            papers = self._parse_literature_results(result)
            
            return {
                'database': 'google_scholar',
                'results': papers,
                'success': True,
                'total_found': len(papers)
            }
            
        except Exception as e:
            return {
                'database': 'google_scholar',
                'results': [],
                'success': False,
                'error': str(e)
            }
    
    async def _search_semantic_scholar(self, query: str, max_results: int) -> Dict:
        """Search Semantic Scholar for academic papers"""
        try:
            prompt = f"""
            Search Semantic Scholar academic database for: "{query}"
            
            Find computer science, engineering, and technical papers related to:
            1. Recent research (last 5 years preferred)
            2. High-impact publications
            3. Technical innovations and methodologies
            4. Conference papers and journal articles
            
            Provide top {min(max_results, 10)} most relevant papers with full bibliographic details.
            """
            
            result = await self._query_ai_search(prompt)
            papers = self._parse_literature_results(result)
            
            return {
                'database': 'semantic_scholar',
                'results': papers,
                'success': True,
                'total_found': len(papers)
            }
            
        except Exception as e:
            return {
                'database': 'semantic_scholar',
                'results': [],
                'success': False,
                'error': str(e)
            }
    
    async def _search_commercial_products(self, query: str, max_results: int) -> Dict:
        """Search for commercial products and solutions"""
        try:
            prompt = f"""
            Search for commercial products and solutions related to: "{query}"
            
            Find:
            1. Existing products with similar functionality
            2. Company names and product names
            3. Launch dates and availability
            4. Key features and capabilities
            5. Market presence and adoption
            6. Technical specifications if available
            
            Focus on top {min(max_results, 8)} most relevant commercial solutions.
            """
            
            result = await self._query_ai_search(prompt)
            products = self._parse_product_results(result)
            
            return {
                'database': 'commercial_products',
                'results': products,
                'success': True,
                'total_found': len(products)
            }
            
        except Exception as e:
            return {
                'database': 'commercial_products',
                'results': [],
                'success': False,
                'error': str(e)
            }
    
    async def _query_ai_search(self, prompt: str) -> str:
        """Query AI service for database search"""
        payload = {
            "model": "sonar",
            "messages": [
                {
                    "role": "system",
                    "content": "You are an expert patent researcher with access to comprehensive patent and academic databases. Provide accurate, detailed search results with proper attribution and relevance scoring."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 2000,
            "temperature": 0.1,
            "stream": False
        }
        
        async with httpx.AsyncClient(timeout=45.0) as client:
            try:
                response = await client.post(
                    PERPLEXITY_API_URL,
                    headers=self.api_headers,
                    json=payload
                )
                response.raise_for_status()
                result = response.json()
                return result["choices"][0]["message"]["content"]
                
            except Exception as e:
                return f"Search error: {str(e)}"
    
    async def _consolidate_results(self, search_results: List, original_query: str) -> Dict[str, Any]:
        """Consolidate and analyze all search results"""
        
        all_patents = []
        all_papers = []
        all_products = []
        databases_searched = []
        total_results = 0
        
        # Process each search result
        for result in search_results:
            if isinstance(result, Exception):
                continue
                
            if result.get('success'):
                databases_searched.append(result['database'])
                total_results += result['total_found']
                
                if result['database'] in ['google_patents', 'uspto']:
                    all_patents.extend(result['results'])
                elif result['database'] in ['google_scholar', 'semantic_scholar']:
                    all_papers.extend(result['results'])
                elif result['database'] == 'commercial_products':
                    all_products.extend(result['results'])
        
        # Sort by relevance score
        all_patents.sort(key=lambda x: x.get('relevance_score', 0), reverse=True)
        all_papers.sort(key=lambda x: x.get('relevance_score', 0), reverse=True)
        all_products.sort(key=lambda x: x.get('relevance_score', 0), reverse=True)
        
        # Categorize patents by relevance
        high_relevance_patents = [p for p in all_patents if p.get('relevance_score', 0) >= 75]
        medium_relevance_patents = [p for p in all_patents if 50 <= p.get('relevance_score', 0) < 75]
        
        # Generate landscape analysis
        landscape_analysis = await self._generate_landscape_analysis(
            all_patents, all_papers, original_query
        )
        
        # Generate key findings
        key_findings = self._extract_key_findings(all_patents, all_papers, all_products)
        
        # Assess novelty gaps
        novelty_assessment = await self._assess_novelty_gaps(original_query, all_patents)
        
        return {
            'total_results': total_results,
            'databases_searched': databases_searched,
            'high_relevance_patents': high_relevance_patents,
            'medium_relevance_patents': medium_relevance_patents,
            'academic_papers': all_papers[:10],  # Top 10
            'commercial_products': all_products[:8],  # Top 8
            'landscape_analysis': landscape_analysis,
            'key_findings': key_findings,
            'novelty_gaps_identified': novelty_assessment,
            'recommendations': self._generate_search_recommendations(
                len(high_relevance_patents), len(all_patents), len(all_papers)
            )
        }
    
    def _parse_patent_results(self, ai_response: str) -> List[Dict]:
        """Parse AI response into structured patent data"""
        patents = []
        
        # Simple parsing - in production, you'd want more robust parsing
        lines = ai_response.split('\n')
        current_patent = {}
        
        for line in lines:
            line = line.strip()
            if not line:
                if current_patent:
                    patents.append(current_patent)
                    current_patent = {}
                continue
            
            # Extract structured data from AI response
            if line.startswith('Title:') or 'Patent:' in line:
                if current_patent:
                    patents.append(current_patent)
                current_patent = {
                    'title': self._extract_value(line, ['Title:', 'Patent:']),
                    'patent_number': 'TBD',
                    'relevance_score': 70,  # Default
                    'pub_date': 'Unknown',
                    'inventors': 'Unknown',
                    'abstract': '',
                    'key_claims': 'Not specified'
                }
            elif 'Number:' in line or 'Patent No:' in line:
                current_patent['patent_number'] = self._extract_value(line, ['Number:', 'Patent No:'])
            elif 'Relevance:' in line or 'Score:' in line:
                score_text = self._extract_value(line, ['Relevance:', 'Score:'])
                current_patent['relevance_score'] = self._extract_numeric_score(score_text)
            elif 'Abstract:' in line:
                current_patent['abstract'] = self._extract_value(line, ['Abstract:'])
            elif 'Inventor' in line:
                current_patent['inventors'] = self._extract_value(line, ['Inventor:', 'Inventors:'])
        
        # Add the last patent if exists
        if current_patent:
            patents.append(current_patent)
        
        return patents[:20]  # Limit results
    
    def _parse_literature_results(self, ai_response: str) -> List[Dict]:
        """Parse AI response into structured literature data"""
        papers = []
        
        lines = ai_response.split('\n')
        current_paper = {}
        
        for line in lines:
            line = line.strip()
            if not line:
                if current_paper:
                    papers.append(current_paper)
                    current_paper = {}
                continue
            
            if 'Title:' in line or line.endswith('"'):
                if current_paper:
                    papers.append(current_paper)
                current_paper = {
                    'title': self._extract_value(line, ['Title:']).strip('"'),
                    'authors': 'Unknown',
                    'journal': 'Unknown',
                    'year': 'Unknown',
                    'relevance_score': 65,
                    'abstract': '',
                    'doi': 'N/A'
                }
            elif 'Author' in line:
                current_paper['authors'] = self._extract_value(line, ['Authors:', 'Author:'])
            elif 'Journal:' in line or 'Conference:' in line:
                current_paper['journal'] = self._extract_value(line, ['Journal:', 'Conference:'])
            elif 'Year:' in line or any(str(year) in line for year in range(1990, 2025)):
                current_paper['year'] = self._extract_year(line)
            elif 'Abstract:' in line:
                current_paper['abstract'] = self._extract_value(line, ['Abstract:'])
            elif 'Relevance:' in line or 'Score:' in line:
                score_text = self._extract_value(line, ['Relevance:', 'Score:'])
                current_paper['relevance_score'] = self._extract_numeric_score(score_text)
        
        if current_paper:
            papers.append(current_paper)
        
        return papers[:15]  # Limit results
    
    def _parse_product_results(self, ai_response: str) -> List[Dict]:
        """Parse AI response into structured product data"""
        products = []
        
        lines = ai_response.split('\n')
        current_product = {}
        
        for line in lines:
            line = line.strip()
            if not line:
                if current_product:
                    products.append(current_product)
                    current_product = {}
                continue
            
            if 'Product:' in line or 'Name:' in line:
                if current_product:
                    products.append(current_product)
                current_product = {
                    'name': self._extract_value(line, ['Product:', 'Name:']),
                    'company': 'Unknown',
                    'launch_date': 'Unknown',
                    'relevance_score': 60,
                    'description': '',
                    'key_features': []
                }
            elif 'Company:' in line:
                current_product['company'] = self._extract_value(line, ['Company:'])
            elif 'Launch:' in line or 'Date:' in line:
                current_product['launch_date'] = self._extract_value(line, ['Launch:', 'Date:'])
            elif 'Description:' in line:
                current_product['description'] = self._extract_value(line, ['Description:'])
            elif 'Features:' in line:
                features_text = self._extract_value(line, ['Features:'])
                current_product['key_features'] = [f.strip() for f in features_text.split(',')]
        
        if current_product:
            products.append(current_product)
        
        return products[:10]  # Limit results
    
    def _extract_value(self, line: str, prefixes: List[str]) -> str:
        """Extract value after prefix in a line"""
        for prefix in prefixes:
            if prefix in line:
                return line.split(prefix, 1)[1].strip()
        return line.strip()
    
    def _extract_numeric_score(self, text: str) -> int:
        """Extract numeric score from text"""
        import re
        
        # Look for numbers followed by % or /100
        patterns = [r'(\d+)%', r'(\d+)/100', r'(\d+)\s*out\s*of\s*100']
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return min(100, max(0, int(match.group(1))))
        
        # Look for standalone numbers
        numbers = re.findall(r'\d+', text)
        if numbers:
            score = int(numbers[0])
            if score <= 100:
                return score
        
        return 60  # Default score
    
    def _extract_year(self, text: str) -> str:
        """Extract year from text"""
        import re
        years = re.findall(r'(19|20)\d{2}', text)
        if years:
            return years[0]
        return 'Unknown'
    
    async def _generate_landscape_analysis(self, patents: List[Dict], papers: List[Dict], query: str) -> str:
        """Generate patent landscape analysis"""
        prompt = f"""
        Analyze the patent and literature landscape for: "{query}"
        
        PATENTS FOUND: {len(patents)} patents
        PAPERS FOUND: {len(papers)} academic papers
        
        Key patents include: {[p.get('title', 'Unknown')[:50] for p in patents[:5]]}
        Key papers include: {[p.get('title', 'Unknown')[:50] for p in papers[:3]]}
        
        Provide analysis covering:
        1. Overall technology maturity
        2. Key players and patent holders
        3. Technology trends and evolution
        4. Areas of intense patent activity
        5. Potential white spaces or opportunities
        
        Keep analysis concise but insightful.
        """
        
        return await self._query_ai_search(prompt)
    
    def _extract_key_findings(self, patents: List[Dict], papers: List[Dict], products: List[Dict]) -> List[str]:
        """Extract key findings from search results"""
        findings = []
        
        if len(patents) > 10:
            findings.append(f"Extensive patent activity found ({len(patents)} relevant patents)")
        elif len(patents) > 5:
            findings.append(f"Moderate patent activity ({len(patents)} relevant patents)")
        else:
            findings.append(f"Limited patent activity ({len(patents)} patents found)")
        
        if len(papers) > 5:
            findings.append(f"Strong academic research presence ({len(papers)} relevant papers)")
        
        if len(products) > 3:
            findings.append(f"Commercial products exist in this space ({len(products)} products)")
        
        # Analyze patent dates if available
        recent_patents = [p for p in patents if '2020' in str(p.get('pub_date', '')) or '2021' in str(p.get('pub_date', '')) or '2022' in str(p.get('pub_date', '')) or '2023' in str(p.get('pub_date', '')) or '2024' in str(p.get('pub_date', ''))]
        if len(recent_patents) > 3:
            findings.append("Recent patent filings indicate active development in this area")
        
        return findings
    
    async def _assess_novelty_gaps(self, query: str, patents: List[Dict]) -> str:
        """Assess potential novelty gaps based on prior art found"""
        if not patents:
            return "No significant prior art found - potential opportunity for novel invention."
        
        high_relevance = [p for p in patents if p.get('relevance_score', 0) >= 80]
        
        if len(high_relevance) > 2:
            return "Multiple highly relevant patents found. Novelty may be challenging - focus on specific differentiating features."
        elif len(high_relevance) == 1:
            return "One highly relevant patent found. Potential for novelty through different approach or improved implementation."
        else:
            return "No highly similar patents found. Good potential for novelty, but continue comprehensive search."
    
    def _generate_search_recommendations(self, high_rel_count: int, total_patents: int, total_papers: int) -> List[str]:
        """Generate recommendations based on search results"""
        recommendations = []
        
        if high_rel_count > 3:
            recommendations.append("Conduct detailed claim-by-claim analysis of most relevant patents")
        
        if total_patents > 20:
            recommendations.append("Consider narrowing invention scope to avoid dense patent areas")
        
        if total_papers < 3:
            recommendations.append("Search additional academic databases for comprehensive coverage")
        
        recommendations.append("Perform international patent search (EP, JP, CN) for global perspective")
        
        if high_rel_count == 0:
            recommendations.append("Expand search terms to ensure comprehensive prior art coverage")
        
        return recommendations

# Placeholder database client classes
class GooglePatentsClient:
    """Client for Google Patents API"""
    pass

class USPTOClient:
    """Client for USPTO API"""
    pass

class GoogleScholarClient:
    """Client for Google Scholar search"""
    pass

class SemanticScholarClient:
    """Client for Semantic Scholar API"""
    pass
