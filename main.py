import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI, Header, Request
from fastapi.responses import JSONResponse
from news_data import generate_news
import database

app = FastAPI(title="News API Gateway", version="1.0.0")
database.init_db()

REQUEST_LIMIT = int(os.getenv("REQUEST_LIMIT", "5"))
WINDOW_SECONDS = int(os.getenv("WINDOW_SECONDS", "60"))

def hash_key(api_key):
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()

def error(status, message, username=None):
    database.log_request(username, "/news", status, message)
    return JSONResponse(status_code=status, content={"error": message})

@app.get("/health")
def health():
    return {"status": "ok", "service": "News API Gateway"}

@app.post("/news")
async def get_news(request: Request, x_api_key: str = Header(default="")):
    if not x_api_key:
        return error(401, "Missing API key")

    user = database.get_user_by_hash(hash_key(x_api_key))
    if not user:
        return error(401, "Invalid API key")

    username = user["username"]

    # Rolling window: counts requests made in the last WINDOW_SECONDS seconds.
    now = datetime.now(timezone.utc)
    bucket_start = now - timedelta(seconds=WINDOW_SECONDS)
    bucket_start_text = bucket_start.strftime("%Y-%m-%d %H:%M:%S")

    used = database.count_recent_requests(username, bucket_start_text)
    if used >= REQUEST_LIMIT:
        return error(429, f"Request limit exceeded. Maximum {REQUEST_LIMIT} requests per 60-second window.", username)

    try:
        payload = await request.json()
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError):
        return error(400, "Request body must contain valid JSON.", username)

    if not isinstance(payload, dict):
        return error(400, "JSON body must be an object.", username)

    category = payload.get("category")
    allowed = ["Technology", "Business", "Science", "Sports", "World", "All"]
    if not isinstance(category, str) or category not in allowed:
        return error(400, "Required field 'category' must be one of: " + ", ".join(allowed), username)

    article = generate_news(category)
    database.log_request(username, "/news", 200, "News item generated")
    return {"status": "success", "requested_category": category, "article": article,
            "rate_limit": {"limit": REQUEST_LIMIT, "window_seconds": WINDOW_SECONDS,
                           "requests_used_in_current_minute": used + 1}}

@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"error": "Internal server error"})
