# app/services/slm.py
import re
from typing import Optional, Dict

# Patterns (simple but effective for common phrasing)
WEATHER_KEYWORDS = re.compile(r'\b(weather|temperature|forecast|rain|sunny|wind|windy|climate)\b', re.IGNORECASE)
IN_LOCATION = re.compile(r'\b(?:in|at|for)\s+([A-Za-z\u00C0-\u02AF\s\-]+)', re.IGNORECASE)
CITY_ONLY = re.compile(r'([A-Za-z\u00C0-\u02AF\s\-]+)\s+weather\b', re.IGNORECASE)

DATE_TODAY = re.compile(r'\b(today|now)\b', re.IGNORECASE)
DATE_TOMORROW = re.compile(r'\b(tomorrow|tmr)\b', re.IGNORECASE)


def extract_location(text: str) -> Optional[str]:
    if not text:
        return None
    m = IN_LOCATION.search(text)
    if m:
        return m.group(1).strip()
    m2 = CITY_ONLY.search(text)
    if m2:
        return m2.group(1).strip()
    return None


def extract_date(text: str) -> str:
    # return 'today' or 'tomorrow' (default today)
    if DATE_TOMORROW.search(text):
        return 'tomorrow'
    return 'today'


def detect_intent(text: str) -> Dict:
    """Return a dict with keys: intent (str), confidence (float), entities (dict)"""
    intent = 'unknown'
    confidence = 0.0
    entities = {}

    if WEATHER_KEYWORDS.search(text):
        intent = 'WEATHER_QUERY'
        confidence = 0.9
        loc = extract_location(text)
        if loc:
            entities['location'] = loc
        entities['date'] = extract_date(text)
        return {'intent': intent, 'confidence': confidence, 'entities': entities}

    # also heuristically detect strings like "chennai weather" even without keyword
    if CITY_ONLY.search(text) and 'weather' in text.lower():
        intent = 'WEATHER_QUERY'
        confidence = 0.7
        entities['location'] = CITY_ONLY.search(text).group(1).strip()
        entities['date'] = extract_date(text)
        return {'intent': intent, 'confidence': confidence, 'entities': entities}

    return {'intent': intent, 'confidence': 0.0, 'entities': {}}
