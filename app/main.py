import asyncio
import aiohttp
import json
import os
import logging
import feedparser
from datetime import datetime, timedelta
from typing import List, Dict, Any

# FastHTML and MonsterUI imports
from fasthtml.common import *
from monsterui.all import *

# Local imports
try:
    from app.agents import (
        GroundedContentIntelligence,
        SerpBearClient,
        ContentOpportunityEngine,
        SimpleContentEngine,
        get_sample_keyword_data,
        get_sample_news,
    )
except ImportError as e:
    print(f"Import error: {e}")
    print("Make sure agents.py is in the same directory as main.py")
    raise

# Configuration
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from dotenv import load_dotenv
load_dotenv()

# Azure OpenAI Configuration
AZURE_OPENAI_AVAILABLE = all([
    os.getenv("AZURE_OPENAI_ENDPOINT"),
    os.getenv("AZURE_OPENAI_API_KEY"),
    os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME")
])

print("ENDPOINT:", os.getenv("AZURE_OPENAI_ENDPOINT"))
print("DEPLOYMENT:", os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"))

# SerpBear Configuration
SERPBEAR_CONFIG = {
    'url': os.getenv("SERPBEAR_BASE_URL", "https://serpbear-cian.greenbush-2e9a2859.westeurope.azurecontainerapps.io"),
    'api_key': os.getenv("SERPBEAR_API_KEY", "")
}

SERPBEAR_AVAILABLE = bool(SERPBEAR_CONFIG['api_key'])

# Initialize Azure OpenAI client
azure_openai_client = None
if AZURE_OPENAI_AVAILABLE:
    try:
        from openai import AsyncAzureOpenAI
        azure_openai_client = AsyncAzureOpenAI(
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
            api_key=os.getenv("AZURE_OPENAI_API_KEY"),
            api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
        )
    except ImportError:
        logger.error("Azure OpenAI library not available")
        AZURE_OPENAI_AVAILABLE = False

# ================================
# UPDATED FASTHTML APP SETUP WITH ING THEME
# ================================

app, rt = fast_app(
    hdrs=(
        # Favicon
        Link(rel="icon", type_="image/png", href="/app/logo_2.png"),
        Link(rel="shortcut icon", href="/app/logo_2.png"),
        # Scripts and Styles
        Script(src="https://unpkg.com/htmx.org@1.9.10"),
        Link(rel="stylesheet", href="https://cdn.jsdelivr.net/npm/daisyui@4.6.0/dist/full.min.css"),
        Script(src="https://cdn.tailwindcss.com"),
        Style("""
            /* ING Orange Theme */
            :root {
                --ing-orange: #ff6200;
                --ing-orange-light: #ff8533;
                --ing-orange-dark: #cc4e00;
                --ing-blue: #0066cc;
                --ing-gray: #f8f9fa;
            }
            
            body {
                background-color: white !important;
                font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            }
            
            .ing-brand-header {
                background: linear-gradient(135deg, var(--ing-orange) 0%, var(--ing-orange-light) 100%);
                box-shadow: 0 2px 10px rgba(255, 98, 0, 0.1);
            }
            
            .ing-card {
                background: white;
                border: 1px solid #e5e7eb;
                border-radius: 12px;
                box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
                transition: all 0.2s ease;
            }
            
            .ing-card:hover {
                transform: translateY(-2px);
                box-shadow: 0 4px 20px rgba(255, 98, 0, 0.08);
            }
            
            .ing-btn-primary {
                background: var(--ing-orange);
                border-color: var(--ing-orange);
                color: white;
            }
            
            .ing-btn-primary:hover {
                background: var(--ing-orange-dark);
                border-color: var(--ing-orange-dark);
            }
            
            .ing-accent {
                border-left: 4px solid var(--ing-orange);
            }
            
            .htmx-indicator { display: none; }
            .htmx-request .htmx-indicator { display: inline; }
            
            .workspace-area {
                min-height: 400px;
                background: #fafafa;
                border-radius: 12px;
                border: 2px dashed #e5e7eb;
            }
        """)
    )
)

# ================================
# AZURE OPENAI HELPER FUNCTIONS
# ================================

async def get_azure_openai_response(prompt: str, system_message: str = None) -> str:
    """Get response from Azure OpenAI"""
    if not azure_openai_client:
        raise Exception("Azure OpenAI not available")
    
    messages = []
    if system_message:
        messages.append({"role": "system", "content": system_message})
    messages.append({"role": "user", "content": prompt})
    
    response = await azure_openai_client.chat.completions.create(
        model=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4o"),
        messages=messages,
        temperature=0.4,
        max_tokens=2000
    )
    
    return response.choices[0].message.content

# ================================
# SERPBEAR API CLIENT
# ================================

async def get_keyword_rankings() -> List[Dict]:
    """Get keyword rankings using official SerpBear API"""
    
    if not SERPBEAR_AVAILABLE:
        logger.info("SerpBear not configured, using sample data")
        return get_sample_keyword_data()
    
    headers = {'Authorization': f'Bearer {SERPBEAR_CONFIG["api_key"]}'}
    timeout = aiohttp.ClientTimeout(total=10, connect=5)
    
    async with aiohttp.ClientSession(headers=headers, timeout=timeout) as session:
        
        # Get all domains
        domains_url = f"{SERPBEAR_CONFIG['url']}/api/domains"
        
        async with session.get(domains_url) as response:
            if response.status == 200:
                domains_data = await response.json()
                domains = domains_data.get('domains', [])
                
                if not domains:
                    logger.warning("No domains found in SerpBear")
                    return get_sample_keyword_data()
                
                # Get keywords for the first domain using domain name
                domain_name = domains[0]['domain']
                keywords_url = f"{SERPBEAR_CONFIG['url']}/api/keywords?domain={domain_name}"
                
                async with session.get(keywords_url) as kw_response:
                    if kw_response.status == 200:
                        keywords_data = await kw_response.json()
                        keywords = keywords_data.get('keywords', [])
                        
                        if keywords:
                            logger.info(f"Retrieved {len(keywords)} keywords from SerpBear")
                            
                            # Transform to our format using correct SerpBear field names
                            return [
                                {
                                    'keyword': kw.get('keyword', 'Unknown'),
                                    'position': kw.get('position', 0),
                                    'change': 0,  # Calculate from history if available
                                    'volume': kw.get('volume', 0),
                                    'difficulty': 50,  # Default since SerpBear doesn't provide this
                                    'url': kw.get('url', ''),
                                    'lastUpdated': kw.get('lastUpdated', ''),
                                    'history': kw.get('history', {})
                                }
                                for kw in keywords[:15]
                            ]
                        else:
                            return get_sample_keyword_data()
                    
                    elif kw_response.status == 401:
                        logger.error("SerpBear authentication failed")
                        return get_sample_keyword_data()
                    else:
                        logger.error(f"Keywords API returned status {kw_response.status}")
                        return get_sample_keyword_data()
                
            elif response.status == 401:
                logger.error("SerpBear authentication failed")
                return get_sample_keyword_data()
            else:
                logger.error(f"Domains API returned status {response.status}")
                return get_sample_keyword_data()

def get_sample_keyword_data() -> List[Dict]:
    """Sample keyword data"""
    return [
        {'keyword': 'ING Bank Netherlands', 'position': 3, 'change': 1, 'volume': 45000, 'difficulty': 70},
        {'keyword': 'digital banking NL', 'position': 8, 'change': -2, 'volume': 12000, 'difficulty': 65},
        {'keyword': 'mortgage rates Amsterdam', 'position': 15, 'change': 3, 'volume': 33000, 'difficulty': 80},
        {'keyword': 'sustainable investing', 'position': 12, 'change': 0, 'volume': 8500, 'difficulty': 60},
        {'keyword': 'open banking API', 'position': 22, 'change': 5, 'volume': 5500, 'difficulty': 55}
    ]

# ================================
# RSS FEED INTEGRATION
# ================================

async def get_financial_news_from_rss() -> List[Dict]:
    """Get financial news from RSS feeds"""
    try:
        import feedparser
    except ImportError:
        logger.error("feedparser not available")
        return get_sample_news()
    
    rss_feeds = [
        {
            'url': 'https://feeds.yahoo.com/rss/markets',
            'source': 'Yahoo Finance',
            'timeout': 8
        },
        {
            'url': 'https://feeds.marketwatch.com/marketwatch/topstories/',
            'source': 'MarketWatch',
            'timeout': 8
        }
    ]
    
    articles = []
    
    connector = aiohttp.TCPConnector(limit=3)
    timeout = aiohttp.ClientTimeout(total=8, connect=3)
    
    async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
        for feed_config in rss_feeds:
            try:
                async with session.get(feed_config['url']) as response:
                    if response.status == 200:
                        content = await response.text()
                        feed = feedparser.parse(content)
                        
                        for entry in feed.entries[:5]:  # Top 5 from each feed
                            articles.append({
                                'name': entry.get('title', 'No title'),
                                'description': entry.get('summary', 'No description'),
                                'provider': [{'name': feed_config['source']}],
                                'datePublished': entry.get('published', datetime.now().isoformat()),
                                'url': entry.get('link', '#')
                            })
                    else:
                        logger.warning(f"RSS feed {feed_config['source']} returned status {response.status}")
                        
            except Exception as e:
                logger.warning(f"RSS feed {feed_config['source']} failed: {e}")
                continue
    
    return articles[:10] if articles else get_sample_news()

def get_sample_news() -> List[Dict]:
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

async def get_financial_news() -> List[Dict]:
    """Get financial news with fallback"""
    try:
        rss_news = await get_financial_news_from_rss()
        return rss_news if rss_news else get_sample_news()
    except Exception as e:
        logger.error(f"News gathering failed: {e}")
        return get_sample_news()

# ================================
# ING-THEMED UI COMPONENTS
# ================================

def INGHeader():
    """Professional ING-branded header"""
    return Div(
        Container(
            DivFullySpaced(
                # Left: Logo and title
                DivLAligned(
                    Img(src="/app/logo_2.png", alt="ING", cls="h-12 w-auto mr-4"),
                    Div(
                        H1("Content Intelligence", cls=TextT.xl + TextT.bold + "text-white"),
                        P("Strategic Content Creation Platform", cls=TextT.sm + "text-white opacity-90")
                    )
                ),
                # Right: User actions
                DivLAligned(
                    Button("⚡ Generate Content",
                           cls="ing-btn-primary btn btn-sm mr-3",
                           hx_get="/api/content-opportunities",
                           hx_target="#main-workspace",
                           hx_indicator=".htmx-indicator"),
                    Button("🎯 Manage Keywords",
                           cls="btn btn-outline btn-sm text-white border-white hover:bg-white hover:text-orange-600",
                           hx_get="/api/choose-keywords",
                           hx_target="#keyword-management",
                           hx_indicator=".htmx-indicator"),
                    Loading(cls=LoadingT.ring + LoadingT.sm + "text-white ml-2", htmx_indicator=True)
                ),
                cls="py-6"
            ),
            cls=ContainerT.xl
        ),
        cls="ing-brand-header"
    )

def MetricsRow():
    """Key metrics overview"""
    metrics = [
        {"title": "Active Keywords", "value": "24", "change": "+3", "icon": "🎯"},
        {"title": "Avg. Position", "value": "8.2", "change": "+1.4", "icon": "📈"},
        {"title": "Content Created", "value": "12", "change": "+5", "icon": "📝"},
        {"title": "Traffic Impact", "value": "2.1K", "change": "+23%", "icon": "👥"}
    ]
    
    metric_cards = []
    for metric in metrics:
        metric_cards.append(
            Div(
                DivFullySpaced(
                    Div(
                        P(metric["title"], cls=TextT.sm + TextT.muted),
                        H3(metric["value"], cls=TextT.xl + TextT.bold + "text-gray-900")
                    ),
                    Div(metric["icon"], cls="text-2xl opacity-60")
                ),
                Div(
                    Span(metric["change"], cls="text-green-600 text-sm font-medium"),
                    Span(" vs last month", cls=TextT.xs + TextT.muted),
                    cls="mt-2"
                ),
                cls="ing-card p-6"
            )
        )
    
    return Grid(*metric_cards, gap=6, cols_lg=4, cols_md=2, cols_sm=1)

def NewsCard():
    """Live financial news card"""
    return Div(
        CardHeader(
            DivFullySpaced(
                DivLAligned(
                    Div("📡", cls="text-2xl mr-3"),
                    Div(
                        H3("Financial News", cls=TextT.lg + TextT.bold),
                        P("Real-time market updates", cls=TextT.sm + TextT.muted)
                    )
                ),
                Div("Live", cls="badge badge-success")
            )
        ),
        CardBody(
            Div(
                id="live-news",
                hx_get="/api/live-news",
                hx_trigger="load, every 5m",
                hx_swap="innerHTML",
                hx_indicator=".htmx-indicator",
                cls="space-y-3"
            ),
            cls="max-h-80 overflow-y-auto"
        ),
        cls="ing-card ing-accent"
    )

def SEOCard():
    """SEO performance tracking card"""
    return Div(
        CardHeader(
            DivFullySpaced(
                DivLAligned(
                    Div("📊", cls="text-2xl mr-3"),
                    Div(
                        H3("SEO Performance", cls=TextT.lg + TextT.bold),
                        P("Keyword ranking overview", cls=TextT.sm + TextT.muted)
                    )
                ),
                Button("⚙️ Manage",
                       cls="btn btn-sm btn-outline",
                       hx_get="/api/seo-management",
                       hx_target="#keyword-management")
            )
        ),
        CardBody(
            Div(
                id="seo-performance",
                hx_get="/api/seo-performance",
                hx_trigger="load, every 30s",
                hx_swap="innerHTML",
                hx_indicator=".htmx-indicator"
            ),
            cls="max-h-80 overflow-y-auto"
        ),
        cls="ing-card"
    )

def ContentWorkspace():
    """Main content generation workspace"""
    return Div(
        CardHeader(
            DivFullySpaced(
                DivLAligned(
                    Div("🚀", cls="text-2xl mr-3"),
                    Div(
                        H3("Content Opportunities", cls=TextT.lg + TextT.bold),
                        P("AI-powered content suggestions", cls=TextT.sm + TextT.muted)
                    )
                ),
                Button("🔄 Refresh",
                       cls="btn btn-sm btn-outline",
                       hx_get="/api/content-opportunities",
                       hx_target="#main-workspace")
            )
        ),
        CardBody(
            Div(
                id="main-workspace",
                cls="workspace-area p-8",
                children=[
                    DivCentered(
                        Div("🎯", cls="text-6xl opacity-30 mb-4"),
                        H4("Ready to Generate Content", cls=TextT.lg + TextT.bold + "text-gray-600"),
                        P("Click 'Generate Content' to discover new content opportunities", cls=TextT.muted),
                        Button("🚀 Start Generating",
                               cls="ing-btn-primary btn mt-4",
                               hx_get="/api/content-opportunities",
                               hx_target="#main-workspace",
                               hx_swap="innerHTML")
                    )
                ]
            )
        ),
        cls="ing-card"
    )

def KeywordManagementPanel():
    """Collapsible keyword management panel"""
    return Div(
        Div(
            id="keyword-management",
            cls="space-y-4"
        ),
        cls="mt-6"
    )

def OpportunityCard(headline: str, angle: str, keywords: str, urgency: str, seo_score: int):
    """Content opportunity card component - ING themed"""
    urgency_colors = {"high": "error", "medium": "warning", "low": "info"}
    urgency_color = urgency_colors.get(urgency.lower(), "info")
    
    score_color = "success" if seo_score >= 70 else "warning" if seo_score >= 50 else "info"
    
    return Card(
        CardHeader(
            DivFullySpaced(
                H4(headline, cls=TextT.bold + TextT.lg + "text-gray-900"),
                DivLAligned(
                    Div(f"SEO: {seo_score}", cls=f"badge badge-{score_color}"),
                    Div(urgency.title(), cls=f"badge badge-{urgency_color}")
                )
            )
        ),
        CardBody(
            P(angle, cls=TextT.muted + TextT.sm + "mb-3"),
            Div(
                Strong("Target Keywords: ", cls=TextT.xs + "text-gray-700"),
                Span(keywords, cls=TextT.xs + TextT.muted),
                cls="bg-gray-50 p-2 rounded-lg"
            )
        ),
        CardFooter(
            DivFullySpaced(
                Button("📝 Create Article",
                       cls="ing-btn-primary btn btn-sm",
                       hx_post="/api/generate-content",
                       hx_vals=json.dumps({"headline": headline, "angle": angle, "keywords": keywords}),
                       hx_target="#main-workspace",
                       hx_swap="innerHTML"),
                DivLAligned(
                    Button("💾 Save", cls="btn btn-ghost btn-sm"),
                    Button("📊 Analytics", cls="btn btn-ghost btn-sm")
                )
            )
        ),
        cls="ing-card ing-accent hover:shadow-lg transition-all duration-200 mb-4"
    )


def NewsItem(headline: str, summary: str, source: str, relevance: float):
    """ING-themed news item component"""
    relevance_badge = "success" if relevance > 0.7 else "warning" if relevance > 0.5 else "info"
    
    return Div(
        DivFullySpaced(
            Div(
                H5(headline, cls=TextT.bold + TextT.sm + "text-gray-900 mb-1"),
                P(summary, cls=TextT.muted + TextT.xs + "line-clamp-2")
            ),
            Div(
                Div(f"{relevance:.0%}", cls=f"badge badge-{relevance_badge} badge-sm"),
                P(source, cls=TextT.xs + TextT.muted + "mt-1")
            )
        ),
        cls="ing-card p-4 hover:bg-gray-50 transition-colors cursor-pointer mb-3"
    )

def KeywordRow(keyword: str, position: int, change: int, volume: int, difficulty: int):
    """SEO keyword row component - ING themed"""
    change_icon = "📈" if change > 0 else "📉" if change < 0 else "➖"
    change_color = "text-green-600" if change > 0 else "text-red-600" if change < 0 else "text-gray-500"
    
    position_badge = "success" if position <= 10 else "warning" if position <= 20 else "error"
    
    return Tr(
        Td(
            Div(
                Strong(keyword, cls=TextT.sm + "text-gray-900"),
                Div(f"Vol: {volume:,}" if volume > 0 else "Vol: —", cls=TextT.xs + TextT.muted)
            )
        ),
        Td(
            DivCentered(
                Span(f"#{position}", cls=f"badge badge-{position_badge}")
            )
        ),
        Td(
            DivCentered(
                Span(f"{change_icon} {abs(change) if change != 0 else '—'}", cls=change_color + " text-sm font-medium")
            )
        ),
        Td(
            DivCentered(
                Div(f"{difficulty}%", cls="text-sm text-gray-600") if difficulty > 0 else Span("—", cls="text-gray-400")
            )
        ),
        cls="hover:bg-orange-50 transition-colors border-b border-gray-100"
    )

# ================================
# MAIN DASHBOARD ROUTE - NEW ING DESIGN
# ================================

@rt("/")
async def dashboard():
    """ING Content Intelligence Dashboard - New Design"""
    return Title("ING Content Intelligence"), Div(
        # Professional ING Header
        INGHeader(),
        
        # Main Dashboard Content
        Container(
            # Key Metrics Overview
            Div(
                H2("Dashboard Overview", cls=TextT.xl + TextT.bold + "text-gray-900 mb-6 mt-8"),
                MetricsRow(),
                cls="mb-8"
            ),
            
            # Main Content Grid - Fixed Layout
            Grid(
                # Left Column: SEO Performance (1/3 width)
                SEOCard(),
                
                # Center Column: Financial News (1/3 width)
                NewsCard(),
                
                # Right Column: Content Workspace (1/3 width)
                ContentWorkspace(),
                
                gap=8,
                cols_lg=3,  # 3 equal columns
                cols_md=1,  # Stack on medium screens
                cls="mb-8"
            ),
            
            # Keyword Management Panel (Collapsible)
            KeywordManagementPanel(),
            
            cls=ContainerT.xl + " py-6"
        ),
        
        # Footer
        Div(
            Container(
                DivFullySpaced(
                    P("© 2025 ING Content Intelligence Platform", cls=TextT.xs + TextT.muted),
                    DivLAligned(
                        A("Documentation", href="#", cls=TextT.xs + "text-orange-600 hover:text-orange-700 mr-4"),
                        A("Support", href="#", cls=TextT.xs + "text-orange-600 hover:text-orange-700 mr-4"),
                        A("API Status", href="#", cls=TextT.xs + "text-orange-600 hover:text-orange-700")
                    )
                ),
                cls=ContainerT.xl + " py-4"
            ),
            cls="border-t border-gray-100 bg-gray-50 mt-12"
        ),
        
        cls="min-h-screen bg-white"
    )

# ================================
# API ROUTES - UPDATED FOR NEW DESIGN
# ================================

@rt("/api/content-opportunities")
async def content_opportunities_new():
    """Content opportunities with new card design"""
    if not azure_openai_client:
        return Div(
            Alert("⚠️ Azure OpenAI not available", cls=AlertT.warning),
            cls="p-4"
        )
        
    try:
        # Initialize simple engine
        simple_engine = SimpleContentEngine(
            azure_client=azure_openai_client,
            serpbear_client=SerpBearClient()
        )
        
        # Get RSS articles
        rss_articles = await get_financial_news_from_rss()
        
        # Get tracked keywords
        tracked_keywords = await get_keyword_rankings()
        
        # Scan news for relevance
        relevant_news = await simple_engine.scan_daily_news(rss_articles)
        
        # Match news to keywords
        content_opportunities = await simple_engine.match_news_to_keywords(tracked_keywords, relevant_news)
        
        # Convert to new UI cards
        if not content_opportunities:
            return Div(
                DivCentered(
                    Div("🔍", cls="text-4xl opacity-30 mb-4"),
                    H4("No opportunities found", cls=TextT.lg + "text-gray-600"),
                    P("Try refreshing or check your news sources", cls=TextT.muted),
                    Button("🔄 Try Again",
                           cls="ing-btn-primary btn mt-4",
                           hx_get="/api/content-opportunities",
                           hx_target="#main-workspace")
                ),
                cls="p-8"
            )
        
        opportunity_cards = []
        for opp in content_opportunities:
            opportunity_cards.append(
                OpportunityCard(
                    headline=opp.get('content_headline', 'Untitled'),
                    angle=opp.get('content_angle', 'No description'),
                    keywords=opp.get('matched_keyword', 'No keywords'),
                    urgency=opp.get('urgency', 'medium'),
                    seo_score=85  # Default score
                )
            )
        
        return Div(
            Alert(f"✨ Found {len(opportunity_cards)} content opportunities", cls=AlertT.success + " mb-6"),
            Div(*opportunity_cards, cls="space-y-4"),
            DivCentered(
                Button("🔄 Generate More",
                       cls="btn btn-outline btn-sm mt-6",
                       hx_get="/api/content-opportunities",
                       hx_target="#main-workspace")
            ),
            cls="p-6"
        )
        
    except Exception as e:
        logger.error(f"Content opportunities failed: {e}")
        return Div(
            Alert(f"❌ Error generating content: {str(e)}", cls=AlertT.error),
            Button("🔄 Retry",
                   cls="ing-btn-primary btn mt-4",
                   hx_get="/api/content-opportunities",
                   hx_target="#main-workspace"),
            cls="p-6"
        )

@rt("/api/choose-keywords")
async def choose_keywords_new():
    """Keywords selection with new design"""
    if not azure_openai_client:
        return Alert("⚠️ Azure OpenAI not available", cls=AlertT.warning)
        
    try:
        simple_engine = SimpleContentEngine(
            azure_client=azure_openai_client,
            serpbear_client=SerpBearClient()
        )
        
        new_keywords = await simple_engine.choose_keywords_to_track()
        
        keyword_pills = []
        for i, keyword in enumerate(new_keywords[:15]):
            keyword_pills.append(
                Span(
                    keyword,
                    Span(f"#{i+1}", cls="badge badge-primary badge-xs ml-2"),
                    cls="badge badge-outline badge-lg mr-2 mb-2"
                )
            )
        
        return Div(
            Alert("🎯 New Keywords Selected Successfully!", cls=AlertT.success + " mb-4"),
            Div(
                H4("Selected Keywords", cls=TextT.lg + TextT.bold + "mb-4"),
                Div(*keyword_pills, cls="flex flex-wrap"),
                cls="bg-gray-50 p-4 rounded-lg mb-4"
            ),
            DivFullySpaced(
                Button("✅ Add to SerpBear",
                       cls="ing-btn-primary btn",
                       hx_post="/api/add-keywords-serpbear",
                       hx_vals=json.dumps({"keywords": new_keywords})),
                Button("🔄 Generate New Set",
                       cls="btn btn-outline",
                       hx_get="/api/choose-keywords",
                       hx_target="#keyword-management")
            ),
            cls="ing-card p-6"
        )
        
    except Exception as e:
        logger.error(f"Keyword selection failed: {e}")
        return Alert(f"❌ Error selecting keywords: {str(e)}", cls=AlertT.error)

@rt("/api/live-news")
async def live_news_new():
    """Live news with new design"""
    try:
        news_results = await get_financial_news()
        
        if not news_results:
            return Div(
                DivCentered(
                    Div("📰", cls="text-3xl opacity-30 mb-2"),
                    P("No recent news available", cls=TextT.muted)
                ),
                cls="p-4"
            )
        
        news_items = []
        for article in news_results[:5]:  # Show top 5
            source_name = 'RSS Feed'
            if article.get('provider') and isinstance(article['provider'], list):
                source_name = article['provider'][0].get('name', 'RSS Feed')
            
            # Calculate relevance
            relevance = 0.8 + (len(article.get('name', '')) % 3) * 0.1
            
            news_items.append(NewsItem(
                headline=article.get('name', 'No headline'),
                summary=article.get('description', 'No description'),
                source=source_name,
                relevance=min(relevance, 1.0)
            ))
        
        return Div(*news_items, cls="space-y-2")
        
    except Exception as e:
        logger.error(f"News feed failed: {e}")
        return Alert("❌ News feed temporarily unavailable", cls=AlertT.warning)

@rt("/api/seo-performance")
async def seo_performance_new():
    """SEO performance with new table design"""
    try:
        keywords_data = await get_keyword_rankings()
        
        if not keywords_data:
            return Div(
                DivCentered(
                    Div("📊", cls="text-3xl opacity-30 mb-2"),
                    P("Connect SerpBear to see live data", cls=TextT.muted),
                    Button("⚙️ Configure SerpBear", cls="btn btn-sm btn-outline mt-2")
                ),
                cls="p-4"
            )
        
        keyword_rows = []
        for kw in keywords_data[:10]:  # Show top 10
            keyword_rows.append(KeywordRow(
                keyword=kw.get('keyword', 'Unknown'),
                position=kw.get('position', 0),
                change=kw.get('change', 0),
                volume=kw.get('volume', 0),
                difficulty=kw.get('difficulty', 0)
            ))
        
        return Table(
            Thead(
                Tr(
                    Th("Keyword", cls=TextT.left + TextT.bold),
                    Th("Position", cls=TextT.center + TextT.bold),
                    Th("Change", cls=TextT.center + TextT.bold),
                    Th("Difficulty", cls=TextT.center + TextT.bold)
                ),
                cls="bg-gray-50 border-b-2 border-orange-200"
            ),
            Tbody(*keyword_rows),
            cls="w-full table-auto"
        )
        
    except Exception as e:
        logger.error(f"SEO performance failed: {e}")
        return Alert("❌ SEO data temporarily unavailable", cls=AlertT.warning)

@rt("/api/add-keywords-serpbear")
async def add_keywords_to_serpbear(request):
    """Add keywords to SerpBear"""
    try:
        data = await request.json()
        keywords = data.get('keywords', [])
    except:
        return Alert("❌ Invalid request data", cls=AlertT.error)
    
    if not SERPBEAR_AVAILABLE:
        return Alert("⚠️ SerpBear not configured", cls=AlertT.warning)
    
    try:
        serpbear_client = SerpBearClient()
        domains = await serpbear_client.get_domains()
        
        if not domains:
            return Alert("❌ No domains found in SerpBear", cls=AlertT.error)
        
        # Get the domain properly - use 'domains' key from response
        domains_list = domains.get('domains', []) if isinstance(domains, dict) else domains
        if not domains_list:
            return Alert("❌ No domains in SerpBear response", cls=AlertT.error)
            
        domain_name = domains_list[0]['domain']  # Use domain name, not ID
        added_count = 0
        
        for keyword in keywords:
            try:
                # Add keyword using domain name
                headers = {'Authorization': f'Bearer {SERPBEAR_CONFIG["api_key"]}'}
                payload = {
                    "keyword": keyword,
                    "domain": domain_name,  # Use domain name
                    "country": "NL",
                    "device": "desktop"
                }
                
                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        f"{SERPBEAR_CONFIG['url']}/api/keywords",
                        json=payload,
                        headers=headers
                    ) as response:
                        if response.status == 200:
                            added_count += 1
                            logger.info(f"Added keyword to SerpBear: {keyword}")
                        else:
                            logger.warning(f"Failed to add keyword '{keyword}': HTTP {response.status}")
                            
            except Exception as e:
                logger.warning(f"Failed to add keyword '{keyword}': {e}")
        
        return Alert(f"✅ Added {added_count}/{len(keywords)} keywords to SerpBear",
                    cls=AlertT.success if added_count > 0 else AlertT.warning)
        
    except Exception as e:
        logger.error(f"SerpBear integration failed: {e}")
        return Alert(f"❌ SerpBear error: {str(e)}", cls=AlertT.error)

@app.post("/api/generate-content")
async def generate_content(headline: str, angle: str, keywords: str):
    """
    Triggers the full GEO content optimization workflow.
    This function has been updated to initiate the iterative optimization process.
    """
    if not azure_openai_client:
        return Div(
            Alert("⚠️ Azure OpenAI not available", cls=AlertT.warning),
            cls="p-6"
        )
    
    try:
        simple_engine = SimpleContentEngine(
            azure_client=azure_openai_client,
            serpbear_client=SerpBearClient()
        )
        
        # We need to simulate a target URL for the optimization
        # In a real app, this would be passed from the front end.
        mock_target_url = "https://www.ing.nl/en/personal"
        
        # Run the full GEO optimization flow
        optimization_result = await simple_engine.run_geo_optimization_flow({
            "content_headline": headline,
            "content_angle": angle,
            "target_keywords": keywords,
            "target_url": mock_target_url
        })
        
        if optimization_result["status"] == "Completed":
            # Generate a summary of the optimization process for the user
            summary_content = Div(
                H4("GEO Optimization Report", cls=TextT.lg + TextT.bold + "mb-4"),
                P(f"Successfully optimized content for the headline: '{headline}'."),
                P(f"Final simulated inclusion probability: {optimization_result['final_probability']:.2f}"),
                H5("Final Optimized Content Snippet:", cls=TextT.bold + "mt-4"),
                Div(P(optimization_result['final_content'], cls="text-sm text-gray-700 p-4 bg-gray-100 rounded-md"),
                    cls="p-2"),
                H5("Optimization Log:", cls=TextT.bold + "mt-4"),
                Div(
                    *[P(f"Iteration {log['iteration']}: {log['actions'][0]['action_type'].title()} content for sub-intent '{log['actions'][0]['sub-intent']}'. Simulated probability: {log['simulated_inclusion_probability']:.2f}")
                      for log in optimization_result['log']],
                    cls="p-2 text-sm"
                )
            )

            return Div(
                Alert("🚀 GEO Optimization Complete!", cls=AlertT.success + " mb-4"),
                Card(CardBody(summary_content), cls="ing-card"),
                cls="p-6"
            )
        else:
            return Div(
                Alert(f"❌ Optimization failed: {optimization_result['message']}", cls=AlertT.error),
                cls="p-6"
            )
        
    except Exception as e:
        logger.error(f"Content generation failed: {e}")
        return Alert(f"❌ Content generation error: {str(e)}", cls=AlertT.error)

# ================================
# STATIC FILE SERVING
# ================================

@rt("/static/{fname:path}")
async def serve_static(fname: str):
    """Serve static files like logo.png"""
    return FileResponse(f"static/{fname}")

# ================================
# SERVER STARTUP
# ================================

if __name__ == "__main__":
    print("🏦 Starting ING Content Intelligence Platform...")
    print(f"📊 SerpBear Available: {SERPBEAR_AVAILABLE}")
    print(f"🤖 Azure OpenAI Available: {AZURE_OPENAI_AVAILABLE}")
    
    serve(
        app,
        host="0.0.0.0",
        port=8000,
        reload=True
    )