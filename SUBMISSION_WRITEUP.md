# 🚀 Study Companion — Submission Write-Up

## Problem Statement
Students and researchers face immense information overload and scheduling struggles. Keeping track of syllabi, mapping out milestones, summarizing text, and creating revision resources (like flashcards) is time-consuming. There is a strong need for an academic concierge that handles these logistics automatically, safely (scrubbing personal info and preventing cheating), and collaboratively (incorporating human feedback).

## Solution Architecture
The workflow follows a secure loop with human review:

```mermaid
graph TD
    START[Start Query] --> SC[Security Checkpoint]
    
    SC -->|Safe| RO[Orchestrator Node]
    SC -->|Cheating/Injection| SVH[Security Violation Handler]
    
    RO -->|Delegates via AgentTool| Planner[Study Planner Agent]
    RO -->|Delegates via AgentTool| Summarizer[Content Summarizer Agent]
    
    Planner -->|Use Tool| CalcHours[MCP: calculate_study_hours]
    Planner -->|Use Tool| SearchWeb1[MCP: search_web_resources]
    
    Summarizer -->|Use Tool| FormatFlash[MCP: format_markdown_flashcards]
    Summarizer -->|Use Tool| SearchWeb2[MCP: search_web_resources]
    
    RO --> HR[Human Review Node]
    
    HR -->|'yes' / Approved| FO[Final Output]
    HR -->|'no' / Revise| RO
```

## Concepts Used & File References

* **ADK Workflow**: Configured in [app/agent.py](file:///c:/Users/siddesh/OneDrive/文件/adk%20workspace/study-companion/app/agent.py#L240-L251) using graph edges, conditional routes (`safe`, `security_violation`, `approved`, `revise`), and state synchronization (`StudyState`).
* **LlmAgent**: Used to define specialist sub-agents (`study_planner`, `content_summarizer`) and the core `orchestrator` in [app/agent.py](file:///c:/Users/siddesh/OneDrive/文件/adk%20workspace/study-companion/app/agent.py#L36-L79).
* **AgentTool**: Used in [app/agent.py](file:///c:/Users/siddesh/OneDrive/文件/adk%20workspace/study-companion/app/agent.py#L74-L77) to delegate tasks from the orchestrator agent directly to specialists without exposing them directly.
* **MCP Server**: Implemented in [app/mcp_server.py](file:///c:/Users/siddesh/OneDrive/文件/adk%20workspace/study-companion/app/mcp_server.py) using the FastMCP framework, exposing three tools (`search_web_resources`, `calculate_study_hours`, and `format_markdown_flashcards`).
* **Security Checkpoint**: Implemented in [app/agent.py](file:///c:/Users/siddesh/OneDrive/文件/adk%20workspace/study-companion/app/agent.py#L90-L157) using regex scrubbing, keyword checkers, and structured audit logs.
* **Agents CLI**: Project scaffolded and run using `agents-cli scaffold create` and tested using the `agents-cli playground` command.

## Security Design
The security checkpoint sits at the front of the pipeline to filter user inputs:
1. **PII Scrubbing**: Regex filters automatically redacts emails and phone numbers to ensure student privacy.
2. **Prompt Injection Prevention**: Detects strings targeting the system prompt structure (e.g. `ignore previous instructions`).
3. **Academic Integrity Protection**: Detects cheating-related requests (e.g. `leak test questions`, `cheat on exam`) to ensure ethical use.
4. **Structured Audit Log**: Prints a structured JSON audit payload containing classification tags and severity ratings (`INFO`, `WARNING`, `CRITICAL`) for every query.

## MCP Server Design
The local Model Context Protocol (MCP) server runs via stdio transport and exposes:
1. **`calculate_study_hours`**: Parses start/end dates and difficulty levels to output total, daily, and weekly hours.
2. **`search_web_resources`**: Curates study links, video resources, and textbook suggestions for targeted subjects.
3. **`format_markdown_flashcards`**: Formats a raw JSON array of Q&As into interactive, spoiler-styled markdown active recall blocks (`|| hidden answer ||`).

## HITL (Human-in-the-Loop) Flow
The human review node (`human_review` in [app/agent.py](file:///c:/Users/siddesh/OneDrive/文件/adk%20workspace/study-companion/app/agent.py#L198-L231)) uses the `RequestInput` class to pause execution and show a verification draft.
* **Why**: Study schedules and summaries need customization. Before final output rendering, the user has full veto and feedback power.
* **Looping**: If the user replies `yes`, the workflow proceeds to `final_output`. If the user submits feedback, the state updates and loops back to `run_orchestrator` to regenerate the output.

## Demo Walkthrough
1. **Calculus Study Plan**: User inputs a request for a Calculus schedule. The system calculates weekly hours via the MCP server and presents a schedule. The user reviews and approves.
2. **Organic Chemistry Summaries**: User requests nucleophilic substitution summaries. The system calls the summarizer agent and the MCP card formatter tool, producing clean markdown cards.
3. **Blocked Cheating Request**: Requesting grades hacking triggers an instant violation block.

## Impact & Value Statement
The Study Companion saves hours of logistics for students and researchers. By handling syllabus breakdown, scheduling, and resource hunting securely, it allows learners to focus solely on understanding the material, while ensuring academic honesty rules are strictly enforced.
