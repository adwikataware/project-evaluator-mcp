"""
Patentability Assessment Module
Analyzes inventions for novelty, non-obviousness, and utility
"""

import asyncio
import re
from typing import Dict, List, Any
import httpx
from .prior_art import PriorArtSearcher
from config.settings import PERPLEXITY_API_KEY, PERPLEXITY_API_URL

class PatentabilityAnalyzer:
    """Analyzes patentability based on USPTO criteria"""
    
    def __init__(self):
        self.prior_art_searcher = PriorArtSearcher()
        self.api_headers = {
            "Authorization": f"Bearer {PERPLEXITY_API_KEY}",
            "Content-Type": "application/json"
        }
    
    async def analyze(self, analysis_data: Dict) -> Dict[str, Any]:
        """Main patentability analysis function"""
        
        # Step 1: Quick prior art check
        prior_art_results = await self._quick_prior_art_check(analysis_data)
        
        # Step 2: Analyze individual criteria
        novelty_analysis = await self._analyze_novelty(analysis_data, prior_art_results)
        non_obviousness_analysis = await self._analyze_non_obviousness(analysis_data, prior_art_results)
        utility_analysis = await self._analyze_utility(analysis_data)
        subject_matter_analysis = await self._analyze_subject_matter(analysis_data)
        
        # Step 3: Calculate overall score and recommendation
        overall_score = self._calculate_overall_score(
            novelty_analysis['score'],
            non_obviousness_analysis['score'],
            utility_analysis['score'],
            subject_matter_analysis['eligible']
        )
        
        recommendation = self._generate_recommendation(overall_score, analysis_data['invention_type'])
        
        return {
            'overall_score': overall_score,
            'recommendation': recommendation,
            'confidence_level': self._calculate_confidence(prior_art_results),
            'novelty_score': novelty_analysis['score'],
            'novelty_analysis': novelty_analysis['analysis'],
            'non_obviousness_score': non_obviousness_analysis['score'],
            'non_obviousness_analysis': non_obviousness_analysis['analysis'],
            'utility_score': utility_analysis['score'],
            'utility_analysis': utility_analysis['analysis'],
            'subject_matter_analysis': subject_matter_analysis['analysis'],
            'strengths': self._identify_strengths(analysis_data, novelty_analysis, non_obviousness_analysis),
            'challenges': self._identify_challenges(analysis_data, prior_art_results),
            'recommendations': self._generate_specific_recommendations(overall_score, analysis_data),
            'next_steps': self._generate_next_steps(overall_score)
        }
    
    async def _quick_prior_art_check(self, analysis_data: Dict) -> Dict:
        """Perform quick prior art search for initial assessment"""
        search_params = {
            "query": self._extract_key_terms(analysis_data['description']),
            "domain": analysis_data.get('industry_sector', ''),
            "scope": "quick",
            "max_results": 20,
            "date_range": "10_years"
        }
        
        return await self.prior_art_searcher.search(search_params)
    
    async def _analyze_novelty(self, analysis_data: Dict, prior_art: Dict) -> Dict:
        """Analyze novelty criterion"""
        prompt = f"""
        As a patent examiner, analyze the novelty of this invention:
        
        INVENTION: {analysis_data['description']}
        TECHNICAL DETAILS: {analysis_data.get('technical_details', '')}
        
        PRIOR ART FOUND: 
        {self._format_prior_art_for_analysis(prior_art)}
        
        Assess novelty based on:
        1. Is this invention new and not previously disclosed?
        2. Are there identical or substantially similar disclosures?
        3. What are the key differentiating elements?
        
        Provide:
        - Novelty score (0-100)
        - Detailed analysis explaining the score
        - Key novel elements identified
        """
        
        result = await self._query_ai_analysis(prompt)
        score = self._extract_score_from_response(result)
        
        return {
            'score': score,
            'analysis': result
        }
    
    async def _analyze_non_obviousness(self, analysis_data: Dict, prior_art: Dict) -> Dict:
        """Analyze non-obviousness criterion"""
        prompt = f"""
        As a patent examiner, analyze the non-obviousness of this invention:
        
        INVENTION: {analysis_data['description']}
        TECHNICAL DETAILS: {analysis_data.get('technical_details', '')}
        INDUSTRY CONTEXT: {analysis_data.get('industry_sector', '')}
        
        RELEVANT PRIOR ART:
        {self._format_prior_art_for_analysis(prior_art)}
        
        Apply the Graham factors:
        1. Scope and content of prior art
        2. Differences between prior art and invention
        3. Level of ordinary skill in the art
        4. Secondary considerations (commercial success, long-felt need, etc.)
        
        Would this invention be obvious to a person having ordinary skill in the art?
        
        Provide:
        - Non-obviousness score (0-100)
        - Detailed Graham factors analysis
        - Key non-obvious combinations or improvements
        """
        
        result = await self._query_ai_analysis(prompt)
        score = self._extract_score_from_response(result)
        
        return {
            'score': score,
            'analysis': result
        }
    
    async def _analyze_utility(self, analysis_data: Dict) -> Dict:
        """Analyze utility criterion"""
        prompt = f"""
        Analyze the utility of this invention:
        
        INVENTION: {analysis_data['description']}
        TECHNICAL DETAILS: {analysis_data.get('technical_details', '')}
        INVENTION TYPE: {analysis_data.get('invention_type', '')}
        
        Assess:
        1. Does this invention have specific, substantial, and credible utility?
        2. What practical applications does it provide?
        3. Does it solve a real-world problem?
        4. Are there any utility issues (e.g., perpetual motion, impossible functions)?
        
        Provide:
        - Utility score (0-100)
        - Specific utility analysis
        - Practical applications identified
        """
        
        result = await self._query_ai_analysis(prompt)
        score = self._extract_score_from_response(result)
        
        return {
            'score': score,
            'analysis': result
        }
    
    async def _analyze_subject_matter(self, analysis_data: Dict) -> Dict:
        """Analyze subject matter eligibility"""
        prompt = f"""
        Analyze subject matter eligibility under 35 U.S.C. § 101:
        
        INVENTION: {analysis_data['description']}
        INVENTION TYPE: {analysis_data.get('invention_type', '')}
        
        Apply the Alice/Mayo framework:
        1. Is this directed to a law of nature, natural phenomenon, or abstract idea?
        2. If yes, does it contain an inventive concept that transforms it into patent-eligible subject matter?
        
        Consider recent USPTO guidance on software patents, AI inventions, and business methods.
        
        Determine if this is patent-eligible subject matter and explain why.
        """
        
        result = await self._query_ai_analysis(prompt)
        eligible = "eligible" in result.lower()
        
        return {
            'eligible': eligible,
            'analysis': result
        }
    
    def _extract_key_terms(self, description: str) -> str:
        """Extract key technical terms for prior art search"""
        # Simple keyword extraction - could be enhanced with NLP
        technical_terms = []
        
        # Common technical patterns
        patterns = [
            r'\b[A-Z]{2,}\b',  # Acronyms
            r'\b\w+(?:ing|ion|tion|sion)\b',  # Technical suffixes
            r'\b(?:system|method|apparatus|device|algorithm|protocol)\b',  # Technical words
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, description, re.IGNORECASE)
            technical_terms.extend(matches)
        
        # Remove duplicates and join
        unique_terms = list(set([term.lower() for term in technical_terms if len(term) > 3]))
        return ' '.join(unique_terms[:20])  # Limit to 20 terms
    
    async def _query_ai_analysis(self, prompt: str) -> str:
        """Query AI service for patent analysis"""
        payload = {
            "model": "sonar",
            "messages": [
                {
                    "role": "system",
                    "content": "You are an expert patent examiner with deep knowledge of USPTO guidelines, patent law, and technical innovation. Provide detailed, accurate analysis with specific reasoning."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 1500,
            "temperature": 0.1,
            "stream": False
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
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
                return f"Analysis error: {str(e)}"
    
    def _extract_score_from_response(self, response: str) -> int:
        """Extract numerical score from AI response"""
        # Look for patterns like "Score: 85/100" or "85 out of 100"
        score_patterns = [
            r'score[:\s]*(\d+)(?:/100|\s*out\s*of\s*100)',
            r'(\d+)/100',
            r'(\d+)\s*out\s*of\s*100'
        ]
        
        for pattern in score_patterns:
            match = re.search(pattern, response, re.IGNORECASE)
            if match:
                score = int(match.group(1))
                return min(100, max(0, score))  # Ensure score is between 0-100
        
        # Default scoring based on keywords if no explicit score found
        if any(word in response.lower() for word in ['excellent', 'strong', 'high']):
            return 80
        elif any(word in response.lower() for word in ['good', 'moderate', 'reasonable']):
            return 65
        elif any(word in response.lower() for word in ['poor', 'weak', 'low']):
            return 35
        else:
            return 50  # Neutral default
    
    def _calculate_overall_score(self, novelty: int, non_obviousness: int, utility: int, subject_matter_eligible: bool) -> int:
        """Calculate weighted overall patentability score"""
        if not subject_matter_eligible:
            return 0  # Not patentable if subject matter ineligible
        
        # Weighted scoring: novelty (40%), non-obviousness (40%), utility (20%)
        weighted_score = (novelty * 0.4) + (non_obviousness * 0.4) + (utility * 0.2)
        return int(weighted_score)
    
    def _generate_recommendation(self, overall_score: int, invention_type: str) -> str:
        """Generate filing recommendation based on score"""
        if overall_score >= 80:
            return f"STRONG RECOMMENDATION: File patent application. High patentability likelihood for {invention_type} inventions."
        elif overall_score >= 60:
            return f"MODERATE RECOMMENDATION: Consider filing with claim refinement. Good patentability potential for {invention_type}."
        elif overall_score >= 40:
            return f"WEAK RECOMMENDATION: Significant challenges exist. Consider alternative IP protection or invention improvements."
        else:
            return f"NOT RECOMMENDED: Low patentability likelihood. Consider trade secret protection or further R&D."
    
    def _calculate_confidence(self, prior_art_results: Dict) -> str:
        """Calculate confidence level based on prior art search completeness"""
        total_results = prior_art_results.get('total_results', 0)
        databases_searched = len(prior_art_results.get('databases_searched', []))
        
        if databases_searched >= 3 and total_results >= 20:
            return "High"
        elif databases_searched >= 2 and total_results >= 10:
            return "Medium"
        else:
            return "Low"
    
    def _identify_strengths(self, analysis_data: Dict, novelty: Dict, non_obviousness: Dict) -> List[str]:
        """Identify key strengths of the invention"""
        strengths = []
        
        if novelty['score'] >= 70:
            strengths.append("Strong novelty with clear differentiating features")
        
        if non_obviousness['score'] >= 70:
            strengths.append("Non-obvious combination of elements or unexpected advantages")
        
        if analysis_data.get('technical_details'):
            strengths.append("Detailed technical implementation provided")
        
        # Add more strength identification logic
        return strengths
    
    def _identify_challenges(self, analysis_data: Dict, prior_art: Dict) -> List[str]:
        """Identify potential challenges for patentability"""
        challenges = []
        
        high_relevance_patents = prior_art.get('high_relevance_patents', [])
        if len(high_relevance_patents) > 3:
            challenges.append(f"Multiple highly relevant patents found ({len(high_relevance_patents)} patents)")
        
        if analysis_data.get('invention_type') == 'software':
            challenges.append("Software patents face additional subject matter eligibility scrutiny")
        
        # Add more challenge identification logic
        return challenges
    
    def _generate_specific_recommendations(self, score: int, analysis_data: Dict) -> List[str]:
        """Generate specific recommendations based on analysis"""
        recommendations = []
        
        if score < 60:
            recommendations.append("Conduct more comprehensive prior art search")
            recommendations.append("Consider refining invention claims to emphasize novel aspects")
        
        if analysis_data.get('invention_type') == 'software':
            recommendations.append("Emphasize technical improvements and specific implementations")
        
        recommendations.append("Consult with patent attorney for professional opinion")
        
        return recommendations
    
    def _generate_next_steps(self, score: int) -> str:
        """Generate recommended next steps"""
        if score >= 70:
            return """
1. Prepare detailed patent application with claims
2. Consider filing provisional application for earlier priority date
3. Conduct freedom-to-operate analysis
4. Develop IP strategy including foreign filing considerations
"""
        elif score >= 50:
            return """
1. Refine invention description and claims
2. Conduct additional prior art search
3. Consider alternative embodiments
4. Evaluate cost-benefit of patent prosecution
"""
        else:
            return """
1. Reconsider invention improvements or alternative approaches
2. Evaluate trade secret protection
3. Focus on first-to-market advantages
4. Consider defensive publication to prevent others from patenting
"""
    
    def _format_prior_art_for_analysis(self, prior_art: Dict) -> str:
        """Format prior art results for AI analysis"""
        if not prior_art or prior_art.get('total_results', 0) == 0:
            return "No significant prior art found in initial search."
        
        formatted = "KEY PRIOR ART REFERENCES:\n"
        
        # Format high-relevance patents
        high_rel_patents = prior_art.get('high_relevance_patents', [])[:3]  # Top 3
        for i, patent in enumerate(high_rel_patents, 1):
            formatted += f"\n{i}. {patent['title']} ({patent['patent_number']})\n"
            formatted += f"   Abstract: {patent['abstract'][:200]}...\n"
            formatted += f"   Key Claims: {patent.get('key_claims', 'Not available')}\n"
        
        return formatted
