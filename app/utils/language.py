import re
from typing import Literal


LangCode = Literal["en", "ta"]


TA_PATTERN = re.compile(r"[\u0B80-\u0BFF]") # Tamil Unicode block


def detect_lang(text: str) -> LangCode:
    if text and TA_PATTERN.search(text):
        return "ta"
    # crude heuristic: if many non-ASCII letters, assume Tamil else English
    ascii_ratio = sum(1 for c in text if ord(c) < 128) / max(len(text), 1)
    return "en" if ascii_ratio > 0.7 else "ta"