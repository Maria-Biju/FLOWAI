import os
from typing import List
import requests
from dotenv import load_dotenv
# Load environment variables from .env file
load_dotenv()

PROVIDER = os.getenv("FLOWAI_LLM_PROVIDER", "rules").lower()

# -------- API keys from environment --------

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

# -------- Base URLs (per provider) --------
# DeepSeek: OpenAI-compatible chat completions API. [web:74]
DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"

# OpenAI: standard chat completions endpoint.
OPENAI_API_URL = "https://api.openai.com/v1/chat/completions"

# Gemini: REST generateContent endpoint. [web:83]
# You can switch between gemini-2.0-flash and gemini-pro here.
GEMINI_MODEL = "gemini-2.0-flash"
GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"



SYSTEM_PROMPT = (
    "You are an expert workflow planner. "
    "Given a user request in natural language, you must output a clear, numbered list of steps "
    "to automate that workflow. "
    "Each step should be concise and start with a verb. "
    "Do not explain yourself, only return the steps."
)

# -------- Rule-based fallback (always works) --------


def _plan_with_rules(prompt: str) -> str:
    prompt_lower = prompt.lower()
    lines = ["1. Understand the user request"]
    idx = 2

    if "email" in prompt_lower:
        lines.append(f"{idx}. Collect the necessary data/content for the email"); idx += 1
        lines.append(f"{idx}. Compose the email message"); idx += 1
        lines.append(f"{idx}. Send the email to the specified recipient"); idx += 1

    if "sheet" in prompt_lower or "excel" in prompt_lower:
        lines.append(f"{idx}. Connect to the spreadsheet"); idx += 1
        lines.append(f"{idx}. Read the relevant rows or cells"); idx += 1
        lines.append(f"{idx}. Process the data as required"); idx += 1

    if "every day" in prompt_lower or "daily" in prompt_lower:
        lines.append(f"{idx}. Set up a daily schedule/trigger for this workflow"); idx += 1

    if len(lines) == 1:
        lines.append(f"{idx}. Identify the tools and services needed"); idx += 1
        lines.append(f"{idx}. Break the task into small executable actions"); idx += 1
        lines.append(f"{idx}. Execute the actions in order and report status")

    return "\n".join(lines)


# -------- DeepSeek --------
# Uses DeepSeek chat completions API and "deepseek-chat" model. [web:74]


def _plan_with_deepseek(prompt: str) -> str:
    if not DEEPSEEK_API_KEY:
        return _plan_with_rules(prompt)

    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": "deepseek-chat",  # keep or adjust per DeepSeek docs. [web:74]
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }

    try:
        response = requests.post(DEEPSEEK_API_URL, headers=headers, json=payload, timeout=30)
        if response.status_code == 401:
            return (
                "1. Authentication with the DeepSeek API failed.\n"
                "2. Please check that DEEPSEEK_API_KEY and model/URL are correct.\n"
                "3. Using the rule-based planner as a fallback."
            )
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        return content
    except Exception as e:
        return (
            "1. An error occurred while calling the DeepSeek API.\n"
            f"2. Error details: {e}\n"
            "3. Using the rule-based planner as a fallback."
        )


# -------- OpenAI (optional, only if you add key) --------


def _plan_with_openai(prompt: str) -> str:
    if not OPENAI_API_KEY:
        return _plan_with_rules(prompt)

    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": "gpt-4o-mini",  # or any other allowed model for your key.
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }

    try:
        response = requests.post(OPENAI_API_URL, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        return content
    except Exception as e:
        return (
            "1. An error occurred while calling the OpenAI API.\n"
            f"2. Error details: {e}\n"
            "3. Using the rule-based planner as a fallback."
        )


# -------- Gemini (REST generateContent) --------
# Uses Gemini 2.0 Flash via REST: .../v1beta/models/gemini-2.0-flash:generateContent. [web:83]


def _plan_with_gemini(prompt: str) -> str:
    if not GEMINI_API_KEY:
        return _plan_with_rules(prompt)

    params = {"key": GEMINI_API_KEY}
    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": SYSTEM_PROMPT + "\n\nUser request:\n" + prompt
                    }
                ],
            }
        ]
    }

    try:
        response = requests.post(GEMINI_API_URL, params=params, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        # generateContent returns candidates[0].content.parts[0].text in the simple case. [web:83]
        content = data["candidates"][0]["content"]["parts"][0]["text"]
        return content
    except Exception as e:
        return (
            "1. An error occurred while calling the Gemini API.\n"
            f"2. Error details: {e}\n"
            "3. Using the rule-based planner as a fallback."
        )

def _plan_with_groq(prompt: str) -> str:
    if not GROQ_API_KEY:
        return _plan_with_rules(prompt)

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": "llama-3.3-70b-versatile",  # or another Groq model [web:143][web:144]
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }

    try:
        response = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        return content
    except Exception as e:
        return (
            "1. An error occurred while calling the Groq API.\n"
            f"2. Error details: {e}\n"
            "3. Using the rule-based planner as a fallback."
        )


# -------- Common parsing + public function --------


def _parse_steps(text: str) -> List[str]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    steps: List[str] = []

    for line in lines:
        cleaned = line

        for prefix in ["- ", "* "]:
            if cleaned.startswith(prefix):
                cleaned = cleaned[len(prefix):]

        if len(cleaned) > 2 and cleaned[0].isdigit() and cleaned[1] in [".", ")"]:
            cleaned = cleaned[2:].lstrip()

        if cleaned:
            steps.append(cleaned)

    if not steps:
        steps = [text.strip()]

    return steps


from typing import List

def plan_workflow(prompt: str) -> List[str]:
    """
    Main function used by app.py:
    - Chooses provider (rules / deepseek / openai / gemini / groq).
    - Gets a numbered workflow text.
    - Parses the text into a Python list of steps.
    """
    if PROVIDER == "deepseek":
        raw = _plan_with_deepseek(prompt)
    elif PROVIDER == "openai":
        raw = _plan_with_openai(prompt)
    elif PROVIDER == "gemini":
        raw = _plan_with_gemini(prompt)
    elif PROVIDER == "groq":
        raw = _plan_with_groq(prompt)
    else:
        raw = _plan_with_rules(prompt)

    steps = _parse_steps(raw)   # ← define steps here
    return steps                # ← then return it
