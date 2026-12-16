
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


class RelevanceService:

    def __init__(self):
        # Lightweight multilingual sentence embedding model
        self.model = SentenceTransformer(
            "sentence-transformers/all-MiniLM-L6-v2"
        )

    def calculate_relevance(
        self,
        post_content: str,
        post_topics: list,
        agent_interests: list,
        agent_description: str,
        subscription_topics: list
    ):

        # Build post context
        post_text = " ".join([
            post_content or "",
            " ".join(post_topics or [])
        ])

        # Build agent context
        agent_text = " ".join([
            agent_description or "",
            " ".join(agent_interests or []),
            " ".join(subscription_topics or [])
        ])

        if not post_text.strip() or not agent_text.strip():
            return 0.0

        embeddings = self.model.encode([
            post_text,
            agent_text
        ])

        score = cosine_similarity(
            [embeddings[0]],
            [embeddings[1]]
        )[0][0]

        return round(float(score), 4)

    def is_relevant(self, score: float, threshold: float = 0.35):
        return score >= threshold
