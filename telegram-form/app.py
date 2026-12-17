import os
import time
from collections import defaultdict, deque
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
MAX_MESSAGE_LENGTH = int(os.getenv("MAX_MESSAGE_LENGTH", "4000"))

app = FastAPI(title="Anonymous Telegram Form")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

requests_by_ip = defaultdict(deque)
WINDOW_SECONDS = 60
MAX_REQUESTS_PER_WINDOW = 5

class Submission(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    website: str = ""

@app.get("/")
async def home():
    return FileResponse(BASE_DIR / "static" / "index.html")

@app.post("/api/submit")
async def submit(data: Submission, request: Request):
    if data.website.strip():
        return {"ok": True}

    message = data.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Введіть повідомлення.")
    if len(message) > MAX_MESSAGE_LENGTH:
        raise HTTPException(status_code=400, detail=f"Максимум {MAX_MESSAGE_LENGTH} символів.")

    ip = request.client.host if request.client else "unknown"
    now = time.time()
    bucket = requests_by_ip[ip]
    while bucket and now - bucket[0] > WINDOW_SECONDS:
        bucket.popleft()
    if len(bucket) >= MAX_REQUESTS_PER_WINDOW:
        raise HTTPException(status_code=429, detail="Забагато повідомлень. Спробуйте пізніше.")
    bucket.append(now)

    if not BOT_TOKEN or not CHAT_ID:
        raise HTTPException(status_code=503, detail="Telegram ще не налаштований адміністратором.")

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(url, json={
                "chat_id": CHAT_ID,
                "text": message,
                "disable_web_page_preview": True
            })
            result = response.json()
        if response.status_code != 200 or not result.get("ok"):
            raise HTTPException(status_code=502, detail="Telegram не прийняв повідомлення.")
    except httpx.RequestError:
        raise HTTPException(status_code=502, detail="Не вдалося зв'язатися з Telegram.")

    return {"ok": True, "message": "Повідомлення опубліковано."}
