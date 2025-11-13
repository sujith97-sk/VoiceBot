from collections import defaultdict
from typing import Dict, List


# very simple in-memory conversation store keyed by session_id
# NOT for production use


_conversations: Dict[str, List[dict]] = defaultdict(list)


SYSTEM_PRIMER = (
"You are a concise, helpful bilingual assistant for English and Tamil. "
"Detect the user's language from the last message. Respond in that language. "
"Keep answers short unless asked. Use markdown for structure."
)


def get_history(session_id: str) -> List[dict]:
    history = _conversations[session_id]
    if not history:
        history.append({"role": "system", "content": SYSTEM_PRIMER})
    return history


def append_message(session_id: str, role: str, content: str) -> None:
    _conversations[session_id].append({"role": role, "content": content})


def clear_history(session_id: str) -> None:
    _conversations.pop(session_id, None)