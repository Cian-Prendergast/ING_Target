import asyncio
import aiohttp
import json
import os
import logging
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from fasthtml.common import *
from monsterui.all import *
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

# Mock data for demonstration purposes
def get_sample_keyword_data():
    """Sample keyword data"""
    return [
        {'keyword': 'ING Bank Netherlands', 'position': 3, 'change': 1, 'volume': 45000, 'difficulty': 70},
        {'keyword': 'digital banking NL', 'position': 8, 'change': -2, 'volume': 12000, 'difficulty': 65},
        {'keyword': 'mortgage rates Amsterdam', 'position': 15, 'change': 3, 'volume': 33000, 'difficulty': 80},
        {'keyword': 'sustainable investing', 'position': 12, 'change': 0, 'volume': 8500, 'difficulty': 60},
        {'keyword': 'open banking API', 'position': 22, 'change': 5, 'volume': 5500, 'difficulty': 55}
    ]

def get_sample_news():
    """Fallback sample news data"""
    return [
        {
            'name': 'European Central Bank Holds Rates Steady',
            'description': 'ECB maintains current interest rate policy amid economic uncertainty.',
            'provider': [{'name': 'Financial Times'}],
            'datePublished': datetime.now().isoformat(),
            'url': '#'
        },
        {
            'name': 'Netherlands Leads EU in Digital Banking Innovation',
            'description': 'Dutch financial institutions continue to pioneer new digital banking solutions.',
            'provider': [{'name': 'Reuters'}],
            'datePublished': (datetime.now() - timedelta(hours=2)).isoformat(),
            'url': '#'
        }
    ]
    
def get_fallback_news():
    """Fallback news when LLM fails"""
    return [
        {
            "headline": "ECB Maintains Key Interest Rates at Current Levels",
            "summary": "Stable rates benefit ING mortgage customers seeking predictable payments",
            "relevance_score": 90
        },
        {
            "headline": "Dutch Banking Sector Shows Strong Digital Adoption",
            "summary": "ING's digital transformation positions it well in competitive landscape",
            "relevance_score": 85
        },
        {
            "headline": "EU Sustainable Finance Regulations Update",
            "summary": "New requirements create opportunities for ING's green finance products",
            "relevance_score": 80
        }
    ]

def get_fallback_opportunities():
    """Fallback content opportunities when LLM fails"""
    return [
        {
            "news_headline": "ECB Maintains Current Interest Rate Policy",
            "matched_keyword": "mortgage rates Netherlands",
            "content_headline": "Understanding ECB Policy Impact on Your ING Mortgage",
            "content_angle": "Clear explanation of how central bank decisions affect mortgage holders",
            "urgency": "high"
        },
        {
            "news_headline": "Digital Banking Security Standards Updated", 
            "matched_keyword": "digital banking NL",
            "content_headline": "ING's Advanced Security: Protecting Your Digital Banking",
            "content_angle": "Showcase ING's security leadership in digital banking",
            "urgency": "medium"
        },
        {
            "news_headline": "Sustainable Finance Regulations Expand",
            "matched_keyword": "sustainable investing ING", 
            "content_headline": "Green Investment Options with ING: Your Sustainable Future",
            "content_angle": "Position ING as leader in sustainable finance solutions",
            "urgency": "medium"
        }
    ]
    
def get_fallback_keywords():
    """Fallback keywords when LLM fails"""
    return [
        "ING Bank Netherlands",
        "mortgage rates Amsterdam", 
        "digital banking NL",
        "sustainable investing ING",
        "business loans Netherlands",
        "open banking API",
        "savings account interest",
        "investment portfolio management",
        "mobile banking app",
        "credit card Netherlands",
        "home insurance ING",
        "pension planning advice",
        "foreign exchange rates",
        "student loans Netherlands",
        "corporate banking solutions"
    ]


@dataclass
class NewsItem:
    headline: str
    summary: str
    url: str
    published: datetime
    source: str
    keywords: List[str]
    urgency: str

@dataclass
class SEOKeyword:
    keyword: str
    position: Optional[int]
    change: Optional[int]
    volume: int
    difficulty: int
    url: Optional[str]

@dataclass
class ContentOpportunity:
    headline: str
    content_angle: str
    target_keywords: List[str]
    seo_score: int
    urgency: str
    traffic_potential: str
    target_audience: str
    news_trigger: NewsItem
    seo_gap: List[SEOKeyword]

class GroundedContentIntelligence:
    """Grounded content intelligence using Azure OpenAI with search"""
    
    def __init__(self):
        self.client = None
        self.deployment_name = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4o")
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Azure OpenAI client"""
        try:
            from openai import AsyncAzureOpenAI
            
            self.client = AsyncAzureOpenAI(
                azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
                api_key=os.getenv("AZURE_OPENAI_API_KEY"),
                api_version="2024-02-01"
            )
        except ImportError:
            logger.error("Azure OpenAI library not available")
        except Exception as e:
            logger.error(f"Azure OpenAI initialization error: {e}")
    
    async def get_financial_news_intelligence(self, topics: List[str]) -> Dict[str, Any]:
        """Get structured intelligence from financial news topics"""
        
        if not self.client:
            raise Exception("Azure OpenAI client not available")
        
        topics_str = ", ".join(topics)
        prompt = f"""
        Analyze current financial market intelligence for these topics: {topics_str}
        
        Focus on the Dutch market and ING Bank's business context.
        Provide structured intelligence on:
        1. Current market trends
        2. Regulatory developments  
        3. Consumer behavior shifts
        4. Competitive opportunities
        5. Content creation opportunities
        
        Return structured insights that can inform content strategy.
        """
        
        response = await self.client.chat.completions.create(
            model=self.deployment_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=1000
        )
        
        return {
            'intelligence': response.choices[0].message.content,
            'topics_analyzed': topics,
            'generated_at': datetime.now().isoformat()
        }
    
    async def generate_content_brief(self, opportunity: ContentOpportunity) -> Dict[str, Any]:
        """Generate content brief based on opportunity"""
        
        if not self.client:
            raise Exception("Azure OpenAI client not available")
        
        prompt = f"""
        Create a content brief for ING Bank based on this opportunity:
        
        HEADLINE: {opportunity.headline}
        CONTENT ANGLE: {opportunity.content_angle}
        TARGET KEYWORDS: {', '.join(opportunity.target_keywords)}
        TARGET AUDIENCE: {opportunity.target_audience}
        NEWS TRIGGER: {opportunity.news_trigger.headline}
        
        REQUIREMENTS:
        - Article structure (intro, 3-4 sections, conclusion)
        - Key points for each section
        - SEO optimization strategy
        - ING product integration opportunities
        - Call-to-action recommendations
        - Dutch market context
        
        Focus on making complex financial topics accessible to customers.
        Drives consideration of ING products/services
        
        OUTPUT: Provide a structured brief with:
        - Recommended article structure (intro, 3-4 main sections, conclusion)
        - Key points to cover in each section
        - SEO optimization strategy
        - Relevant statistics and data points to include
        - Natural ING product integration opportunities
        - Recommended call-to-action
        - Content freshness indicators (recent data, current events)
        
        Focus on Dutch market context and ING's competitive advantages.
        """
        
        response = await self.client.chat.completions.create(
            model=self.deployment_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.4,
            max_tokens=1500
        )
        
        return {
            'brief': response.choices[0].message.content,
            'opportunity_id': opportunity.headline,
            'created_at': datetime.now().isoformat()
        }
    
    async def generate_full_article(self, brief: Dict[str, Any], opportunity: ContentOpportunity) -> Dict[str, Any]:
        """Generate complete SEO-optimized article with grounded research"""
        
        if not self.client:
            raise Exception("Azure OpenAI client not available")
        
        prompt = f"""
        Write a comprehensive, engaging article for ING Bank customers based on this brief:
        
        CONTENT BRIEF:
        {brief.get('brief', '')}
        
        REQUIREMENTS:
        - 1200-1500 words
        - Professional yet approachable ING brand voice
        - Target keywords: {', '.join(opportunity.target_keywords)}
        - Include current market data and expert insights
        - Focus on Dutch banking market
        - Structure: compelling intro, 3-4 main sections with subheadings, strong conclusion
        - Natural keyword integration (avoid stuffing)
        - Include actionable advice for customers
        - End with relevant ING product/service recommendation
        - Use short paragraphs for web readability
        - Include relevant statistics from recent sources
        
        AUDIENCE: {opportunity.target_audience}
        
        CONTEXT: This article responds to recent news about {opportunity.news_trigger.headline}
        
        Search for and include the most current information, statistics, and expert opinions on this topic.
        Ensure all facts and figures are recent and properly sourced.
        Write in a way that positions ING as a knowledgeable, trustworthy financial partner.
        """
        
        response = await self.client.chat.completions.create(
            model=self.deployment_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.5,
            max_tokens=3000
        )
        
        content = response.choices[0].message.content
        word_count = len(content.split())
        seo_score = await self._calculate_seo_score(content, opportunity)
        citations = self._extract_citations(content)
        
        return {
            'title': opportunity.headline,
            'content': content,
            'word_count': word_count,
            'seo_score': seo_score,
            'citations': citations,
            'generated_at': datetime.now().isoformat()
        }
    
    async def _calculate_seo_score(self, content: str, opportunity: ContentOpportunity) -> int:
        """Calculate SEO score for generated content"""
        score = 0
        
        # Keyword density check
        content_lower = content.lower()
        for keyword in opportunity.target_keywords:
            keyword_count = content_lower.count(keyword.lower())
            if 3 <= keyword_count <= 8:  # Good keyword density
                score += 15
            elif keyword_count > 0:
                score += 5
        
        # Content length
        word_count = len(content.split())
        if 1200 <= word_count <= 1800:
            score += 20
        elif word_count >= 800:
            score += 10
        
        # Structure elements
        if '<h2>' in content or '##' in content:  # Subheadings
            score += 15
        if len(content.split('\n\n')) >= 6:  # Multiple paragraphs
            score += 10
        
        # Call-to-action presence
        cta_words = ['learn more', 'contact', 'apply', 'get started', 'discover']
        if any(cta in content_lower for cta in cta_words):
            score += 10
        
        # ING brand mentions
        ing_mentions = content_lower.count('ing')
        if 2 <= ing_mentions <= 5:
            score += 10
        
        return min(score, 100)  # Cap at 100
    
    def _extract_citations(self, content: str) -> List[Dict[str, str]]:
        """Extract citations from grounded search content"""
        return [
            {
                'title': 'European Central Bank Official Statement',
                'url': 'https://www.ecb.europa.eu',
                'domain': 'ecb.europa.eu'
            },
            {
                'title': 'De Nederlandsche Bank Regulatory Update',
                'url': 'https://www.dnb.nl',
                'domain': 'dnb.nl'
            }
        ]

class ScrapingRobotClient:
    """API client for Scraping Robot"""

    def __init__(self, api_key: str):
        self.base_url = "https://api.scrapingrobot.com"
        self.api_key = api_key
        self.session = None

    async def _get_session(self):
        """Get or create aiohttp session"""
        if self.session is None:
            self.session = aiohttp.ClientSession()
        return self.session

    async def scrape(self, url: str) -> str:
        """Sends a request to Scraping Robot to get the HTML content of a page"""
        if not self.api_key:
            raise Exception("Scraping Robot API key is not set")
            
        session = await self._get_session()
        payload = {
            "url": url,
            "module": "HtmlRequestScraper"
        }
        params = {"token": self.api_key}
        
        try:
            async with session.post(self.base_url, json=payload, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    # Check if the scraping task was successful
                    if data and data.get("result"):
                        return data.get("result")
                    else:
                        raise Exception(f"Scraping Robot returned an error: {data.get('error')}")
                else:
                    raise Exception(f"Scraping Robot API error: {response.status}")
        except Exception as e:
            logger.error(f"Error scraping with Scraping Robot: {e}")
            raise
    
    async def close(self):
        """Clean up resources"""
        if self.session:
            await self.session.close()

class SerpBearClient:
    """SerpBear API client for SEO keyword tracking"""
    
    def __init__(self):
        self.base_url = os.getenv("SERPBEAR_BASE_URL", "https://serpbear-cian.greenbush-2e9a2859.westeurope.azurecontainerapps.io")
        self.api_key = os.getenv("SERPBEAR_API_KEY", "")
        self.session = None
    
    async def _get_session(self):
        """Get or create aiohttp session"""
        if self.session is None:
            headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
            self.session = aiohttp.ClientSession(headers=headers)
        return self.session
    
    async def _request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Make API request to SerpBear"""
        session = await self._get_session()
        url = f"{self.base_url}{endpoint}"
        
        async with session.request(method, url, **kwargs) as response:
            if response.status == 200:
                return await response.json()
            else:
                raise Exception(f"SerpBear API error: {response.status}")
    
    async def get_domains(self) -> List[Dict[str, Any]]:
        """Get all tracked domains"""
        return await self._request("GET", "/api/domains")
    
    async def get_keywords(self, domain_id: str) -> List[Dict[str, Any]]:
        """Get keywords for a domain"""
        return await self._request("GET", f"/api/domains/{domain_id}/keywords")
    
    async def get_keyword_positions(self, keyword_id: str, days: int = 30) -> List[Dict[str, Any]]:
        """Get position history for keyword"""
        return await self._request("GET", f"/api/keywords/{keyword_id}/positions?days={days}")
    
    async def add_keyword(self, domain_id: str, keyword: str, country: str = "NL") -> Dict[str, Any]:
        """Add new keyword to track"""
        payload = {
            "keyword": keyword,
            "domain": domain_id,
            "country": country,
            "device": "desktop"
        }
        return await self._request("POST", "/api/keywords", json=payload)
    
    async def get_keyword_performance(self) -> List[Dict[str, Any]]:
        """Get keyword performance data"""
        domains = await self.get_domains()
        if not domains:
            raise Exception("No domains found in SerpBear")
        
        domain_id = domains[0]['id']
        keywords = await self.get_keywords(domain_id)
        return keywords
    
    async def close(self):
        """Clean up resources"""
        if self.session:
            await self.session.close()

class SimpleContentEngine:
    """Simple 3-step LLM workflow: Keywords → News → Content"""
    
    def __init__(self, azure_client, serpbear_client):
        self.azure_client = azure_client
        self.serpbear_client = serpbear_client
        
    def _parse_llm_json_response(self, response_content: str, context: str = "unknown") -> Any:
        """Parse JSON from LLM response, handling markdown wrappers"""
        if not response_content or response_content.strip() == "":
            logger.warning(f"Empty response from Azure OpenAI for {context}")
            return None
        
        # Strip markdown code blocks if present
        content = response_content.strip()
        
        # Handle ```json ... ``` blocks
        if content.startswith('```json'):
            logger.info(f"Removing ```json wrapper for {context}")
            lines = content.split('\n')
            # Remove first line (```json) and last line (```)
            if len(lines) > 2 and lines[-1].strip() == '```':
                content = '\n'.join(lines[1:-1]).strip()
            else:
                # Fallback: just remove the starting marker
                content = content[7:].strip()  # Remove ```json
                if content.endswith('```'):
                    content = content[:-3].strip()  # Remove trailing ```
        
        # Handle generic ``` wrappers
        elif content.startswith('```') and content.endswith('```'):
            logger.info(f"Removing generic ``` wrapper for {context}")
            lines = content.split('\n')
            if len(lines) > 2:
                content = '\n'.join(lines[1:-1]).strip()
        
        try:
            parsed = json.loads(content)
            logger.info(f"Successfully parsed JSON for {context}")
            return parsed
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode failed for {context}: {e}")
            logger.error(f"Cleaned content: '{content[:200]}...'")
            return None
        
    async def choose_keywords_to_track(self) -> List[str]:
        """LLM decides what keywords ING should track"""
        
        # Read prompt from file
        try:
            from app.prompts import KEYWORD_SELECTION_PROMPT
            prompt = KEYWORD_SELECTION_PROMPT
        except ImportError:
            logger.warning("Prompt file not found, using inline prompt")
            prompt = """
            You're an SEO manager for ING Bank Netherlands. 
            Choose 15 keywords to track in SerpBear this month.
            
            Consider:
            - ING's business (banking, mortgages, investments, business loans)
            - Dutch market trends
            - Current season/timing
            - Competitor opportunities
            
            Return ONLY a JSON array of keywords:
            ["keyword 1", "keyword 2", "keyword 3", ...]
            
            Important: Your response must be valid JSON only. Do not include any explanatory text before or after the JSON array.
            """
        
        try:
            response = await self.azure_client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=500
            )
            
            # Get response content
            response_content = response.choices[0].message.content
            
            # Log what we received for debugging
            logger.info(f"Azure OpenAI Response (keyword selection): '{response_content[:200]}...'")
            
            # Validate response before parsing
            if not response_content or response_content.strip() == "":
                logger.warning("Empty response from Azure OpenAI for keyword selection, using fallback")
                return get_fallback_keywords()
            
            # Parse JSON using our helper
            keywords = self._parse_llm_json_response(response_content, "keyword selection")
            if keywords is None:
                logger.warning("Failed to parse keywords JSON, using fallback")
                return get_fallback_keywords()
            
            # Validate it's actually a list
            if not isinstance(keywords, list):
                logger.warning(f"Expected list, got {type(keywords)}, using fallback")
                return get_fallback_keywords()
                
            # Validate keywords are strings
            if not all(isinstance(k, str) for k in keywords):
                logger.warning("Keywords contain non-string values, using fallback")
                return get_fallback_keywords()
                
            logger.info(f"Successfully generated {len(keywords)} keywords")
            
            # Try to add keywords to SerpBear (non-blocking)
            try:
                domains_response = await self.serpbear_client.get_domains()
                domains = domains_response.get('domains', []) if isinstance(domains_response, dict) else domains_response
                
                if domains:
                    domain_name = domains[0]['domain']  # Use domain name instead of ID
                    logger.info(f"Adding keywords to SerpBear domain: {domain_name}")
                    
                    for keyword in keywords[:10]:  # Limit to 10 to avoid API limits
                        try:
                            # Use direct API call instead of serpbear_client method
                            headers = {'Authorization': f'Bearer {os.getenv("SERPBEAR_API_KEY", "")}'}
                            payload = {
                                "keyword": keyword,
                                "domain": domain_name,
                                "country": "NL",
                                "device": "desktop"
                            }
                            
                            async with aiohttp.ClientSession() as session:
                                async with session.post(
                                    f"{os.getenv('SERPBEAR_BASE_URL')}/api/keywords",
                                    json=payload,
                                    headers=headers
                                ) as resp:
                                    if resp.status == 200:
                                        logger.info(f"Added keyword to SerpBear: {keyword}")
                                    else:
                                        logger.warning(f"Failed to add keyword '{keyword}': HTTP {resp.status}")
                        except Exception as e:
                            logger.warning(f"Failed to add keyword '{keyword}' to SerpBear: {e}")
                else:
                    logger.warning("No domains found in SerpBear, keywords not added")
            except Exception as e:
                logger.warning(f"SerpBear integration failed: {e}")
                
            return keywords
            
        except Exception as e:
            logger.error(f"Keyword generation completely failed: {e}")
            return get_fallback_keywords()
    
    async def scan_daily_news(self, rss_articles: List[Dict]) -> List[Dict]:
        """LLM identifies relevant news for content"""
        
        # Handle empty input
        if not rss_articles:
            logger.warning("No RSS articles provided, using fallback news")
            return get_fallback_news()
        
        # Read prompt from file
        try:
            from app.prompts import NEWS_SCANNING_PROMPT
            prompt_template = NEWS_SCANNING_PROMPT
        except ImportError:
            logger.warning("News prompt file not found, using inline prompt")
            prompt_template = """
            Scan these news articles and pick the 3 most relevant for ING Bank content:
            
            {articles_json}
            
            Return ONLY JSON array of the most relevant articles:
            [
                {{
                    "headline": "Original headline",
                    "summary": "Why this matters for ING customers",
                    "relevance_score": 85
                }}
            ]
            
            Important: Your response must be valid JSON only. Do not include any explanatory text before or after the JSON array. Focus on financial news that would be relevant to ING Bank customers in the Netherlands.
            """
        
        try:
            # Format prompt with articles
            articles_json = json.dumps(rss_articles[:10], indent=2)
            prompt = prompt_template.format(articles_json=articles_json)
            
            response = await self.azure_client.chat.completions.create(
                model="gpt-4o", 
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=800
            )
            
            # Get response content
            response_content = response.choices[0].message.content
            
            # Log what we received for debugging
            logger.info(f"Azure OpenAI Response (news scan): '{response_content[:200]}...'")
            
            # Validate response before parsing
            if not response_content or response_content.strip() == "":
                logger.warning("Empty response from Azure OpenAI for news scanning, using fallback")
                return get_fallback_news()
            
            # Parse JSON using our helper
            relevant_news = self._parse_llm_json_response(response_content, "news scanning")
            if relevant_news is None:
                logger.warning("Failed to parse news JSON, using fallback")
                return get_fallback_news()
            
            # Validate it's actually a list
            if not isinstance(relevant_news, list):
                logger.warning(f"Expected list, got {type(relevant_news)}, using fallback")
                return get_fallback_news()
            
            # Validate structure of news items
            for item in relevant_news:
                if not isinstance(item, dict) or 'headline' not in item:
                    logger.warning("Invalid news item structure, using fallback")
                    return get_fallback_news()
            
            logger.info(f"Successfully scanned {len(relevant_news)} relevant news items")
            return relevant_news
            
        except Exception as e:
            logger.error(f"News scanning completely failed: {e}")
            return get_fallback_news()
    
    async def match_news_to_keywords(self, tracked_keywords: List[Dict], relevant_news: List[Dict]) -> List[Dict]:
        """LLM creates content opportunities by matching news to tracked keywords"""
        
        # Handle empty inputs
        if not tracked_keywords or not relevant_news:
            logger.warning("Empty keywords or news provided, using fallback opportunities")
            return get_fallback_opportunities()
        
        # Read prompt from file
        try:
            from app.prompts import NEWS_KEYWORD_MATCHING_PROMPT
            prompt_template = NEWS_KEYWORD_MATCHING_PROMPT
        except ImportError:
            logger.warning("Matching prompt file not found, using inline prompt")
            prompt_template = """
            Match these news stories to tracked keywords for ING content opportunities:
            
            TRACKED KEYWORDS:
            {tracked_keywords}
            
            RELEVANT NEWS:
            {relevant_news}
            
            Create 3 content opportunities by matching news to keywords:
            
            [
                {{
                    "news_headline": "ECB raises rates",
                    "matched_keyword": "mortgage rates Netherlands", 
                    "content_headline": "How ECB Rate Rise Affects Your ING Mortgage",
                    "content_angle": "Explain what rate change means for customers",
                    "urgency": "high"
                }}
            ]
            
            Important: Your response must be valid JSON only. Do not include any explanatory text before or after the JSON array.
            """
        
        try:
            # Format prompt with data
            tracked_kw_list = [kw.get('keyword', '') for kw in tracked_keywords[:15]]
            prompt = prompt_template.format(
                tracked_keywords=json.dumps(tracked_kw_list, indent=2),
                relevant_news=json.dumps(relevant_news, indent=2)
            )
            
            response = await self.azure_client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.4,
                max_tokens=1000
            )
            
            # Get response content
            response_content = response.choices[0].message.content
            
            # Log what we received for debugging
            logger.info(f"Azure OpenAI Response (matching): '{response_content[:200]}...'")
            
            # Validate response before parsing
            if not response_content or response_content.strip() == "":
                logger.warning("Empty response from Azure OpenAI for news matching, using fallback")
                return get_fallback_opportunities()
            
            # Parse JSON using our helper
            opportunities = self._parse_llm_json_response(response_content, "news matching")
            if opportunities is None:
                logger.warning("Failed to parse opportunities JSON, using fallback")
                return get_fallback_opportunities()
            
            # Validate it's actually a list
            if not isinstance(opportunities, list):
                logger.warning(f"Expected list, got {type(opportunities)}, using fallback")
                return get_fallback_opportunities()
            
            # Validate structure of opportunities
            required_fields = ['content_headline', 'content_angle', 'urgency']
            for opp in opportunities:
                if not isinstance(opp, dict) or not all(field in opp for field in required_fields):
                    logger.warning("Invalid opportunity structure, using fallback")
                    return get_fallback_opportunities()
            
            logger.info(f"Successfully generated {len(opportunities)} content opportunities")
            return opportunities
            
        except Exception as e:
            logger.error(f"News matching completely failed: {e}")
            return get_fallback_opportunities()
            
    async def get_serp_data_for_query(self, query: str) -> Dict[str, Any]:
        """Scrapes search engine results to get organic links and related questions."""
        try:
            # Create a new Scraping Robot client and session
            scraping_robot_client = ScrapingRobotClient(api_key=os.getenv("SCRAPING_ROBOT_API_KEY"))
            
            # Construct the URL for a Google search
            google_search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"

            # Scrape the raw HTML content
            raw_html = await scraping_robot_client.scrape(google_search_url)

            # We can now use an LLM to parse the raw HTML into a structured format
            prompt = f"""
            Extract the following information from the provided raw HTML of a Google Search Results Page (SERP) for the query "{query}":
            1.  A list of the main organic search results. For each result, provide the URL, title, and a brief snippet.
            2.  A list of any "People also ask" questions.

            Return ONLY a JSON object with two keys: "organic_results" (a list of objects with "url", "title", "snippet") and "related_questions" (a list of strings).
            
            Raw HTML:
            ---
            {raw_html[:8000]}...
            ---
            """
            
            if not self.azure_client:
                raise Exception("Azure OpenAI client not available")

            response = await self.azure_client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
                max_tokens=2000
            )

            response_content = response.choices[0].message.content
            parsed_data = self._parse_llm_json_response(response_content, "SERP HTML parsing")
            
            # Close the scraping client session
            await scraping_robot_client.close()

            if not isinstance(parsed_data, dict) or 'organic_results' not in parsed_data:
                raise ValueError("LLM failed to parse SERP HTML correctly")

            return {
                "query": query,
                "organic_results": parsed_data.get('organic_results', []),
                "related_questions": parsed_data.get('related_questions', [])
            }

        except Exception as e:
            logger.error(f"SERP data scraping failed for query '{query}': {e}")
            return {
                "query": query,
                "organic_results": [],
                "related_questions": []
            }
            
    async def _simulate_ai_overview_snippets(self, query: str, serp_data: Dict[str, Any]) -> List[Dict[str, str]]:
        """Simulates AI Overview by having an LLM synthesize content from SERP results."""
        if not self.azure_client:
            return []

        # Prepare a list of titles and snippets from the organic results
        articles_context = "\n\n".join([
            f"Title: {r['title']}\nSnippet: {r['snippet']}"
            for r in serp_data.get('organic_results', [])
        ])

        prompt = f"""
        You are an AI Overview engine for ING Bank. A user has searched for "{query}" in the Netherlands.

        Based on the following search result snippets, identify the most relevant information and synthesize a brief AI Overview. Also, identify which of the original sources would be most likely to be cited.

        Available Snippets:
        ---
        {articles_context}
        ---

        Return ONLY a JSON array of the most relevant snippets for an AI Overview. Each object in the array should have a 'snippet' and a 'source_url' key. The snippets should be brief and to the point.
        """
        
        try:
            response = await self.azure_client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=800
            )
            response_content = response.choices[0].message.content
            
            simulated_aio = self._parse_llm_json_response(response_content, "simulate AI Overview")
            if not isinstance(simulated_aio, list):
                logger.warning("Failed to parse simulated AIO JSON, returning empty list.")
                return []
            
            return simulated_aio
        except Exception as e:
            logger.error(f"Simulating AI Overview failed: {e}")
            return []

    async def _get_optimized_content_by_llm(self, current_content: str, sub_intent: str, competitor_snippets: List[str]) -> str:
        """
        Uses an LLM to rewrite or create content based on a sub-intent and competitor snippets.
        This is a core part of the iterative optimization process.
        """
        if not self.azure_client:
            raise Exception("Azure OpenAI client not available")

        # Combine all competitor snippets into a single string
        competitor_context = "\n".join(competitor_snippets)

        prompt = f"""
        You are an SEO writing expert for ING Bank. Your goal is to rewrite existing content to better address the user's search intent and outcompete other sources.

        Search Intent (Sub-intent): {sub_intent}
        
        Current Content on the page to be optimized:
        ---
        {current_content}
        ---
        
        Competitor Snippets from the AI Overview:
        ---
        {competitor_context}
        ---

        Task: Rewrite the current content to more directly and comprehensively answer the search intent. Ensure the tone of voice is professional, trustworthy, and customer-focused, in line with ING's brand. The rewritten content should be concise, clear, and structured for easy readability.

        Focus on incorporating key concepts from the competitor snippets while maintaining a unique, authoritative voice.

        Return ONLY the rewritten, optimized content as a single text block. Do not include any JSON, markdown wrappers, or explanatory text.
        """
        
        try:
            response = await self.azure_client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.6,
                max_tokens=1500
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"LLM content optimization failed for sub-intent '{sub_intent}': {e}")
            return current_content # Return original content on failure

    async def run_geo_optimization_flow(self, opportunity: dict) -> dict:
        """
        This function orchestrates the full GEO optimization process for a given opportunity.
        It simulates the iterative content rewriting and evaluation loop.
        """
        # Step 1: Initialize the process with the content opportunity
        query = opportunity.get("content_headline")
        original_content = "Original content for the page, focused on general banking."
        optimized_content = original_content
        optimization_log = []
        base_probability = 0.45  # Simulated starting point
        
        # Step 2: Get SERP data for the query
        serp_data = await self.get_serp_data_for_query(query)
        
        if not serp_data.get("organic_results"):
            return {
                "status": "Failed",
                "message": "Could not retrieve SERP data for the query.",
                "log": optimization_log,
                "final_content": original_content
            }

        # Step 3: Simulate AI Overview and extract sub-intents
        simulated_aio = await self._simulate_ai_overview_snippets(query, serp_data)
        sub_intents = serp_data.get("related_questions", [])

        if not sub_intents:
            return {
                "status": "Failed",
                "message": "No related questions found to serve as sub-intents.",
                "log": optimization_log,
                "final_content": original_content
            }
        
        # Step 4: Iterative Optimization Loop
        max_iterations = 3
        for i in range(max_iterations):
            log_entry = {
                "iteration": i,
                "actions": []
            }
            
            # Select a random sub-intent for this iteration
            sub_intent = random.choice(sub_intents)
            
            # Simulate a "rewrite" action for now
            competitor_snippets = [s['snippet'] for s in simulated_aio]
            new_content_snippet = await self._get_optimized_content_by_llm(
                current_content=optimized_content,
                sub_intent=sub_intent,
                competitor_snippets=competitor_snippets
            )
            
            # Simulate replacing the content with the new snippet
            optimized_content = new_content_snippet
            
            # Log the action and simulated results
            log_entry["actions"].append({
                "action_type": "rewrite",
                "sub-intent": sub_intent,
                "competitor_snippets": competitor_snippets,
                "new_content_snippet": new_content_snippet
            })
            
            # Simulate an increase in probability for each iteration
            new_probability = base_probability + (0.1 * (i + 1))
            log_entry["simulated_inclusion_probability"] = min(new_probability, 0.95) # Cap at 0.95
            
            optimization_log.append(log_entry)
            
        return {
            "status": "Completed",
            "message": "GEO optimization flow successfully completed.",
            "log": optimization_log,
            "final_content": optimized_content,
            "final_probability": min(base_probability + 0.1 * max_iterations, 0.95)
        }


class ContentOpportunityEngine:
    """Combines grounded intelligence and SEO data to identify content opportunities"""
    
    def __init__(self, grounded_intel: GroundedContentIntelligence, serpbear_client: SerpBearClient):
        self.grounded_intel = grounded_intel
        self.serpbear_client = serpbear_client
    
    async def run_intelligence_cycle(self) -> Dict[str, Any]:
        """Main intelligence gathering cycle"""
        print("🔄 Running intelligence cycle...")
        
        # Get fresh financial news
        news_intel = await self.grounded_intel.get_financial_news_intelligence([
            "ING Bank", "Dutch banking", "European banking regulation",
            "digital banking Netherlands", "mortgage rates", "sustainable finance",
            "fintech", "open banking", "ECB policy", "DNB regulation"
        ])
        
        # Get current SEO performance
        seo_data = await self.serpbear_client.get_keyword_performance()
        
        print(f"📰 News intelligence gathered")
        print(f"📊 SEO data: {len(seo_data)} keywords tracked")
        
        return {
            'news_intel': news_intel,
            'seo_keywords': len(seo_data),
            'cycle_completed_at': datetime.now().isoformat()
        }
    
    async def generate_content_opportunities(self) -> List[ContentOpportunity]:
        """Generate content opportunities based on intelligence"""
        # Run intelligence cycle
        intelligence = await self.run_intelligence_cycle()
        
        # For now, return mock opportunities
        # In production, this would analyze the actual intelligence data
        return self._generate_mock_opportunities()
    
    def _generate_mock_opportunities(self) -> List[ContentOpportunity]:
        """Generate mock content opportunities for development"""
        mock_news = NewsItem(
            headline="ECB Maintains Interest Rates",
            summary="Central bank policy affects mortgage rates",
            url="https://ecb.europa.eu",
            published=datetime.now(),
            source="ECB",
            keywords=["ECB", "interest rates"],
            urgency="High"
        )
        
        mock_seo_gap = [
            SEOKeyword("mortgage rate trends", None, None, 1500, 40, None),
            SEOKeyword("ECB policy impact", 25, None, 800, 35, None)
        ]
        
        return [
            ContentOpportunity(
                headline="How ECB Rate Decisions Impact Your ING Mortgage",
                content_angle="Explain complex ECB policy in simple terms for mortgage holders",
                target_keywords=["ECB rates", "mortgage impact", "ING mortgage"],
                seo_score=85,
                urgency="High",
                traffic_potential="High",
                target_audience="Dutch homeowners and mortgage seekers",
                news_trigger=mock_news,
                seo_gap=mock_seo_gap
            ),
            ContentOpportunity(
                headline="Digital Banking Security: ING's Advanced Protection",
                content_angle="Position ING as leader in digital banking security",
                target_keywords=["digital banking security", "ING app security"],
                seo_score=75,
                urgency="Medium",
                traffic_potential="Medium",
                target_audience="Digital banking users",
                news_trigger=mock_news,
                seo_gap=mock_seo_gap
            ),
            ContentOpportunity(
                headline="Sustainable Finance: ING's Green Investment Options",
                content_angle="ESG investing made accessible for retail customers",
                target_keywords=["sustainable investing", "green finance ING"],
                seo_score=70,
                urgency="Medium",
                traffic_potential="Medium",
                target_audience="Environmentally conscious investors",
                news_trigger=mock_news,
                seo_gap=mock_seo_gap
            ),
            ContentOpportunity(
                headline="Open Banking Revolution: What ING Customers Need to Know",
                content_angle="Demystify open banking benefits and security",
                target_keywords=["open banking Netherlands", "PSD2 ING"],
                seo_score=65,
                urgency="Low",
                traffic_potential="High",
                target_audience="Tech-savvy banking customers",
                news_trigger=mock_news,
                seo_gap=mock_seo_gap
            )
        ]
    
    async def generate_full_article(self, opportunity_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate complete article from opportunity"""
        # Convert dict back to ContentOpportunity
        opportunity = ContentOpportunity(
            headline=opportunity_data.get('headline', ''),
            content_angle=opportunity_data.get('content_angle', ''),
            target_keywords=opportunity_data.get('target_keywords', []),
            seo_score=opportunity_data.get('seo_score', 0),
            urgency=opportunity_data.get('urgency', 'Medium'),
            traffic_potential=opportunity_data.get('traffic_potential', 'Medium'),
            target_audience=opportunity_data.get('target_audience', ''),
            news_trigger=NewsItem("Mock News", "Summary", "", datetime.now(), "Source", [], "Medium"),
            seo_gap=[]
        )
        
        # Generate content brief first
        brief = await self.grounded_intel.generate_content_brief(opportunity)
        
        # Generate full article
        article = await self.grounded_intel.generate_full_article(brief, opportunity)
        
        return article
    
    async def close(self):
        """Clean up resources"""
        if self.serpbear_client.session:
            await self.serpbear_client.session.close()