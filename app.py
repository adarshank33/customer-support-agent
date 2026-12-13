import os
import jwt
import redis
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field
from agent import chat

load_dotenv()
app = FastAPI(title="Support Agent")
store = redis.from_url(os.environ["REDIS_URL"], decode_responses=True)
llm = ChatOpenAI(model=os.environ["LLM_MODEL"], api_key=os.environ["LLM_API_KEY"],
                 base_url=os.environ["LLM_BASE_URL"], temperature=0, timeout=30)


def current_customer(authorization: str = Header("")) -> str:
    try:
        token = authorization.removeprefix("Bearer ")
        return jwt.decode(token, os.environ["JWT_SECRET"], algorithms=["HS256"])["sub"]
    except (jwt.InvalidTokenError, KeyError):
        raise HTTPException(401, "Invalid token")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


@app.post("/chat")
def chat_endpoint(body: ChatRequest, customer_id: str = Depends(current_customer)):
    return {"reply": chat(llm, store, customer_id, body.message)}
