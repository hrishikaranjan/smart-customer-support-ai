"""Order lookup page API. Uses the clearly labelled FICTIONAL sample data in mock_data.py."""

from typing import List

from fastapi import APIRouter, HTTPException, Request

import config
import mock_data
from ratelimit import check_rate_limit, client_ip
from schemas import OrderLookupResponse

router = APIRouter(tags=["orders"])


@router.get("/orders/samples")
def sample_orders() -> List[dict]:
    """Order IDs that exist in the demo data, so visitors know what to try."""
    return [{"order_id": o["order_id"], "product": o["product"], "status": o["status"]}
            for o in mock_data.ORDERS.values()]


@router.get("/orders/{order_id}", response_model=OrderLookupResponse)
def lookup_order(order_id: str, request: Request):
    check_rate_limit(f"orders:{client_ip(request)}", config.PUBLIC_RATE_LIMIT_PER_MIN)
    normalized = mock_data.normalize_order_id(order_id)
    if not mock_data.ORDER_ID_PATTERN.match(normalized):
        raise HTTPException(status_code=400, detail="Order IDs look like ORD1001 (letters ORD followed by digits).")
    order = mock_data.ORDERS.get(normalized)
    if order is None:
        raise HTTPException(status_code=404, detail=f"No order found with ID {normalized} in the sample data.")
    refund = mock_data.REFUNDS.get(normalized)
    return OrderLookupResponse(
    order=order,
    refund=refund,
    is_sample_data=True,
    notice=(
        "ShopEase is a fictional store. "
        "Order information is simulated for demonstration purposes."
    )
)