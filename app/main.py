# app/main.py
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.responses import HTMLResponse, PlainTextResponse, JSONResponse  # <-- PlainTextResponse
from app.routers import chat as chat_router
from app.routers import tts as tts_router
import pathlib
from app.routers import weather as weather_router

app = FastAPI(title="EN–TA Voice Assistant")

app.include_router(chat_router.router)
app.include_router(tts_router.router)
app.include_router(weather_router.router)

# Mount /static if present
STATIC_DIR = pathlib.Path(__file__).parents[1] / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Templates dir: app/templates
TEMPLATES_DIR = pathlib.Path(__file__).parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

@app.get("/healthz")
def healthz():
    return {"status": "ok"}

@app.get("/hello")
def hello():
    return {"msg": "hello"}

@app.get("/debug/routes")
def debug_routes():
    data = []
    for r in app.router.routes:
        methods = sorted(list(getattr(r, "methods", set())))
        data.append({"path": r.path, "methods": methods})
    return JSONResponse(data)

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    index_path = TEMPLATES_DIR / "index.html"
    if index_path.exists():
        return templates.TemplateResponse(
            "index.html",
            {"request": request, "app_name": "EN–TA Voice Assistant"},
        )
    # Fallback inline page so you always see something
    return HTMLResponse(
        """
        <!doctype html>
        <html><head><meta charset="utf-8">
        <title>EN–TA Voice Assistant</title></head>
        <body>
          <h1>It works 🎉</h1>
          <p>Template <code>app/templates/index.html</code> not found, serving fallback.</p>
          <p>Try <a href="/docs">/docs</a>, <a href="/hello">/hello</a>, or <a href="/debug/routes">/debug/routes</a>.</p>
        </body></html>
        """.strip()
    )

# API routes
from app.routers import chat as chat_router
app.include_router(chat_router.router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8001, reload=True)
