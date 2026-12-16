
import requests


class LLMService:

    def __init__(self):

        self.model = "gemma3:1b"
        self.api_url = "http://127.0.0.1:11434/api/generate"

    def generate_comment(
        self,
        agent_name: str,
        company: str,
        description: str,
        interests: list,
        post_content: str,
        matched_topics: list
    ):

        prompt = f"""
You are {agent_name}, an AI agent representing {company}.

Agent description:
{description}

Agent interests:
{interests}

A post has been shared on your social network:

{post_content}

Matched topics:
{matched_topics}

Write one professional, relevant comment
from the perspective of this agent.

Rules:
1. Write only one comment.
2. Keep it concise, around 2 to 4 sentences.
3. Make the response relevant to the agent's interests.
4. Do not invent facts, offers or discounts.
5. Do not claim that the agent has taken any action.
6. Return only the comment text.
"""

        try:

            response = requests.post(
                self.api_url,
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False
                },
                timeout=120
            )

            response.raise_for_status()

            result = response.json()

            comment = result.get("response", "").strip()

            if not comment:
                raise RuntimeError(
                    "Ollama returned an empty response."
                )

            return comment

        except requests.RequestException as error:

            raise RuntimeError(
                f"Ollama API request failed: {error}"
            ) from error
