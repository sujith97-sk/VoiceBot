from app.utils.language import detect_lang

def test_detect_lang_tamil():
    text = "வணக்கம் எப்படி இருக்கிறீர்கள்?"
    assert detect_lang(text) == "ta"

def test_detect_lang_english():
    text = "Hello, how are you?"
    assert detect_lang(text) == "en"

def test_mixed_text_prefers_tamil():
    text = "Hello வணக்கம்"
    assert detect_lang(text) == "ta"

def test_ascii_heavy_prefers_english():
    text = "today weather in chennai ennada"
    assert detect_lang(text) == "en"
