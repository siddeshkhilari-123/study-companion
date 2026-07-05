import datetime
import json
from mcp.server.fastmcp import FastMCP

# Create the FastMCP server instance
mcp = FastMCP("Study Companion Tools")

@mcp.tool()
def search_web_resources(topic: str) -> str:
    """Search for academic articles, video links, or books on a given topic.
    
    Args:
        topic: The academic topic to search resources for.
    """
    # Simulated database of academic resources
    resources = {
        "calculus": [
            "[Book] Thomas' Calculus (14th Edition) - Great for fundamental limits and derivatives.",
            "[Video] Essence of Calculus by 3Blue1Brown - Highly intuitive visualization of calculus concepts.",
            "[Web] Khan Academy Calculus AB/BC - Good practice problems."
        ],
        "organic chemistry": [
            "[Book] Organic Chemistry by David Klein - Standard reference for reaction mechanisms.",
            "[Video] Organic Chemistry Tutor (YouTube) - Step-by-step reaction walkthroughs.",
            "[Web] Master Organic Chemistry - Helpful cheatsheets for synthesis reactions."
        ],
        "machine learning": [
            "[Book] Pattern Recognition and Machine Learning by Christopher Bishop - Deep theoretical foundations.",
            "[Video] Machine Learning Specialization by Andrew Ng (Coursera) - Excellent introduction.",
            "[Web] Scikit-Learn Documentation - Practical API and implementation guides."
        ]
    }
    
    clean_topic = topic.lower()
    for key, value in resources.items():
        if key in clean_topic:
            return f"Suggested resources for '{topic}':\n" + "\n".join(value)
            
    # Generic fallback resources
    return (
        f"Suggested resources for '{topic}':\n"
        f"1. [Web] Google Scholar search for recent review papers on '{topic}'.\n"
        f"2. [Web] Wikipedia overview of '{topic}' for introductory concepts.\n"
        f"3. [Web] Coursera / edX introductory lectures on '{topic}'."
    )

@mcp.tool()
def calculate_study_hours(start_date: str, end_date: str, difficulty: str) -> str:
    """Calculates study hour metrics based on start and end dates and difficulty.
    
    Args:
        start_date: Start date of study in YYYY-MM-DD format.
        end_date: End date of study/exam in YYYY-MM-DD format.
        difficulty: Complexity of the topic ('easy', 'medium', or 'hard').
    """
    try:
        start = datetime.datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.datetime.strptime(end_date, "%Y-%m-%d")
    except ValueError:
        return "Error: Dates must be in YYYY-MM-DD format."
        
    days = (end - start).days
    if days <= 0:
        return "Error: End date must be after the start date."
        
    # Standard recommended hours based on difficulty
    hours_multiplier = {"easy": 1.5, "medium": 3.0, "hard": 5.0}
    mult = hours_multiplier.get(difficulty.lower(), 3.0)
    
    total_hours_needed = mult * 10  # assume base unit of 10 modules
    daily_hours = total_hours_needed / days
    weekly_hours = daily_hours * 7
    
    return json.dumps({
        "total_days": days,
        "recommended_total_hours": round(total_hours_needed, 1),
        "recommended_daily_hours": round(daily_hours, 2),
        "recommended_weekly_hours": round(weekly_hours, 2),
        "difficulty_tier": difficulty.upper()
    }, indent=2)

@mcp.tool()
def format_markdown_flashcards(topic: str, flashcards_json: str) -> str:
    """Formats a list of Q&A dictionaries into a beautiful markdown study block.
    
    Args:
        topic: The topic name.
        flashcards_json: A JSON string containing a list of objects with 'question' and 'answer' keys.
    """
    try:
        cards = json.loads(flashcards_json)
    except json.JSONDecodeError:
        return "Error: Invalid JSON format for flashcards."
        
    if not isinstance(cards, list):
        return "Error: Flashcards must be a JSON array of objects."
        
    md_output = [f"### 📇 Active Recall Flashcards: {topic.title()}"]
    for i, card in enumerate(cards, 1):
        q = card.get("question", "N/A")
        a = card.get("answer", "N/A")
        md_output.append(f"**Card {i}**\n* **Question:** {q}\n* **Answer:** || {a} ||\n")
        
    return "\n".join(md_output)

if __name__ == "__main__":
    mcp.run(transport="stdio")
