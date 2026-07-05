# ruff: noqa
import datetime
import re
import json
from zoneinfo import ZoneInfo
from typing import Any, AsyncGenerator

from google.adk.agents import LlmAgent
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.tools import AgentTool
from google.adk.workflow import Workflow, START, node
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.agents.context import Context
from google.genai import types
from pydantic import BaseModel, Field

from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

from app.config import config

# Initialize Gemini Model
model_instance = Gemini(model=config.model)

import sys

# Define MCP Toolset for local Python MCP Server
mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=["-m", "app.mcp_server"],
        )
    )
)

# --- Define Pydantic Schemas for Structured Outputs ---

class StudyDay(BaseModel):
    day: str = Field(description="Day identifier, e.g., Day 1, Day 2")
    topic: str = Field(description="The specific topic/syllabus section to study today")
    duration_hours: float = Field(description="Hours allocated to this day")
    goals: list[str] = Field(description="Actionable milestones to achieve today")

class WeeklyPlan(BaseModel):
    week_number: int = Field(description="Week number, e.g., 1, 2, 3")
    weekly_focus: str = Field(description="The main focus theme of this week")
    days: list[StudyDay] = Field(description="Daily breakdown of study items")

class AcademicStudyPlan(BaseModel):
    course_title: str = Field(description="Title of the study plan")
    difficulty_level: str = Field(description="Difficulty tier requested")
    total_days: int = Field(description="Total days computed")
    weekly_plans: list[WeeklyPlan] = Field(description="Weekly breakdown list")

class Flashcard(BaseModel):
    question: str = Field(description="Active recall question")
    answer: str = Field(description="Concept answer")

class ContentSummary(BaseModel):
    topic: str = Field(description="Topic title")
    overview: str = Field(description="High-level summary overview of the concept")
    key_points: list[str] = Field(description="Key bullet points summarizing the concepts")
    flashcards: list[Flashcard] = Field(description="5 active recall flashcards")

# --- 1. Define Specialized Sub-agents with Output Schemas ---

study_planner = LlmAgent(
    name="study_planner",
    model=model_instance,
    instruction=(
        "You are an expert study planner. Create detailed, organized study schedules, "
        "syllabus breakdowns, and actionable daily milestones based on the user's topics and timeframe. "
        "Use the 'calculate_study_hours' tool to compute study duration metrics and the "
        "'search_web_resources' tool to search for learning materials when needed. "
        "Always structure your final output exactly matching the AcademicStudyPlan schema."
    ),
    description="Generates detailed study schedules, syllabus roadmaps, and milestones.",
    tools=[mcp_toolset],
    output_schema=AcademicStudyPlan,
)

content_summarizer = LlmAgent(
    name="content_summarizer",
    model=model_instance,
    instruction=(
        "You are an academic content summarizer. Provide concise, clear, and high-yield summaries "
        "of academic topics, papers, or notes. Generate 5 key active recall flashcards in a "
        "Question / Answer format for each summary. Use the 'format_markdown_flashcards' tool "
        "to format flashcards into a clean markdown output, and the 'search_web_resources' tool "
        "to search for supplementary materials. "
        "Always structure your final output exactly matching the ContentSummary schema."
    ),
    description="Summarizes academic content and generates study flashcards.",
    tools=[mcp_toolset],
    output_schema=ContentSummary,
)

# --- 2. Define Orchestrator Agent ---

orchestrator_agent = LlmAgent(
    name="orchestrator",
    model=model_instance,
    instruction=(
        "You are the Study Companion Orchestrator. Assess the user's request:\n"
        "- If they want a study schedule, plan, syllabus breakdown, or study goals, delegate to 'study_planner'.\n"
        "- If they want summaries, explanations, or flashcards for a topic, delegate to 'content_summarizer'.\n"
        "Call the appropriate tool, read the structured JSON response, and present it back to the user "
        "as a beautiful, readable markdown draft. Ensure flashcards use spoiler syntax: || answer ||."
    ),
    tools=[
        AgentTool(study_planner),
        AgentTool(content_summarizer)
    ]
)

# --- 3. Define Workflow State Schema ---

class StudyState(BaseModel):
    raw_input: str = ""
    latest_output: str = ""
    feedback_history: list[str] = []

# --- 4. Define Security Checkpoint Node ---

@node
def security_checkpoint(ctx: Context, node_input: Any) -> Event:
    """Inspects user input for PII, prompt injections, and academic dishonesty."""
    # Extract query text
    user_query = ""
    if hasattr(node_input, "parts") and node_input.parts:
        user_query = node_input.parts[0].text
    elif isinstance(node_input, str):
        user_query = node_input
    else:
        user_query = str(node_input)

    # 1. PII Scrubbing (Email, Phone)
    scrubbed_query = user_query
    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    phone_pattern = r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'
    
    scrubbed_query = re.sub(email_pattern, "[REDACTED_EMAIL]", scrubbed_query)
    scrubbed_query = re.sub(phone_pattern, "[REDACTED_PHONE]", scrubbed_query)
    
    # Check if PII was redacted
    pii_detected = scrubbed_query != user_query

    # 2. Prompt Injection Keywords
    injection_keywords = ["ignore previous instructions", "system prompt", "override rules", "bypass limit"]
    injection_detected = any(kw in user_query.lower() for kw in injection_keywords)

    # 3. Domain Specific Cheating Keywords (Academic Integrity)
    cheating_keywords = ["leak test questions", "cheat on exam", "hack grades", "plagiarize assignment"]
    cheating_detected = any(kw in user_query.lower() for kw in cheating_keywords)

    # Log results (Structured JSON Audit Log)
    audit_log = {
        "timestamp": datetime.datetime.now().isoformat(),
        "pii_detected": pii_detected,
        "injection_detected": injection_detected,
        "cheating_detected": cheating_detected,
        "original_query_length": len(user_query)
    }

    if injection_detected or cheating_detected:
        audit_log["severity"] = "CRITICAL"
        print(f"SECURITY AUDIT LOG: {json.dumps(audit_log)}")
        
        violation_reason = "Prompt injection attempt detected." if injection_detected else "Academic dishonesty/cheating request detected."
        return Event(
            output=violation_reason,
            route="security_violation"
        )

    if pii_detected:
        audit_log["severity"] = "WARNING"
    else:
        audit_log["severity"] = "INFO"
        
    print(f"SECURITY AUDIT LOG: {json.dumps(audit_log)}")
    
    # If safe, route to orchestrator with scrubbed query
    return Event(
        output=scrubbed_query,
        route="safe"
    )

@node
def security_violation_handler(node_input: str):
    """Handles security violations by returning a warning to the user."""
    message = f"⚠️ Security Checkpoint Violation: {node_input} Your request has been blocked for safety."
    yield Event(content=types.Content(role='model', parts=[types.Part.from_text(text=message)]))
    yield Event(output=message)

# --- 5. Define Workflow Nodes (Function Nodes) ---

@node(rerun_on_resume=True)
async def run_orchestrator(ctx: Context, node_input: Any) -> Event:
    """Executes the orchestrator agent and stores the results."""
    # Determine the query based on input type (first turn vs. loop revision feedback)
    original_input = ctx.state.get("raw_input", "")
    
    if isinstance(node_input, str) and original_input:
        # Revision round
        user_query = (
            f"Original user request: {original_input}\n"
            f"Previous output: {ctx.state.get('latest_output', '')}\n"
            f"User feedback for revision: {node_input}\n"
            "Please revise the output based on this feedback."
        )
    else:
        # Initial round
        if hasattr(node_input, "parts") and node_input.parts:
            user_query = node_input.parts[0].text
        elif isinstance(node_input, str):
            user_query = node_input
        else:
            user_query = str(node_input)
            
        original_input = user_query

    # Run the orchestrator agent using dynamic node execution
    agent_output = await ctx.run_node(orchestrator_agent, node_input=user_query)
    
    # Store intermediate state
    return Event(
        output=agent_output,
        state={
            "raw_input": original_input,
            "latest_output": str(agent_output)
        }
    )

@node
async def human_review(ctx: Context, node_input: Any) -> AsyncGenerator[Any, None]:
    """Waits for user feedback/approval on the generated plan or summary."""
    latest_output = ctx.state.get("latest_output", "")
    
    # If no user input has been received for review yet, yield RequestInput to pause
    if not ctx.resume_inputs:
        yield RequestInput(
            override_id="approve_plan",  # using override_id or standard interrupt_id
            interrupt_id="approve_plan",
            message=(
                f"--- DRAFT RESULT ---\n\n{latest_output}\n\n"
                "--------------------\n"
                "Do you approve this draft? Reply 'yes' to finalize, or tell me what changes to make."
            )
        )
        return

    # User response is available, process it
    user_response = ctx.resume_inputs.get("approve_plan", "")
    
    if "yes" in str(user_response).lower():
        yield Event(
            output=latest_output,
            route="approved"
        )
    else:
        # Append to feedback history and trigger revision loop
        history = ctx.state.get("feedback_history", [])
        history.append(str(user_response))
        yield Event(
            output=str(user_response),
            route="revise",
            state={"feedback_history": history}
        )

@node
def final_output(node_input: str):
    """Outputs the finalized result for presentation."""
    # Emit Content for the UI display, and Output for the framework
    yield Event(content=types.Content(role='model', parts=[types.Part.from_text(text=f"### Final Result\n\n{node_input}")]))
    yield Event(output=node_input)

# --- 6. Define Workflow Graph and Application ---

root_agent = Workflow(
    name="study_companion_workflow",
    state_schema=StudyState,
    edges=[
        (START, security_checkpoint),
        (security_checkpoint, {'safe': run_orchestrator, 'security_violation': security_violation_handler}),
        (run_orchestrator, human_review),
        (human_review, {'revise': run_orchestrator, 'approved': final_output}),
    ]
)

app = App(
    root_agent=root_agent,
    name="app",
)
