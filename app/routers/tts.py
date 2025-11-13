# app/routers/tts.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from fastapi.responses import StreamingResponse
from io import BytesIO
from gtts import gTTS
import hashlib
import re

router = APIRouter(prefix="/api", tags=["tts"])

class TTSIn(BaseModel):
    text: str
    lang: str  # 'ta' or 'en'

# very small in-memory cache to avoid repeated synthesis
_cache = {}

# strip code fences and markdown that can trip TTS
MD_FENCE = re.compile(r"```[\\s\\S]*?```", re.MULTILINE)

def _clean_text(t: str) -> str:
    t = MD_FENCE.sub("", t or "")
    t = t.replace("\r", " ").strip()
    return t[:2500]  # keep it reasonable for demo

@router.post("/tts", response_class=StreamingResponse)
async def tts(payload: TTSIn):
    text = _clean_text(payload.text)
    if not text:
        raise HTTPException(status_code=400, detail="Empty text")

    lang = "ta" if payload.lang == "ta" else "en"

    key = hashlib.sha256((lang + "::" + text).encode("utf-8")).hexdigest()
    if key in _cache:
        buf = BytesIO(_cache[key])
        return StreamingResponse(buf, media_type="audio/mpeg")

    try:
        mp3 = BytesIO()
        gTTS(text=text, lang=lang, slow=False).write_to_fp(mp3)
        mp3.seek(0)
        data = mp3.read()
        _cache[key] = data
        return StreamingResponse(BytesIO(data), media_type="audio/mpeg")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS generation failed: {e}")
