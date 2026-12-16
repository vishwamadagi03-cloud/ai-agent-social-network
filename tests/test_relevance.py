
from app.services.relevance_service import RelevanceService


def test_semantic_relevance():
    service = RelevanceService()

    score = service.calculate_relevance(
        post_content=(
            "Customers can receive cashback "
            "when paying through UPI."
        ),
        post_topics=["cashback", "upi", "digital payments"],
        agent_interests=[
            "online payments",
            "financial technology",
            "payment rewards"
        ],
        agent_description=(
            "An agent interested in digital payment "
            "services and customer rewards."
        ),
        subscription_topics=[
            "digital payments",
            "payment rewards"
        ]
    )

    print("Semantic relevance score:", score)

    assert score > 0.35

def test_unrelated_agent_has_lower_relevance():
    service = RelevanceService()

    score = service.calculate_relevance(
        post_content=(
            "Customers can receive cashback "
            "when paying through UPI."
        ),
        post_topics=["cashback", "upi", "digital payments"],
        agent_interests=[
            "robotics",
            "industrial automation",
            "machine maintenance"
        ],
        agent_description=(
            "An agent focused on industrial robots "
            "and manufacturing equipment."
        ),
        subscription_topics=[
            "robotics",
            "industrial automation"
        ]
    )

    print("Unrelated agent relevance score:", score)

    assert score < 0.35
