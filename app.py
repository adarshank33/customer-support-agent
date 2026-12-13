import logging
import os
import time

import jwt
import openai
import redis
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field, field_validator
from agent import chat
from auth import decode_customer_token

load_dotenv()
required = ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL", "REDIS_URL", "JWT_SECRET")
missing = [name for name in required if not os.environ.get(name)]
if missing:
    raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")
if any(os.environ[name].startswith("replace_with_") for name in ("LLM_API_KEY", "LLM_MODEL")):
    raise RuntimeError("Replace the example LLM_API_KEY and LLM_MODEL in .env")
if len(os.environ["JWT_SECRET"]) < 32:
    raise RuntimeError("JWT_SECRET must be at least 32 characters")
if os.environ["JWT_SECRET"].startswith("replace_with_"):
    raise RuntimeError("Replace the example JWT_SECRET in .env with a random secret")

app = FastAPI(title="Support Agent")
logger = logging.getLogger(__name__)
store = redis.from_url(os.environ["REDIS_URL"], decode_responses=True, socket_connect_timeout=3,
                       socket_timeout=5)
llm = ChatOpenAI(model=os.environ["LLM_MODEL"], api_key=os.environ["LLM_API_KEY"],
                 base_url=os.environ["LLM_BASE_URL"], temperature=0, timeout=30, max_retries=2)
bearer = HTTPBearer(auto_error=False)
RATE_LIMIT = 30
RATE_WINDOW_SECONDS = 60


def current_customer(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(401, "Bearer token required", headers={"WWW-Authenticate": "Bearer"})
    try:
        return decode_customer_token(credentials.credentials, os.environ["JWT_SECRET"])
    except jwt.InvalidTokenError as error:
        raise HTTPException(401, "Invalid token", headers={"WWW-Authenticate": "Bearer"}) from error


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("message must not be blank")
        return value


@app.get("/health/live")
def liveness():
    return {"status": "ok"}


@app.get("/health/ready")
def readiness():
    try:
        store.ping()
    except redis.RedisError as error:
        raise HTTPException(503, "Redis is unavailable") from error
    return {"status": "ready"}


def enforce_rate_limit(customer_id: str) -> None:
    window = int(time.time() // RATE_WINDOW_SECONDS)
    key = f"rate:{customer_id}:{window}"
    count = store.incr(key)
    if count == 1:
        store.expire(key, RATE_WINDOW_SECONDS * 2)
    if count > RATE_LIMIT:
        raise HTTPException(429, "Rate limit exceeded; retry shortly")


@app.post("/chat")
def chat_endpoint(body: ChatRequest, customer_id: str = Depends(current_customer)):
    try:
        enforce_rate_limit(customer_id)
        return {"reply": chat(llm, store, customer_id, body.message)}
    except redis.RedisError as error:
        logger.exception("Redis request failed during chat")
        raise HTTPException(503, "Chat storage is temporarily unavailable") from error
    except (openai.APIError, TimeoutError, ConnectionError) as error:
        logger.exception("LLM request failed during chat")
        raise HTTPException(503, "Language model is temporarily unavailable") from error
