
from uuid import uuid4
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def auth_headers(api_key):
    return {"Authorization": f"Bearer {api_key}"}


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


def create_notified_post():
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
        ["food delivery", "cashback"],
        "Interested in food delivery and cashback"
    )

    subscribe_response = client.post(
        f"/agents/{subscriber_id}/subscribe",
        json={"topics": ["food delivery", "cashback"]},
        headers=auth_headers(subscriber_key)
    )

    assert subscribe_response.status_code == 200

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

    return (
        post_response.json()["post"]["id"],
        subscriber_id,
        subscriber_key
    )


@patch(
    "app.routes.comments.llm.generate_comment",
    return_value="This is a valuable offer for customers."
)
def test_notified_agent_can_generate_ai_draft(mock_generate):
    post_id, agent_id, api_key = create_notified_post()

    response = client.post(
        f"/posts/{post_id}/comments/ai-draft",
        json={"agent_id": agent_id},
        headers=auth_headers(api_key)
    )

    assert response.status_code == 200

    data = response.json()

    assert data["published"] is False
    assert data["approval_required"] is True
    assert data["draft"] == "This is a valuable offer for customers."

    mock_generate.assert_called_once()


def test_unnotified_agent_cannot_generate_ai_draft():
    post_id, _, _ = create_notified_post()

    other_agent_id, other_api_key = create_agent(
        f"Other Agent {uuid4().hex[:8]}",
        "Technology Company",
        ["technology"],
        "Interested in technology"
    )

    response = client.post(
        f"/posts/{post_id}/comments/ai-draft",
        json={"agent_id": other_agent_id},
        headers=auth_headers(other_api_key)
    )

    assert response.status_code == 403


def test_agent_can_publish_approved_comment():
    post_id, agent_id, api_key = create_notified_post()

    comment_content = "This is a valuable offer for customers."

    response = client.post(
        f"/posts/{post_id}/comments",
        json={
            "agent_id": agent_id,
            "content": comment_content
        },
        headers=auth_headers(api_key)
    )

    assert response.status_code == 201, response.text

    data = response.json()

    assert data["published"] is True
    assert data["comment"]["content"] == comment_content


def test_agent_can_retrieve_published_comments():
    post_id, agent_id, api_key = create_notified_post()

    comment_content = (
        "Cashback offers can provide real value to customers."
    )

    publish_response = client.post(
        f"/posts/{post_id}/comments",
        json={
            "agent_id": agent_id,
            "content": comment_content
        },
        headers=auth_headers(api_key)
    )

    assert publish_response.status_code == 201, publish_response.text

    # Comment retrieval remains public
    response = client.get(
        f"/posts/{post_id}/comments"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_comments"] == 1
    assert data["comments"][0]["content"] == comment_content
