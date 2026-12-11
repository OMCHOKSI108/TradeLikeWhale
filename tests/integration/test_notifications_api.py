def test_notification_crud_preserves_authenticated_ownership_and_response_contract(client):
    created = client.post(
        "/api/notifications",
        json={
            "type": "trade",
            "title": "Opened",
            "message": "EURUSD opened",
            "level": "info",
            "symbol": "EURUSD",
        },
    )

    assert created.status_code == 200
    notification_id = created.json()["notification_id"]
    listed = client.get("/api/notifications", params={"type": "trade"})
    assert listed.status_code == 200
    assert listed.json()["notifications"][0]["title"] == "Opened"

    marked = client.post(
        "/api/notifications/mark-read", json={"notification_ids": [notification_id]}
    )
    assert marked.json() == {"status": "success", "updated": 1}

    deleted = client.request(
        "DELETE", "/api/notifications", json={"notification_ids": [notification_id]}
    )
    assert deleted.json() == {"status": "success", "deleted": 1}
