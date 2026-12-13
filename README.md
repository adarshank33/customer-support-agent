# Customer Support Agent
LangGraph tool-calling agent: looks up orders, answers policy questions, hands off to humans.

    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env        # add your API key
    docker compose up -d
    uvicorn app:app --reload

    TOKEN=$(python make_token.py cust-1)
    curl -X POST localhost:8000/chat -H "Authorization: Bearer $TOKEN" \
      -H "Content-Type: application/json" -d '{"message":"Where is ORD-101?"}'

Tests (no API key needed): `pytest -q`

Flow: JWT -> customer_id -> LangGraph (model <-> tools) -> reply. Redis keeps 10 messages for 1 hour, plus tickets.

Limits: orders and policies are sample data; policy search is keyword matching, not RAG.
