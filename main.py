from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

import uuid
import time

app = FastAPI()

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://app-m9xwro.example.com",
        "https://exam.sanand.workers.dev",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Store request timestamps for each client
clients = {}

# -----------------------------
# Rate Limiter Middleware
# -----------------------------
@app.middleware("http")
async def rate_limit(request: Request, call_next):
    client_id = request.headers.get("X-Client-Id", "anonymous")

    now = time.time()
    window = 10
    limit = 8

    history = clients.get(client_id, [])

    # Keep only requests from the last 10 seconds
    history = [t for t in history if now - t < window]

    if len(history) >= limit:
        return JSONResponse(
            status_code=429,
            content={"detail": "Rate limit exceeded"},
        )

    history.append(now)
    clients[client_id] = history

    response = await call_next(request)
    return response


# -----------------------------
# Request Context Middleware
# -----------------------------
@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID")

    if not request_id:
        request_id = str(uuid.uuid4())

    request.state.request_id = request_id

    response = await call_next(request)

    # Echo request ID back in response header
    response.headers["X-Request-ID"] = request_id

    return response


# -----------------------------
# Ping Endpoint
# -----------------------------
@app.get("/ping")
async def ping(request: Request):
    return {
        "email": "24f1002603@ds.study.iitm.ac.in",
        "request_id": request.state.request_id,
    }