import time
import uuid
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

app = FastAPI()

# -----------------------------
# CORS Middleware
# -----------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://app-m9xwro.example.com",
        "https://exam.sanand.workers.dev",  # Exam page origin for verification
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

    # Fetch the request_id created in the context middleware (or headers)
    # so we can include it even if we block the request here
    request_id = getattr(
        request.state,
        "request_id",
        request.headers.get("X-Request-ID", str(uuid.uuid4())),
    )

    if len(history) >= limit:
        # If rate-limited, we return early but STILL include the X-Request-ID header
        return JSONResponse(
            status_code=429,
            content={"detail": "Rate limit exceeded"},
            headers={"X-Request-ID": request_id},
        )

    history.append(now)
    clients[client_id] = history

    response = await call_next(request)

    # Also secure it on successful execution paths passing through here
    if "X-Request-ID" not in response.headers:
        response.headers["X-Request-ID"] = request_id

    return response


# -----------------------------
# Request Context Middleware
# -----------------------------
@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID")

    if not request_id:
        request_id = str(uuid.uuid4())

    # Save it to request state so the /ping endpoint can read it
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