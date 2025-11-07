import streamlit as st
import asyncio
import os
from dotenv import load_dotenv
from io import BytesIO
from pptx import Presentation
from pptx.util import Inches, Pt

load_dotenv()
if not os.getenv("GROQ_API_KEY") or not os.getenv("TAVILY_API_KEY"):
    st.error(" Missing GROQ_API_KEY or TAVILY_API_KEY in .env")
    st.stop()

from agent import ( research, define_problem, propose_solution, estimate_market, build_bmc, plan_budget, analyze_pros_cons, judge_idea_quality, llm_call)

def run_async(coro):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)

async def analyze_competitors(state):
    idea = state["idea"]
    prompt = f"""
    Provide 4 competitors for: {idea}
    Return a plain-text table with columns: Competitor | Strength | Weakness | Pricing | Differentiator
    One line per competitor. Be concise.
    """
    competitors = await llm_call(prompt, 0.5)
    state["competitors"] = competitors
    return state

def create_pptx(deck: dict) -> bytes:
    prs = Presentation()
    blank_layout = prs.slide_layouts[6] if len(prs.slide_layouts) > 6 else prs.slide_layouts[0]
    
    def add_slide(title, content):
        slide = prs.slides.add_slide(blank_layout)
        left = top = Inches(0.2)
        width = Inches(9)
        height = Inches(0.8)
        title_box = slide.shapes.add_textbox(left, top, width, height)
        tf = title_box.text_frame
        tf.text = title
        tf.paragraphs[0].font.size = Pt(28)
        tf.paragraphs[0].font.bold = True
        
        content_box = slide.shapes.add_textbox(Inches(0.5), Inches(1.2), Inches(9), Inches(5))
        tf2 = content_box.text_frame
        for line in str(content).split("\n"):
            p = tf2.add_paragraph()
            p.text = line
            p.font.size = Pt(16)
    
    slides = [
        ("Startup", deck.get("slide_1", "")),
        ("Problem", deck.get("slide_2", "")),
        ("Solution", deck.get("slide_3", "")),
        ("Market", deck.get("slide_4", "")),
        ("BMC", deck.get("slide_5", "")),
        ("Budget", deck.get("slide_6", "")),
        ("Pros & Cons", deck.get("slide_7", "")),
        ("Verdict", deck.get("slide_8", "")),
        ("Competitors", deck.get("slide_9", "")),
    ]
    
    for title, content in slides:
        add_slide(title, content)
    
    bio = BytesIO()
    prs.save(bio)
    bio.seek(0)
    return bio.getvalue()

if "state" not in st.session_state:
    st.session_state.state = None
if "current_step" not in st.session_state:
    st.session_state.current_step = "input"
if "final_deck" not in st.session_state:
    st.session_state.final_deck = None

st.set_page_config(page_title="Pitch Deck Assistant", layout="wide")
st.title(" Startup Pitch Deck Assistant")
st.markdown("Get a 9-slide pitch deck with PPTX export!")

if st.session_state.current_step == "input":
    idea = st.text_input(" Startup Idea", placeholder="e.g., AI crop advisor for Maharashtra farmers")
    budget = st.text_input(" Budget", placeholder="e.g., ₹600,000")
    
    if st.button("Generate Pitch Deck"):
        if not idea or not budget:
            st.error("Please provide both idea and budget.")
        else:
            with st.spinner("Researching..."):
                state = {"idea": idea, "budget": budget}
                state = run_async(research(state))
                st.session_state.state = state
                st.session_state.current_step = "problem"
                st.rerun()

elif st.session_state.current_step == "problem":
    state = st.session_state.state
    problem = run_async(define_problem(state))["problem"]
    edited = st.text_area("Problem Statement", value=problem, height=150)
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button(" Approve & Continue"):
            st.session_state.state["problem"] = edited
            st.session_state.current_step = "solution"
            st.rerun()
    with col2:
        if st.button(" Regenerate"):
            prompt = f'Rewrite problem incorporating: "{edited}"'
            try:
                new = run_async(llm_call(prompt, 0.4))
                st.session_state.state["problem"] = new
                st.rerun()
            except Exception as e:
                st.error(f"Failed: {e}")

elif st.session_state.current_step == "solution":
    state = st.session_state.state
    solution = run_async(propose_solution(state))["solution"]
    edited = st.text_area("Solution", value=solution, height=150)
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button(" Approve & Continue"):
            st.session_state.state["solution"] = edited
            st.session_state.current_step = "market"
            st.rerun()
    with col2:
        if st.button(" Regenerate"):
            prompt = f'Rewrite solution incorporating: "{edited}"'
            try:
                new = run_async(llm_call(prompt, 0.5))
                st.session_state.state["solution"] = new
                st.rerun()
            except Exception as e:
                st.error(f"Failed: {e}")

elif st.session_state.current_step == "market":
    state = st.session_state.state
    state = run_async(estimate_market(state))
    st.success(state["market_size"])
    st.session_state.state = state
    
    if st.button("Continue to BMC"):
        st.session_state.current_step = "bmc"
        st.rerun()

elif st.session_state.current_step == "bmc":
    state = st.session_state.state
    bmc = run_async(build_bmc(state))["bmc"]
    edited = st.text_area("Business Model Canvas", value=bmc, height=200)
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button(" Approve & Generate Deck"):
            st.session_state.state["bmc"] = edited
            state = st.session_state.state
            state = run_async(plan_budget(state))
            state = run_async(analyze_pros_cons(state))
            state = run_async(judge_idea_quality(state))
            state = run_async(analyze_competitors(state))  
            
            try:
                tagline = run_async(llm_call(f"Short tagline for: {state['idea']}", 0.4))[:70]
            except:
                tagline = " ".join(state['problem'].split()[:6]) + "..."
            
            deck = {
                "slide_1": f"Startup: {state['idea']}\nTagline: {tagline}\nBudget: {state['budget']}",
                "slide_2": state["problem"],
                "slide_3": state["solution"],
                "slide_4": state["market_size"],
                "slide_5": state["bmc"],
                "slide_6": state["budget_plan"],
                "slide_7": state["pros_cons"],
                "slide_8": state["idea_judgment"],
                "slide_9": state["competitors"],
            }
            st.session_state.final_deck = deck
            st.session_state.current_step = "final"
            st.rerun()
    with col2:
        if st.button(" Regenerate BMC"):
            prompt = f'Rewrite BMC incorporating: "{edited}"'
            try:
                new = run_async(llm_call(prompt, 0.5))
                st.session_state.state["bmc"] = new
                st.rerun()
            except Exception as e:
                st.error(f"Failed: {e}")

elif st.session_state.current_step == "final":
    st.subheader(" Your 9-Slide Pitch Deck")
    deck = st.session_state.final_deck
    slide_names = ["Startup Intro", "Problem", "Solution", "Market", "BMC", "Budget", "SWOT Analysis", "Verdict", "Competitor Analysis"]
    tabs = st.tabs(slide_names)
    
    for i, tab in enumerate(tabs, 1):
        with tab:
            st.text(deck.get(f"slide_{i}", ""))
    col1, col2 = st.columns(2)
    with col1:
        full_text = "\n\n".join([f"=== {slide_names[i-1]} ===\n{deck.get(f'slide_{i}', '')}" for i in range(1, 10)])
        st.download_button(" Download TXT", full_text, "pitch_deck.txt")
    with col2:
        try:
            pptx_data = create_pptx(deck)
            st.download_button(
                " Download PPTX", 
                pptx_data, 
                "pitch_deck.pptx",
                mime="application/vnd.openxmlformats-officedocument.presentationml.presentation"
            )
        except Exception as e:
            st.error(f"PPTX error: {e}")
    
    if st.button(" Start Over"):
        st.session_state.current_step = "input"
        st.session_state.state = None
        st.session_state.final_deck = None
        st.rerun()





