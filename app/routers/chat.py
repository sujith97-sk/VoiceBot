from fastapi import APIRouter, HTTPException, Cookie
from pydantic import BaseModel
from typing import Optional
from app.utils.memory import get_history, append_message
from app.services.gemini import generate_reply
from app.utils.language import detect_lang
from app.services.slm import detect_intent
from app.routers import weather as weather_router
import uuid

router = APIRouter(prefix="/api", tags=["chat"])


class ChatIn(BaseModel):
    message: str
    lang: Optional[str] = None  # 'en' or 'ta' or None for auto


class ChatOut(BaseModel):
    reply: str
    lang: str
    session_id: str


@router.post("/chat", response_model=ChatOut)
async def chat(payload: ChatIn, session_id: Optional[str] = Cookie(default=None)):
    sid = session_id or str(uuid.uuid4())
    history = get_history(sid)

    user_message = (payload.message or "").strip()
    if not user_message:
        raise HTTPException(status_code=400, detail="Empty message")

    # 1) Run the small SLM (rule-based) intent detector first
    slm = detect_intent(user_message or "")
    intent = slm.get("intent")
    confidence = slm.get("confidence", 0.0)
    entities = slm.get("entities", {})

    # If SLM thinks it's a weather query, handle it as a fulfilment (fast, deterministic)
    if intent == "WEATHER_QUERY" and confidence > 0.6:
        loc = entities.get("location")
        date = entities.get("date", "today")

        # If no location extracted, ask clarification (and record to conversation)
        if not loc:
            clarif = {
                "en": "Which city would you like the weather for?",
                "ta": "நகைபெருக்கம்: எந்த நகரத்தின் வானிலை தேவை?"
            }
            # decide language for clarification: prefer payload.lang, else detect from user message
            clarify_lang = payload.lang or detect_lang(user_message)
            reply_text = clarif.get(clarify_lang, clarif["en"])
            append_message(sid, "user", user_message)
            append_message(sid, "assistant", reply_text)
            return ChatOut(reply=reply_text, lang=clarify_lang, session_id=sid)

        # Call weather_lookup synchronously (router function returns Pydantic model)
        try:
            # Build an object matching the WeatherIn dataclass structure
            # weather_router.weather_lookup expects a model instance of WeatherIn type,
            # but calling it directly with a simple object that has .location and .date works.
            class _Req:
                def __init__(self, location, date):
                    self.location = location
                    self.date = date

            req = _Req(location=loc, date=date)
            # Call the weather lookup handler directly
            wres = weather_router.weather_lookup(req)

            # wres is a Pydantic model (WeatherOut)
            summary = getattr(wres, "summary", str(wres))

            # record in history
            append_message(sid, "user", user_message)
            append_message(sid, "assistant", summary)

            # determine language of the reply (use payload.lang if provided)
            reply_lang = payload.lang or detect_lang(summary)
            return ChatOut(reply=summary, lang=reply_lang, session_id=sid)

        except HTTPException as e:
            # weather tool raised an HTTPException — bubble message to user
            err_msg = f"Sorry, I couldn't fetch the weather: {e.detail}"
            append_message(sid, "user", user_message)
            append_message(sid, "assistant", err_msg)
            return ChatOut(reply=err_msg, lang=payload.lang or "en", session_id=sid)
        except Exception as e:
            # generic fallback
            err_msg = f"Sorry, I couldn't fetch the weather: {e}"
            append_message(sid, "user", user_message)
            append_message(sid, "assistant", err_msg)
            return ChatOut(reply=err_msg, lang=payload.lang or "en", session_id=sid)

    # 2) Not handled by SLM — continue with LLM path
    append_message(sid, "user", user_message)
    try:
        reply = await generate_reply(history, user_message)
        append_message(sid, "assistant", reply)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    # If payload.lang provided, prefer it; else auto-detect from LLM reply text
    lang = payload.lang or detect_lang(reply)
    return ChatOut(reply=reply, lang=lang, session_id=sid)
