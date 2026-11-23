import requests
from typing import TypedDict, Optional
from bs4 import BeautifulSoup
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langgraph.graph import StateGraph, END
from dotenv import load_dotenv
load_dotenv()
# 1. Define the Agent's State (Memory passed between nodes)
class AgentState(TypedDict):
    company_name: str
    url: str
    previous_analysis: Optional[str]
    current_analysis: Optional[str]
    changes: str
    severity: str          # AI decides: "NONE", "LOW", or "HIGH"
    strategy_advice: str   # Only generated if severity is HIGH
    final_output: str

llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite", temperature=0.0)

# --- NODE 1: Scrape & Analyze ---
def scrape_and_analyze_node(state: AgentState):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    try:
        response = requests.get(state["url"], headers=headers, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        text = soup.get_text(separator=' ', strip=True)[:15000]
    except Exception:
        return {"current_analysis": None, "severity": "ERROR", "final_output": "❌ Failed to fetch data."}

    prompt = PromptTemplate.from_template(
        """You are an expert EdTech competitive intelligence analyst. 
        Review this extracted website text from {company_name}.
        Extract clearly in bullet points:
        1. Courses & Batches
        2. Pricing & Discounts (exact numbers)
        3. Offline Centers (cities)
        4. Faculty & Announcements
        If not found, write 'Not mentioned'.
        Website Text: {text}"""
    )
    chain = prompt | llm | StrOutputParser()
    analysis = chain.invoke({"company_name": state["company_name"], "text": text})
    return {"current_analysis": analysis}

# --- NODE 2: Compare & Decide Severity (The Agentic Decision) ---
def compare_and_evaluate_node(state: AgentState):
    if not state["previous_analysis"]:
        return {
            "severity": "FIRST_RUN",
            "final_output": "💾 First run. Baseline saved."
        }

    prompt = PromptTemplate.from_template(
        """Compare these two snapshots for {company_name}.
        OLD: {old_data}
        NEW: {new_data}

        Identify ONLY concrete factual changes (prices, discounts, new courses, new cities, new faculty).
        Ignore wording or formatting changes.

        At the VERY FIRST LINE of your response, write ONLY ONE WORD for severity:
        - NONE (if no concrete facts changed)
        - LOW (minor updates like small text/feature tweaks)
        - HIGH (major business moves: price drop/hike, big discount, new city, or star faculty hired)

        Then on the next lines, write the exact changes."""
    )
    chain = prompt | llm | StrOutputParser()
    result = chain.invoke({
        "company_name": state["company_name"],
        "old_data": state["previous_analysis"],
        "new_data": state["current_analysis"]
    })

    lines = result.strip().split("\n")
    first_line = lines[0].upper()

    if "HIGH" in first_line:
        severity = "HIGH"
    elif "LOW" in first_line:
        severity = "LOW"
    else:
        severity = "NONE"

    changes_text = "\n".join(lines[1:]).strip()
    return {"severity": severity, "changes": changes_text}

# --- NODE 3: Business Strategy Node (Only runs on HIGH severity) ---
def strategy_node(state: AgentState):
    prompt = PromptTemplate.from_template(
        """You are an EdTech Business Strategist.
        Our competitor {company_name} just made a HIGH-IMPACT move:
        {changes}

        Give 2 short, practical counter-actions our EdTech company should take this week to protect our students and sales."""
    )
    chain = prompt | llm | StrOutputParser()
    advice = chain.invoke({
        "company_name": state["company_name"],
        "changes": state["changes"]
    })
    return {"strategy_advice": advice}

# --- NODE 4: Format Final Alert ---
def format_report_node(state: AgentState):
    if state["severity"] == "HIGH":
        output = (
            f"🔴 HIGH PRIORITY ALERT 🚨\n"
            f"{state['changes']}\n\n"
            f"💡 AI RECOMMENDED COUNTER-STRATEGY:\n"
            f"{state['strategy_advice']}"
        )
    elif state["severity"] == "LOW":
        output = f"🟡 Minor Update Detected:\n{state['changes']}"
    else:
        output = "✅ No changes detected."
    return {"final_output": output}

# --- CONDITIONAL EDGE (Routing Logic) ---
def route_after_scrape(state: AgentState):
    if state.get("severity") == "ERROR":
        return END
    return "compare_and_evaluate"

def route_by_severity(state: AgentState):
    sev = state.get("severity")
    if sev in ["FIRST_RUN", "NONE"]:
        return "format_report" if sev == "NONE" else END
    elif sev == "HIGH":
        return "generate_strategy"
    else:
        return "format_report"

# --- BUILD THE LANGGRAPH ---
workflow = StateGraph(AgentState)

workflow.add_node("scrape_and_analyze", scrape_and_analyze_node)
workflow.add_node("compare_and_evaluate", compare_and_evaluate_node)
workflow.add_node("generate_strategy", strategy_node)
workflow.add_node("format_report", format_report_node)

workflow.set_entry_point("scrape_and_analyze")
workflow.add_conditional_edges("scrape_and_analyze", route_after_scrape)
workflow.add_conditional_edges("compare_and_evaluate", route_by_severity)
workflow.add_edge("generate_strategy", "format_report")
workflow.add_edge("format_report", END)

competitor_agent = workflow.compile()

# Helper function called by main.py
def run_competitor_agent(company_name: str, url: str, previous_analysis: Optional[str]):
    initial_state = {
        "company_name": company_name,
        "url": url,
        "previous_analysis": previous_analysis,
        "current_analysis": None,
        "changes": "",
        "severity": "",
        "strategy_advice": "",
        "final_output": ""
    }
    return competitor_agent.invoke(initial_state)