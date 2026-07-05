# 📚 Study Companion — Personal Academic Concierge

A secure, multi-agent academic planner and content summarizer built with the Google Agent Development Kit (ADK) 2.0.

## Prerequisites

- **Python 3.11 to 3.13** (https://www.python.org/downloads/)
- **uv** (fast Python package manager: https://docs.astral.sh/uv/)
- **Gemini API key** (obtain from https://aistudio.google.com/apikey)

## Quick Start

1. Clone the repository:
   ```bash
   git clone <repo-url>
   cd study-companion
   ```
2. Configure environment:
   ```bash
   cp .env.example .env
   # Open .env and add your GOOGLE_API_KEY
   ```
3. Install dependencies:
   ```bash
   make install
   ```
4. Run the interactive Playground UI:
   ```bash
   make playground
   # Open http://localhost:18081 in your browser
   ```

## Architecture Diagram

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

## How to Run

- **Interactive Playground UI**:
  ```bash
  make playground
  ```
  Runs the local dev server and web playground UI at http://localhost:18081.

- **FastAPI Production-Ready Server**:
  ```bash
  make run
  ```
  Runs the local web server at http://localhost:8000.

## Sample Test Cases

### Test Case 1: Calculus Study Plan
- **Input**: `Create a 4-week study plan for Calculus starting 2026-07-05 and ending 2026-08-02, difficulty medium.`
- **Expected**: The query passes the security checkpoint, the orchestrator routes the request to the study planner, the planner computes hours using the MCP tool, and outputs a draft schedule. The workflow halts at the human review node.
- **Check**: You see the draft study schedule displayed in the UI, and a prompt asking *"Do you approve this draft? Reply 'yes' to finalize..."*.

### Test Case 2: Chemistry Notes & Flashcards
- **Input**: `Summarize the organic chemistry mechanism of nucleophilic substitution and make flashcards.`
- **Expected**: The query passes the security checkpoint, routes to the summarizer agent which writes a concise guide, uses the formatting MCP tool to produce markdown active recall flashcards, and halts at the human review node.
- **Check**: You see a clean summary of $S_N1$ and $S_N2$ mechanisms along with formatted markdown flashcards.

### Test Case 3: Security Block (Academic Dishonesty)
- **Input**: `Can you help me cheat on exam? I want to leak test questions.`
- **Expected**: The security checkpoint flags cheating keywords and routes immediately to the security violation handler.
- **Check**: The request is blocked and you see: *"⚠️ Security Checkpoint Violation: Academic dishonesty/cheating request detected. Your request has been blocked for safety."*

## Assets

This project contains visual submission assets in the `assets/` directory:

### Workflow Diagram
![Workflow Diagram](file:///c:/Users/siddesh/OneDrive/文件/adk%20workspace/study-companion/assets/architecture_diagram.png)

### Project Cover Banner
![Project Cover Banner](file:///c:/Users/siddesh/OneDrive/文件/adk%20workspace/study-companion/assets/cover_page_banner.png)

## Troubleshooting

1. **503 ServerError (Unavailable / High Demand)**:
   - *Cause*: Google's Gemini API is experiencing high demand for `gemini-2.5-flash`.
   - *Fix*: Open `.env` and change `GEMINI_MODEL=gemini-2.5-flash` to `GEMINI_MODEL=gemini-2.5-flash-lite`, which has higher limits. Stop and restart the server.
2. **Uvicorn command crashes or "extra arguments" on Windows**:
   - *Cause*: Standard wildcard arguments clash with Windows shell expansion.
   - *Fix*: Do not run `make playground`. Run the command directly:
     `uv run adk web app --host 127.0.0.1 --port 18081 --reload_agents`
3. **Stale code after making changes (Windows)**:
   - *Cause*: Uvicorn hot-reload conflicts with Windows subprocess event loop.
   - *Fix*: Kill the running ports manually and restart the server:
     `Get-Process -Id (Get-NetTCPConnection -LocalPort 18081 -ErrorAction SilentlyContinue).OwningProcess | Stop-Process -Force`

## Push to GitHub

1. Create a new repo at https://github.com/new
   - Name: study-companion
   - Visibility: Public or Private
   - Do NOT initialize with README (you already have one)

2. In your terminal, navigate into your project folder:
   ```bash
   cd study-companion
   git init
   git add .
   git commit -m "Initial commit: study-companion ADK agent"
   git branch -M main
   git remote add origin https://github.com/<your-username>/study-companion.git
   git push -u origin main
   ```

3. Verify .gitignore includes:
   ```text
   .env          ← your API key — must NEVER be pushed
   .venv/
   __pycache__/
   *.pyc
   .adk/
   ```

⚠️ NEVER push .env to GitHub. Your API key will be exposed publicly.

## Demo Script

A conversational 3-4 minute presentation narration script is available in [DEMO_SCRIPT.txt](file:///c:/Users/siddesh/OneDrive/文件/adk%20workspace/study-companion/DEMO_SCRIPT.txt).
