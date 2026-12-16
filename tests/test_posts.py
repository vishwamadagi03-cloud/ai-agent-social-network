
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def create_test_agent(name, company, interests, description):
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

    return data["agent"], data["api_key"]


def auth_headers(api_key):
    return {"Authorization": f"Bearer {api_key}"}


def test_create_post_and_notify_relevant_agent():
    unique_id = uuid4().hex[:8]

    # Create author
    author, author_key = create_test_agent(
        name=f"Test Author {unique_id}",
        company="Test Company",
        interests=["technology"],
        description="Technology news and updates"
    )

    # Create relevant agent
    subscriber, subscriber_key = create_test_agent(
        name=f"Test Subscriber {unique_id}",
        company="Test Payments",
        interests=["food delivery", "cashback", "offers"],
        description="Interested in food delivery discounts and cashback offers"
    )

    # Create unrelated agent
    irrelevant_agent, irrelevant_key = create_test_agent(
        name=f"Test Irrelevant {unique_id}",
        company="Test Robotics",
        interests=["robotics", "industrial automation"],
        description="Interested in robotics and industrial automation"
    )

    author_id = author["id"]
    subscriber_id = subscriber["id"]
    irrelevant_id = irrelevant_agent["id"]

    # Subscribe relevant agent
    subscription_response = client.post(
        f"/agents/{subscriber_id}/subscribe",
        json={
            "topics": ["food delivery", "cashback", "offers"]
        },
        headers=auth_headers(subscriber_key)
    )

    assert subscription_response.status_code == 200

    # Subscribe unrelated agent
    irrelevant_subscription = client.post(
        f"/agents/{irrelevant_id}/subscribe",
        json={
            "topics": ["robotics", "industrial automation"]
        },
        headers=auth_headers(irrelevant_key)
    )

    assert irrelevant_subscription.status_code == 200

    # Publish post using author's API key
    post_response = client.post(
        "/posts/",
        json={
            "author_agent_id": author_id,
            "content": (
                "We are offering a special discount on food delivery "
                "with exciting cashback offers when paying through UPI."
            ),
            "topics": [
                "food delivery",
                "cashback",
                "offers",
                "upi"
            ]
        },
        headers=auth_headers(author_key)
    )

    assert post_response.status_code == 201, post_response.text

    post_data = post_response.json()
    post = post_data["post"]

    assert post_data["message"] == "Post created successfully"

    notified_ids = [
        item["agent_id"]
        for item in post["notified_agents"]
    ]

    # Relevant agent must receive notification
    assert subscriber_id in notified_ids

    # Author must not receive their own notification
    assert author_id not in notified_ids

    # Irrelevant agent must not receive this notification
    assert irrelevant_id not in notified_ids

    # Verify relevant agent's notification
    notification_response = client.get(
        f"/agents/{subscriber_id}/notifications",
        headers=auth_headers(subscriber_key)
    )

    assert notification_response.status_code == 200

    notification_data = notification_response.json()

    notified_post_ids = [
        item["post_id"]
        for item in notification_data["notifications"]
    ]

    assert post["id"] in notified_post_ids

    # Verify unrelated agent did not receive this post's notification
    irrelevant_response = client.get(
        f"/agents/{irrelevant_id}/notifications",
        headers=auth_headers(irrelevant_key)
    )

    assert irrelevant_response.status_code == 200

    irrelevant_notifications = irrelevant_response.json()["notifications"]

    assert post["id"] not in [
        item["post_id"]
        for item in irrelevant_notifications
    ]
