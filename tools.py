"""Tools the LLM may call. customer_id is bound by the server, never chosen by the LLM."""
import json
import uuid
from langchain_core.tools import tool

ORDERS = {
    "ORD-101": {"customer": "cust-1", "status": "Shipped", "eta": "2 days", "total": 1499},
    "ORD-102": {"customer": "cust-2", "status": "Processing", "eta": "5 days", "total": 899},
}
POLICIES = {
    "refund": "Refunds are allowed within 7 days of delivery. A human agent approves them.",
    "shipping": "Standard shipping takes 3 to 5 business days.",
    "cancel": "Orders can be cancelled only while their status is Processing.",
}


def make_tools(customer_id: str, store):
    @tool
    def lookup_order(order_id: str) -> str:
        """Get status of the current customer's order, e.g. ORD-101."""
        order = ORDERS.get(order_id.upper())
        if not order or order["customer"] != customer_id:
            return "Order not found for this customer."
        return json.dumps(order)

    @tool
    def search_policy(topic: str) -> str:
        """Look up company policy. Topics: refund, shipping, cancel."""
        hits = [text for key, text in POLICIES.items() if key in topic.lower()]
        return " ".join(hits) or "No policy found."

    @tool
    def create_ticket(reason: str) -> str:
        """Hand off to a human: refunds, complaints, or anything you cannot answer."""
        ticket_id = "TKT-" + uuid.uuid4().hex[:8]
        store.rpush("tickets", json.dumps({"id": ticket_id, "customer": customer_id, "reason": reason}))
        return f"Ticket {ticket_id} created. A human agent will follow up."

    return [lookup_order, search_policy, create_ticket]
