"""
tools.py

The tools Gemini may call (manual function calling). Each tool has
  1. a FunctionDeclaration  - the JSON schema Gemini sees, and
  2. a plain Python function - what actually runs on the server.

Tool results are the ONLY source of order/refund/product facts the assistant
is allowed to state (see the system prompt in agent.py).
"""

from datetime import datetime, timezone
from typing import Optional

from google.genai import types
from sqlalchemy.orm import Session

import mock_data
import ticket_service


def _decl(name: str, description: str, properties: dict, required: list) -> types.FunctionDeclaration:
    return types.FunctionDeclaration(
        name=name,
        description=description,
        parameters={"type": "object", "properties": properties, "required": required},
    )


ORDER_ID_PROP = {"order_id": {"type": "string", "description": "Order ID such as 'ORD1001'."}}
PRODUCT_PROP = {"product_name": {"type": "string", "description": "Product name, e.g. 'USB-C Hub'."}}

get_order_status_decl = _decl(
    "get_order_status",
    "Look up status, shipping and delivery information of a ShopEase order. Use when the "
    "customer asks where their order is or gives an order ID.",
    ORDER_ID_PROP, ["order_id"])

get_refund_status_decl = _decl(
    "get_refund_status",
    "Look up the refund status for an order. Use when the customer asks about a refund or money back.",
    ORDER_ID_PROP, ["order_id"])

get_product_information_decl = _decl(
    "get_product_information",
    "Get price and description of a ShopEase product by name.",
    PRODUCT_PROP, ["product_name"])

check_product_availability_decl = _decl(
    "check_product_availability",
    "Check whether a ShopEase product is currently in stock.",
    PRODUCT_PROP, ["product_name"])

create_support_ticket_decl = _decl(
    "create_support_ticket",
    "Create a support ticket for a human agent. Use when the customer asks for a human, is "
    "frustrated or angry and still unresolved, or when neither the knowledge base nor the other "
    "tools can answer their question.",
    {
        "issue": {"type": "string", "description": "Short description of the customer's problem."},
        "priority": {"type": "string", "enum": ["Low", "Medium", "High"],
                     "description": "Urgency of the problem."},
        "order_id": {"type": "string", "description": "Related order ID, if the customer mentioned one."},
    },
    ["issue"])


# ------------------------------------------------------------------ implementations

def get_order_status(order_id: str) -> dict:
    order = mock_data.ORDERS.get(mock_data.normalize_order_id(order_id))
    if not order:
        return {"found": False, "message": f"No order found with ID '{order_id}'."}
    return {"found": True, "is_sample_data": True, **order}


def get_refund_status(order_id: str) -> dict:
    refund = mock_data.REFUNDS.get(mock_data.normalize_order_id(order_id))
    if not refund:
        return {"found": False, "message": f"No refund on file for order '{order_id}'."}
    return {"found": True, "is_sample_data": True, **refund}


def get_product_information(product_name: str) -> dict:
    product = mock_data.PRODUCTS.get(product_name.strip().lower())
    if not product:
        return {"found": False, "message": f"No product found matching '{product_name}'."}
    return {"found": True, "is_sample_data": True, **product}


def check_product_availability(product_name: str) -> dict:
    product = mock_data.PRODUCTS.get(product_name.strip().lower())
    if not product:
        return {"found": False, "message": f"No product found matching '{product_name}'."}
    return {"found": True, "is_sample_data": True, "name": product["name"],
            "in_stock": product["in_stock"], "stock_count": product["stock_count"]}


def create_support_ticket(db: Session, session_id: str, issue: str, priority: str = "Medium",
                          sentiment: str = "neutral", order_id: Optional[str] = None) -> dict:
    """Create a ticket, or return the session's existing open ticket (no duplicates)."""
    existing = ticket_service.get_open_ticket_for_session(db, session_id)
    if existing:
        return _ticket_dict(existing, already_existed=True)

    normalized_order = mock_data.normalize_order_id(order_id) if order_id else None
    if normalized_order and not mock_data.ORDER_ID_PATTERN.match(normalized_order):
        normalized_order = None
    ticket = ticket_service.create_ticket(
        db, session_id=session_id, issue=issue, priority=priority, sentiment=sentiment,
        order_id=normalized_order, source="ai_agent", actor="ai")
    return _ticket_dict(ticket, already_existed=False)


def _ticket_dict(ticket, already_existed: bool) -> dict:
    created = ticket.created_at or datetime.now(timezone.utc)
    return {
        "found": True, "already_existed": already_existed, "ticket_id": ticket.ticket_id,
        "status": ticket.status, "priority": ticket.priority, "issue": ticket.issue,
        "created_at": created.isoformat(),
    }


# ------------------------------------------------------------------ registry used by agent.py

ALL_DECLARATIONS = [
    get_order_status_decl, get_refund_status_decl, get_product_information_decl,
    check_product_availability_decl, create_support_ticket_decl,
]

# Tools that need only the arguments Gemini supplies.
SIMPLE_TOOL_IMPL = {
    "get_order_status": get_order_status,
    "get_refund_status": get_refund_status,
    "get_product_information": get_product_information,
    "check_product_availability": check_product_availability,
}
