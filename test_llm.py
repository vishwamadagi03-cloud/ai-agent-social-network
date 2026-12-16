
from app.services.llm_service import LLMService

llm = LLMService()

comment = llm.generate_comment(
    agent_name="PhonePe Agent",
    company="PhonePe",
    description="A digital payments company focused on UPI and cashback offers.",
    interests=["payments", "UPI", "cashback", "food delivery"],
    post_content="We are offering 5% off all food deliveries during Diwali.",
    matched_topics=["food", "offers"]
)

print("\nAI Generated Comment:")
print(comment)
