import os
from typing import List, Dict
import google.generativeai as genai
from app.config import settings


if not settings.GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY is not set. Put it in .env or the environment.")


# Configure Gemini client
genai.configure(api_key=settings.GEMINI_API_KEY)
model = genai.GenerativeModel(model_name=settings.GEMINI_MODEL)


# Convert our chat history format to Gemini content parts


def to_gemini_history(history: List[Dict[str, str]]):
    parts = []
    for msg in history:
        role = msg.get("role")
        content = msg.get("content", "")
        # Gemini roles: user/assistant/system (system allowed in prompt content)
        if role == "system":
            parts.append({"role": "user", "parts": [f"[SYSTEM]\n{content}"]})
        elif role == "user":
            parts.append({"role": "user", "parts": [content]})
        else:
            parts.append({"role": "model", "parts": [content]})
    return parts


async def generate_reply(history: List[Dict[str, str]], user_msg: str) -> str:
    full = history + [{"role": "user", "content": user_msg}]
    contents = to_gemini_history(full)
    resp = model.generate_content(contents)
    # handle safety blocks / empty
    text = (resp.text or "") if hasattr(resp, "text") else ""
    return text.strip() or "(No response)"