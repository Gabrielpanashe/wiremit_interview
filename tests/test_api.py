from datetime import datetime


def create_transfer(client, customer_id=1, recipient_id=1, amount="100.00"):
    return client.post(
        "/transfers",
        json={"customerId": customer_id, "recipientId": recipient_id, "amount": amount},
    )


# 1. health
def test_health_returns_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# 2. create a valid transfer
def test_create_valid_transfer(client):
    response = create_transfer(client)
    assert response.status_code == 201
    body = response.json()
    assert body["amount"] == "100.00"
    assert body["fee"] == "3.00"
    assert body["total"] == "103.00"
    assert body["status"] == "PENDING"
    # JSON keys are camelCase
    assert body["customerId"] == 1
    assert body["recipientId"] == 1
    assert "createdAt" in body


# 3. amount out of range or too many decimals
def test_amount_outside_range_or_with_too_many_decimals_is_400(client):
    for bad_amount in ["9.99", "1000.01", "10.001"]:
        response = create_transfer(client, amount=bad_amount)
        assert response.status_code == 400, bad_amount
        assert response.json()["detail"].startswith("amount:")


# 4. missing and extra fields
def test_missing_field_is_400(client):
    response = client.post("/transfers", json={"customerId": 1, "recipientId": 1})
    assert response.status_code == 400
    assert "amount" in response.json()["detail"]


def test_client_cannot_send_fee(client):
    response = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 1, "amount": "100.00", "fee": "0.01"},
    )
    assert response.status_code == 400
    assert "fee" in response.json()["detail"]


# 5. unknown customer
def test_unknown_customer_is_400(client):
    response = create_transfer(client, customer_id=999)
    assert response.status_code == 400
    assert response.json()["detail"] == "Customer 999 does not exist"


# 6. recipient belongs to another customer
def test_recipient_of_another_customer_is_400(client):
    response = create_transfer(client, customer_id=1, recipient_id=3)
    assert response.status_code == 400
    assert response.json()["detail"] == "Recipient 3 does not belong to customer 1"


# 7. unknown transfer
def test_get_unknown_transfer_is_404(client):
    response = client.get("/transfers/999999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Transfer 999999 not found"


# ids above the BIGINT maximum must be 400, not a database error (500)
HUGE_ID = 99999999999999999999


def test_huge_ids_in_body_are_400(client):
    for body in [
        {"customerId": HUGE_ID, "recipientId": 1, "amount": "100.00"},
        {"customerId": 1, "recipientId": HUGE_ID, "amount": "100.00"},
    ]:
        response = client.post("/transfers", json=body)
        assert response.status_code == 400
        assert "less than or equal to" in response.json()["detail"]


def test_huge_ids_in_path_are_400(client):
    for response in [
        client.get(f"/transfers/{HUGE_ID}"),
        client.patch(f"/transfers/{HUGE_ID}/cancel"),
        client.get(f"/customers/{HUGE_ID}/transfers"),
    ]:
        assert response.status_code == 400
        assert "less than or equal to" in response.json()["detail"]


# 8. cancel twice
def test_cancel_pending_transfer_then_cancel_again(client):
    transfer_id = create_transfer(client).json()["id"]

    first = client.patch(f"/transfers/{transfer_id}/cancel")
    assert first.status_code == 200
    assert first.json()["status"] == "CANCELLED"

    second = client.patch(f"/transfers/{transfer_id}/cancel")
    assert second.status_code == 409


# 9. cancel a PAID transfer (seed transfer 3)
def test_cannot_cancel_paid_transfer(client):
    response = client.patch("/transfers/3/cancel")
    assert response.status_code == 409
    assert "PAID" in response.json()["detail"]


# 10. customer history
def test_customer_list_is_newest_first(client):
    new_id = create_transfer(client).json()["id"]

    response = client.get("/customers/1/transfers")
    assert response.status_code == 200
    transfers = response.json()
    assert transfers[0]["id"] == new_id  # the one just created is the newest

    dates = [datetime.fromisoformat(t["createdAt"]) for t in transfers]
    assert dates == sorted(dates, reverse=True)


def test_customer_list_status_filter(client):
    transfer_id = create_transfer(client).json()["id"]
    client.patch(f"/transfers/{transfer_id}/cancel")

    response = client.get("/customers/1/transfers?status=CANCELLED")
    assert response.status_code == 200
    transfers = response.json()
    assert transfer_id in [t["id"] for t in transfers]
    assert all(t["status"] == "CANCELLED" for t in transfers)


def test_customer_list_invalid_status_is_400(client):
    response = client.get("/customers/1/transfers?status=DONE")
    assert response.status_code == 400


def test_customer_list_unknown_customer_is_404(client):
    response = client.get("/customers/999/transfers")
    assert response.status_code == 404
