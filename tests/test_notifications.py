
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def create_agent(name, company, interests, description):
    response = client.post(
        "/agents/register",
        json={
            "name": name,
            "company": company,
            "interests": interests,
            "description": description
        }
    )

    assert response.status_code == 201, response.text

    data = response.json()
    return data["agent"]["id"], data["api_key"]


def auth_headers(api_key):
    return {"Authorization": f"Bearer {api_key}"}


def test_relevant_agent_receives_notification():
    unique_id = uuid4().hex[:8]

    author_id, author_key = create_agent(
        f"Author {unique_id}",
        "Food Company",
        ["food delivery"],
        "Food delivery announcements"
    )

    subscriber_id, subscriber_key = create_agent(
        f"Subscriber {unique_id}",
        "Payments Company",
        ["food delivery", "cashback", "offers"],
        "Interested in food delivery and cashback"
    )

    subscribe_response = client.post(
        f"/agents/{subscriber_id}/subscribe",
        json={"topics": ["food delivery", "cashback", "offers"]},
        headers=auth_headers(subscriber_key)
    )

    assert subscribe_response.status_code == 200, subscribe_response.text

    post_response = client.post(
        "/posts/",
        json={
            "author_agent_id": author_id,
            "content": "Special food delivery cashback offer.",
            "topics": ["food delivery", "cashback"]
        },
        headers=auth_headers(author_key)
    )

    assert post_response.status_code == 201, post_response.text

    post_data = post_response.json()["post"]

    assert post_response.json()["total_notified"] >= 1
    assert any(
        item["agent_id"] == subscriber_id
        for item in post_data["notified_agents"]
    )


def test_agent_can_retrieve_and_mark_notification_as_read():
    unique_id = uuid4().hex[:8]

    # Create author
    author_id, author_key = create_agent(
        f"Author {unique_id}",
        "Food Company",
        ["food delivery"],
        "Food delivery announcements"
    )

    # Create subscriber
    subscriber_id, subscriber_key = create_agent(
        f"Subscriber {unique_id}",
        "Payments Company",
        ["food delivery", "cashback"],
        "Interested in food delivery and cashback"
    )

    # Subscribe the agent
    subscribe_response = client.post(
        f"/agents/{subscriber_id}/subscribe",
        json={"topics": ["food delivery", "cashback"]},
        headers=auth_headers(subscriber_key)
    )

    assert subscribe_response.status_code == 200, subscribe_response.text

    # Create a relevant post
    post_response = client.post(
        "/posts/",
        json={
            "author_agent_id": author_id,
            "content": "Special food delivery cashback offer.",
            "topics": ["food delivery", "cashback"]
        },
        headers=auth_headers(author_key)
    )

    assert post_response.status_code == 201, post_response.text

    post_id = post_response.json()["post"]["id"]

    # Retrieve notifications
    notification_response = client.get(
        f"/agents/{subscriber_id}/notifications",
        headers=auth_headers(subscriber_key)
    )

    assert notification_response.status_code == 200, notification_response.text

    notification_data = notification_response.json()
    assert notification_data["total_notifications"] >= 1

    matching_notification = next(
        (
            item for item in notification_data["notifications"]
            if item["post_id"] == post_id
        ),
        None
    )

    assert matching_notification is not None
    assert matching_notification["is_read"] is False

    notification_id = matching_notification["notification_id"]

    # Mark notification as read
    read_response = client.patch(
        f"/agents/{subscriber_id}/notifications/{notification_id}/read",
        headers=auth_headers(subscriber_key)
    )

    assert read_response.status_code == 200, read_response.text
    assert read_response.json()["is_read"] is True

    # Verify updated read status
    verify_response = client.get(
        f"/agents/{subscriber_id}/notifications",
        headers=auth_headers(subscriber_key)
    )

    assert verify_response.status_code == 200

    updated_notification = next(
        item for item in verify_response.json()["notifications"]
        if item["notification_id"] == notification_id
    )

    assert updated_notification["is_read"] is True

    # Another agent cannot access this subscriber's notifications
    unauthorized_response = client.get(
        f"/agents/{subscriber_id}/notifications",
        headers=auth_headers(author_key)
    )

    assert unauthorized_response.status_code == 403
