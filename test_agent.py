"""Runs offline: a scripted model stands in for the LLM."""
import fakeredis
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage
from agent import chat
from tools import make_tools


class FakeLLM(FakeMessagesListChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


def call(name, args):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": "1"}])


def test_cannot_read_another_customers_order():
    lookup = make_tools("cust-1", fakeredis.FakeRedis())[0]
    assert "not found" in lookup.invoke({"order_id": "ORD-102"})


def test_tool_loop_creates_ticket_and_saves_history():
    store = fakeredis.FakeRedis(decode_responses=True)
    llm = FakeLLM(responses=[call("create_ticket", {"reason": "refund"}), AIMessage("Ticket raised.")])
    assert chat(llm, store, "cust-1", "I want a refund") == "Ticket raised."
    assert store.llen("tickets") == 1
    assert store.llen("history:cust-1") == 2


def test_looping_agent_hands_off():
    store = fakeredis.FakeRedis(decode_responses=True)
    llm = FakeLLM(responses=[call("search_policy", {"topic": "refund"})])
    assert "human agent" in chat(llm, store, "cust-1", "help")
