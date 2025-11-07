import os
from groq import Groq

def get_groq_client():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise EnvironmentError("GROQ_API_KEY missing in .env")
    return Groq(api_key=api_key)

async def llm_call(prompt: str, temp: float = 0.5) -> str:
    client = get_groq_client()
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile", 
        messages=[{"role": "user", "content": prompt}],
        temperature=temp,
        max_tokens=1500
    )
    return response.choices[0].message.content.strip()

async def research(state):
    from tools import tavily_research, google_trends_insight
    idea = state["idea"]
    research_text = await tavily_research(idea)
    trends = await google_trends_insight(idea)
    return {**state, "research": research_text, "trends": trends}

async def define_problem(state):
    prompt = f"""
You are a startup strategist with deep experience in identifying real-world pain points for underserved communities in emerging markets.
Write a comprehensive problem statement for: {state['idea']}

Requirements:
- Length: 200–250 words
- Structure:
    • Who is affected? (demographics, geography)
    • What is the pain point? (emotional + economic impact)
    • Why do current solutions fail?
    • Include real-world evidence or plausible data (e.g., "70% of farmers...")
- Tone: Empathetic, urgent, grounded

Research context:
{state['research']}
"""
    return {**state, "problem": await llm_call(prompt, 0.4)}

async def propose_solution(state):
    prompt = f"""
You are a senior product leader with 10+ years of experience building solutions for low-resource and non-urban users.
Design a detailed solution for:
Problem: {state['problem']}
Idea: {state['idea']}

Requirements:
- Length: 250–300 words
- Cover:
    • Product name and core concept
    • 4–5 key features with user benefits
    • Technology stack (AI models, mobile, voice, etc.)
    • Accessibility (language, offline, low-literacy design)
    • How it uniquely solves the problem better than alternatives
- Be specific: e.g., "Marathi voice NLP model trained on 10,000 farmer queries"
"""
    return {**state, "solution": await llm_call(prompt, 0.5)}

async def estimate_market(state):
    prompt = f"""
You are a market intelligence expert specializing in early-stage startups.
Estimate TAM/SAM/SOM for: {state['idea']}

Requirements:
- Length: 200–250 words
- Include:
    • TAM: Total opportunity (with assumption)
    • SAM: Serviceable market (geography + segment)
    • SOM: Realistic Year 1–2 capture (users + revenue)
    • Growth catalysts (govt schemes, smartphone penetration, etc.)
    • Target customer persona (name, age, location, behavior)
- Use India-specific data where possible
- Context: {state['research']} | Trends: {state['trends']}
"""
    return {**state, "market_size": await llm_call(prompt, 0.3)}

async def build_bmc(state):
    prompt = f"""
You are a startup founder and business model expert who has built multiple early-stage ventures.
Create an detailed Business Model Canvas for: {state['idea']}

Requirements:
- Length: 300–400 words
- Use this structure with rich detail:
  1. Customer Segments
  2. Value Propositions
  3. Channels
  4. Customer Relationships
  5. Revenue Streams
  6. Key Resources
  7. Key Activities
  8. Key Partnerships
  9. Cost Structure
- Be hyper-realistic for an early-stage Indian startup.
"""
    return {**state, "bmc": await llm_call(prompt, 0.5)}

async def plan_budget(state):
    prompt = f"""
You are an expert startup CFO with 10+ years of experience allocating budgets for early-stage ventures.
Allocate {state['budget']} for: {state['idea']}

Requirements:
- Length: 200–250 words
- Write in clear, professional paragraph form (NO markdown table)
- Cover these categories in order:
    1. Product Development
    2. Marketing & User Acquisition
    3. Team (founders, contractors, field staff)
    4. Operations (tech infrastructure, SMS, support)
    5. Legal & Compliance
    6. Contingency
- For each category:
    • Specify exact amount in the same currency as input (e.g., ₹ or $)
    • State the percentage of total budget
    • Justify with India-specific cost assumptions (e.g., "ML engineer at ₹800/hour", "field agent stipend ₹15,000/month")
    • Mention key deliverables (e.g., "MVP with Marathi voice AI", "onboarding 500 farmers in 3 districts")
- Ensure the total adds up exactly to {state['budget']}
- Use natural language, not bullet points. Example:
  "Product Development will receive ₹240,000 (40% of total budget) to build a WhatsApp-based MVP..."
"""
    return {**state, "budget_plan": await llm_call(prompt, 0.4)}

async def analyze_pros_cons(state):
    prompt = f"""
You are a startup advisor with deep experience in risk assessment and strategic planning.
Perform a detailed SWOT analysis for: {state['idea']}

Requirements:
- Length: 200–250 words
- Write in smooth paragraph form (NO bullet points, NO markdown)
- Naturally cover:
    Strengths: 3 key advantages
    Weaknesses: 3 internal risks with brief mitigations
    Opportunities: 2 market or timing advantages
    Threats: 2 external challenges
- Be brutally honest.
"""
    return {**state, "pros_cons": await llm_call(prompt, 0.6)}

async def judge_idea_quality(state):
    prompt = f"""
First, identify the startup's domain (e.g., agritech, healthtech, edtech, fintech, SaaS, climate tech).
Then, as a seasoned venture investor with 10+ years of experience in that sector , evaluate this startup.

Idea: {state['idea']}
Problem: {state['problem']}
Solution: {state['solution']}
Market: {state['market_size']}
BMC: {state['bmc']}
Budget: {state['budget_plan']}
SWOT: {state['pros_cons']}

Requirements:
- Length: 200–250 words
- Cover:
    • Why this matters for India
    • Scalability and defensibility
    • Team/budget realism
    • Biggest risk and how to de-risk
    • Investment recommendation
- End with exactly: Verdict: [Strong / Viable / Risky / Not Viable]
"""
    return {**state, "idea_judgment": await llm_call(prompt, 0.3)}

async def analyze_competitors(state):
    idea = state["idea"]
    prompt = f"""
You are a competitive intelligence analyst specializing in startups.
Analyze competitors for: "{idea}"

Tasks:
1. Identify 4 direct or adjacent competitors.
2. For each, provide: Strength, Weakness, Pricing, Differentiator.
3. Present as a plain-text table:
   Competitor | Strength | Weakness | Pricing | Differentiator
4. Add a 100-word summary of market positioning.

Example:
Competitor | Strength | Weakness | Pricing | Differentiator
AgriTechX | Strong rural network | Weak AI | ₹500/mo | Voice-first Marathi interface
...

Summary:
[Your analysis]
"""
    competitor_analysis = await llm_call(prompt, 0.5)
    state["competitor_analysis"] = competitor_analysis
    return state