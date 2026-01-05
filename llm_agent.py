import os
from typing import List
import requests

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"  # adjust if docs use a different URL

SYSTEM_PROMPT = (
    "You are an expert workflow planner. "
    "Given a user request in natural language, you must output a clear, numbered list of steps "
    "to automate that workflow. "
    "Each step should be concise and start with a verb. "
    "Do not explain yourself, only return the steps."
)

def _call_deepseek(prompt: str) -> str:
    if not DEEPSEEK_API_KEY:
        # Fallback: simple rule-based if no key is set
        return (
            "1. Understand the user request\n"
            "2. Identify the tools and services needed\n"
            "3. Break the task into executable actions\n"
            "4. Execute the actions and report status"
        )

    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": "deepseek-chat",  
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }

    response = requests.post(DEEPSEEK_API_URL, headers=headers, json=payload)
    response.raise_for_status()
    data = response.json()

    # Adjust this if DeepSeek's JSON shape is slightly different
    content = data["choices"][0]["message"]["content"]
    return content

def _parse_steps(text: str) -> List[str]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    steps: List[str] = []

    for line in lines:
        # Remove leading numbering like "1. ", "2) ", "- "
        cleaned = line
        for prefix in ["- ", "* "]:
            if cleaned.startswith(prefix):
                cleaned = cleaned[len(prefix):]

        # Remove patterns like "1. ", "1) "
        if len(cleaned) > 2 and cleaned[0].isdigit() and cleaned[1] in [".", ")"]:
            cleaned = cleaned[2:].lstrip()

        if cleaned:
            steps.append(cleaned)

    # Fallback if parsing failed
    if not steps:
        steps = [text.strip()]

    return steps

def plan_workflow(prompt: str) -> List[str]:
    """
    Main function used by app.py:
    - Calls DeepSeek to get a numbered workflow.
    - Parses the text into a Python list of steps.
    """
    raw = _call_deepseek(prompt)
    steps = _parse_steps(raw)
    return steps
