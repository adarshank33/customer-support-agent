# Customer Support Agent

A small LangGraph tool-calling support agent. It looks up a customer's orders, answers policy questions, and creates a ticket when a human needs to take over.

## Run with Docker Compose

Requirements: Docker Compose for the service; Python 3.10+ for running tests locally.

Copy `.env.example` to `.env`. Set `LLM_API_KEY`, `LLM_BASE_URL`, and a tool-calling-capable `LLM_MODEL` for your provider. Replace `JWT_SECRET` with a random value of at least 32 characters. Generate a secret with `python -c "import secrets; print(secrets.token_urlsafe(32))"`. Keep `.env` private; it is excluded from Git and the Docker build.

    docker compose up --build -d
    docker compose ps

Create a one-hour demo token:

    TOKEN=$(docker compose exec -T api python make_token.py cust-1)
    curl -X POST http://localhost:8000/chat -H "Authorization: Bearer $TOKEN" \
      -H "Content-Type: application/json" -d '{"message":"Where is ORD-101?"}'

Health endpoints are `/health/live` and `/health/ready`. The API listens only on localhost by default.

Run the offline tests without a live API key or Redis service:

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    pytest -q

## How it works

The API validates a signed JWT and takes the customer ID from its claims. LangGraph lets the model choose among order lookup, policy search, and ticket creation tools. The server binds the authenticated customer ID to those tools, so the model cannot request another customer's order. Redis stores recent chat history and tickets. Requests are limited to 30 per customer per minute.

```mermaid
flowchart LR
    Client -->|JWT + message| API[FastAPI]
    API --> Redis[(Redis history and rate limit)]
    API --> Agent[LangGraph agent]
    Agent <--> LLM[Chat model]
    Agent --> Tools[Order, policy, ticket tools]
    Tools --> Redis
```

## Current scope

Orders and policies are sample data. Policy search uses keyword matching, not embeddings or RAG. The token generator is for local demonstration only. This Compose setup is a single-host deployment; production use also needs managed secrets, TLS, durable business data, monitoring, and an identity provider.
