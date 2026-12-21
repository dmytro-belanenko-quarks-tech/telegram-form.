import os
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import List

import httpx
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).resolve().parent
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
MAX_MESSAGE_LENGTH = int(os.getenv("MAX_MESSAGE_LENGTH", "4000"))
MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_FILES = 5
ALLOWED_IMAGES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_VIDEOS = {"video/mp4", "video/quicktime", "video/webm"}

app = FastAPI(title="Anonymous Telegram Form")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

requests_by_ip = defaultdict(deque)
WINDOW_SECONDS = 60
MAX_REQUESTS_PER_WINDOW = 5

@app.get("/")
async def home():
    return FileResponse(BASE_DIR / "static" / "index.html")

@app.post("/api/submit")
async def submit(
    request: Request,
    message: str = Form(default=""),
    website: str = Form(default=""),
    files: List[UploadFile] = File(default=[]),
):
    if website.strip():
        return {"ok": True}

    message = message.strip()
    if len(message) > MAX_MESSAGE_LENGTH:
        raise HTTPException(status_code=400, detail=f"Максимум {MAX_MESSAGE_LENGTH} символів.")
    if not message and not files:
        raise HTTPException(status_code=400, detail="Додайте текст або медіафайл.")
    if len(files) > MAX_FILES:
        raise HTTPException(status_code=400, detail=f"Можна додати не більше {MAX_FILES} файлів.")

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

    media = []
    opened_files = []
    try:
        for upload in files:
            if not upload.filename:
                continue
            content_type = (upload.content_type or "").lower()
            if content_type not in ALLOWED_IMAGES | ALLOWED_VIDEOS:
                raise HTTPException(status_code=400, detail=f"Непідтримуваний тип файлу: {upload.filename}")
            content = await upload.read(MAX_FILE_SIZE + 1)
            if len(content) > MAX_FILE_SIZE:
                raise HTTPException(status_code=400, detail=f"Файл {upload.filename} перевищує 10 МБ.")
            if not content:
                continue
            if content_type in ALLOWED_VIDEOS and len(files) > 1:
                # Telegram media groups support video, but mixing types is supported
                # only for photo/video. Keep one album per Telegram media group.
                pass
            opened_files.append((upload.filename, content, content_type))

        async with httpx.AsyncClient(timeout=60) as client:
            if len(opened_files) == 1:
                filename, content, content_type = opened_files[0]
                is_video = content_type in ALLOWED_VIDEOS
                method = "sendVideo" if is_video else "sendPhoto"
                field = "video" if is_video else "photo"
                payload = {"chat_id": CHAT_ID}
                if message:
                    payload["caption"] = message[:1024]
                response = await client.post(
                    f"https://api.telegram.org/bot{BOT_TOKEN}/{method}",
                    data=payload,
                    files={field: (filename, content, content_type)}
                )
                result = response.json()
                if response.status_code != 200 or not result.get("ok"):
                    raise HTTPException(status_code=502, detail="Telegram не прийняв файл. Перевірте тип і розмір.")
            elif len(opened_files) > 1:
                import json
                media_payload = []
                multipart = {}
                for i, (filename, content, content_type) in enumerate(opened_files):
                    attach_name = f"file{i}"
                    kind = "video" if content_type in ALLOWED_VIDEOS else "photo"
                    item = {"type": kind, "media": f"attach://{attach_name}"}
                    if i == 0 and message:
                        item["caption"] = message[:1024]
                    media_payload.append(item)
                    multipart[attach_name] = (filename, content, content_type)
                response = await client.post(
                    f"https://api.telegram.org/bot{BOT_TOKEN}/sendMediaGroup",
                    data={"chat_id": CHAT_ID, "media": json.dumps(media_payload)},
                    files=multipart
                )
                result = response.json()
                if response.status_code != 200 or not result.get("ok"):
                    raise HTTPException(status_code=502, detail="Telegram не прийняв медіафайли. Перевірте типи та розміри.")
            elif message:
                response = await client.post(
                    f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
                    json={"chat_id": CHAT_ID, "text": message, "disable_web_page_preview": True}
                )
                result = response.json()
                if response.status_code != 200 or not result.get("ok"):
                    raise HTTPException(status_code=502, detail="Telegram не прийняв повідомлення.")
    except httpx.RequestError:
        raise HTTPException(status_code=502, detail="Не вдалося зв'язатися з Telegram.")
    finally:
        for upload in files:
            await upload.close()

    return {"ok": True, "message": "Повідомлення опубліковано."}
