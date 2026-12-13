# Customer Support Agent

A small LangGraph tool-calling support agent. It looks up a customer's orders, answers policy questions, and creates a ticket when a human needs to take over.

## Run locally

Requirements: Python 3.10+ and Docker.

    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    docker compose up -d

For live chat, copy `.env.example` to `.env` and set `LLM_API_KEY` for your OpenAI-compatible provider. Then start the API:

    uvicorn app:app --reload

Create a demo customer token and send a message:

    TOKEN=$(python make_token.py cust-1)
    curl -X POST localhost:8000/chat -H "Authorization: Bearer $TOKEN" \
      -H "Content-Type: application/json" -d '{"message":"Where is ORD-101?"}'

Run the offline tests without an API key or Redis:

    pytest -q

## How it works

The API validates a JWT and takes the customer ID from its signed claims. LangGraph lets the model choose among order lookup, policy search, and ticket creation tools. The server binds the authenticated customer ID to those tools, so the model cannot request another customer's order. Redis stores recent chat history and tickets.

## Current scope

Orders and policies are sample data. Policy search uses keyword matching, not embeddings or RAG. The token generator is for local demonstration only.
