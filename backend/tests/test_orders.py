def test_order_lookup_is_case_insensitive_and_labelled_sample(client):
    response = client.get("/orders/ord1001")
    assert response.status_code == 200
    body = response.json()
    assert body["order"]["product"] == "Wireless Headphones"
    assert body["is_sample_data"] is True and "fictional" in body["notice"].lower()


def test_order_with_refund_includes_refund(client):
    body = client.get("/orders/ORD1003").json()
    assert body["refund"]["refund_status"] == "Under Review"


def test_unknown_and_invalid_order_ids(client):
    assert client.get("/orders/ORD9999").status_code == 404
    assert client.get("/orders/hello").status_code == 400


def test_sample_order_list(client):
    ids = [o["order_id"] for o in client.get("/orders/samples").json()]
    assert "ORD1001" in ids and len(ids) >= 4
