import os
from tavily import TavilyClient
from pytrends.request import TrendReq
import asyncio

tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

async def tavily_research(query: str) -> str:
    loop = asyncio.get_event_loop()
    results = await loop.run_in_executor(
        None,
        lambda: tavily_client.search(query=query, search_depth="advanced", max_results=6)
    )
    snippets = [
        f"Title: {r['title']}\nContent: {r['content'][:300]}"
        for r in results.get("results", [])
    ]
    return "\n\n".join(snippets)

async def google_trends_insight(idea: str) -> str:
    try:
        keywords = idea.split()[:3]
        pytrends = TrendReq(hl='en-US', tz=360)
        pytrends.build_payload(kw_list=keywords, timeframe='today 12-m', geo='IN') 
        interest = pytrends.interest_over_time()
        if not interest.empty:
            avg = interest[keywords[0]].mean()
            return f"Google Trends (12 months, India): Average interest = {avg:.1f}/100"
        return "Google Trends: No significant data in India."
    except Exception as e:
        return f"Google Trends (India): Limited data (error: {str(e)[:50]})"