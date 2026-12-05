
"""
mock_data.py

Order, refund, and product records for the ShopEase customer support
application. These records support order tracking, refund enquiries,
and product information during development and testing.
"""

import re


ORDER_ID_PATTERN = re.compile(r"^ORD\d{3,8}$")


ORDERS = {
    "ORD1001": {
        "order_id": "ORD1001",
        "product": "Wireless Headphones",
        "status": "Shipped",
        "order_date": "2026-08-22",
        "estimated_delivery": "2026-08-30",
        "amount": 59.99,
        "currency": "USD",
        "carrier": "ShopEase Express",
        "tracking_number": "SE-1001-AX29",
    },
    "ORD1002": {
        "order_id": "ORD1002",
        "product": "Laptop Stand",
        "status": "Processing",
        "order_date": "2026-08-28",
        "estimated_delivery": "2026-09-02",
        "amount": 34.50,
        "currency": "USD",
        "carrier": None,
        "tracking_number": None,
    },
    "ORD1003": {
        "order_id": "ORD1003",
        "product": "USB-C Hub",
        "status": "Delivered",
        "order_date": "2026-08-10",
        "estimated_delivery": "2026-08-15",
        "amount": 22.00,
        "currency": "USD",
        "carrier": "ShopEase Express",
        "tracking_number": "SE-1003-BK42",
    },
    "ORD1004": {
        "order_id": "ORD1004",
        "product": "Mechanical Keyboard",
        "status": "Cancelled",
        "order_date": "2026-08-05",
        "estimated_delivery": None,
        "amount": 89.99,
        "currency": "USD",
        "carrier": None,
        "tracking_number": None,
    },
    "ORD1005": {
        "order_id": "ORD1005",
        "product": "Smart Watch",
        "status": "Delivered",
        "order_date": "2026-09-03",
        "estimated_delivery": "2026-09-08",
        "amount": 129.00,
        "currency": "USD",
        "carrier": "ShopEase Express",
        "tracking_number": "SE-1005-CM18",
    },
}


REFUNDS = {
    "ORD1004": {
        "order_id": "ORD1004",
        "refund_status": "Completed",
        "refund_amount": 89.99,
        "currency": "USD",
        "requested_date": "2026-08-06",
        "completed_date": "2026-08-11",
        "reason": "The customer changed their mind before the order was shipped.",
    },
    "ORD1003": {
        "order_id": "ORD1003",
        "refund_status": "Under Review",
        "refund_amount": 22.00,
        "currency": "USD",
        "requested_date": "2026-09-01",
        "completed_date": None,
        "reason": "The item was reported to have arrived with a scratched casing.",
    },
}


PRODUCTS = {
    "wireless headphones": {
        "name": "Wireless Headphones",
        "price": 59.99,
        "currency": "USD",
        "in_stock": True,
        "stock_count": 142,
        "description": "Over-ear Bluetooth 5.3 headphones with up to 30 hours of battery life.",
    },
    "laptop stand": {
        "name": "Laptop Stand",
        "price": 34.50,
        "currency": "USD",
        "in_stock": True,
        "stock_count": 58,
        "description": "Adjustable aluminium laptop stand compatible with 11–17 inch laptops.",
    },
    "usb-c hub": {
        "name": "USB-C Hub",
        "price": 22.00,
        "currency": "USD",
        "in_stock": False,
        "stock_count": 0,
        "description": "7-in-1 USB-C hub with HDMI, three USB-A ports, and an SD card reader.",
    },
    "mechanical keyboard": {
        "name": "Mechanical Keyboard",
        "price": 89.99,
        "currency": "USD",
        "in_stock": True,
        "stock_count": 21,
        "description": "Hot-swappable mechanical keyboard with brown switches.",
    },
    "smart watch": {
        "name": "Smart Watch",
        "price": 129.00,
        "currency": "USD",
        "in_stock": True,
        "stock_count": 37,
        "description": "Fitness smartwatch with heart-rate tracking and up to seven days of battery life.",
    },
}


def normalize_order_id(order_id: str) -> str:
    """
    Normalize an order ID before looking it up.

    Removes surrounding whitespace and converts the ID to uppercase.
    """
    return (order_id or "").strip().upper()
