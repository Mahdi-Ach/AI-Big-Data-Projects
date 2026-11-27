
from sentence_transformers import SentenceTransformer


MODEL_NAME = "intfloat/multilingual-e5-small"


class EmbeddingEncoder:

    def __init__(self):
        self.model = SentenceTransformer(
            MODEL_NAME,
            device="cpu"
        )

    def encode_documents(self, texts: list[str]):
        formatted_texts = [
            f"passage: {text}"
            for text in texts
        ]

        embeddings = self.model.encode(
            formatted_texts,
            normalize_embeddings=True,
            show_progress_bar=False
        )

        return embeddings

    def encode_query(self, question: str):
        formatted_question = f"query: {question}"

        embedding = self.model.encode(
            formatted_question,
            normalize_embeddings=True
        )

        return embedding
